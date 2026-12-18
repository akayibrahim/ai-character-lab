"""Instagram Graph API publishing from your own Mac, stdlib only.
  python3 tools/ig.py check               read-only: token owner, IG account, recent media
  python3 tools/ig.py publish <post_dir>  publish the post described by <post_dir>/post.json
  python3 tools/ig.py stage <post_dir>    reels only: upload + process a container but do NOT publish (safe test)
post.json = {"type": "reel"|"carousel"|"image", "caption": str}
  reel     -> <post_dir>/reel.mp4      uploaded directly to Meta (resumable upload), no public URL needed
  carousel -> <post_dir>/ig_1.jpg ...  Meta must download images from a public URL: they are served from this Mac
  image    -> <post_dir>/ig_1.jpg      through a temporary, account-less Cloudflare quick tunnel while publishing
Secrets: secrets/instagram_token.txt (long-lived token, chmod 600). config.json: instagram.handle, instagram.api_version."""
import http.server, json, re, socketserver, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import SECRETS, get

API = "https://graph.facebook.com/" + get("instagram.api_version", "v27.0")
TOKEN = (SECRETS / "instagram_token.txt").read_text().strip()


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"{API}/{path}" + ("?" + data.decode() if method == "GET" else ""),
                                 data=None if method == "GET" else data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:      # Meta's error body never echoes the token
        raise SystemExit(f"API error {e.code} on {method} {path}: {e.read().decode()[:600]}")


def ig_user_id():
    """The Instagram professional account id, found once and cached in secrets/ig_user_id.txt."""
    cache = SECRETS / "ig_user_id.txt"
    if cache.exists():
        return cache.read_text().strip()
    handle = get("instagram.handle")
    found = None
    try:   # system-user token from a business portfolio
        accts = call("GET", "me/assigned_instagram_accounts", fields="id,username").get("data", [])
        found = next((a["id"] for a in accts if a.get("username") == handle), None)
    except SystemExit:
        pass
    if not found:   # user/page token: the IG account linked to one of your Facebook Pages
        for page in call("GET", "me/accounts", fields="instagram_business_account{id,username}").get("data", []):
            ig = page.get("instagram_business_account") or {}
            if ig.get("username") == handle:
                found = ig["id"]
    if not found:
        raise SystemExit(f"Instagram account {handle!r} not reachable with this token")
    cache.write_text(found)
    return found


class Tunnel:
    """Serve a folder on 127.0.0.1 and expose it via `cloudflared tunnel --url` (random *.trycloudflare.com)."""
    def __init__(self, folder):
        handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(folder), **k)
        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        port = self.httpd.server_address[1]
        self.proc = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                                     stderr=subprocess.PIPE, text=True)
        self.url = None
        deadline = time.time() + 60
        while time.time() < deadline and not self.url:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", self.proc.stderr.readline())
            if m:
                self.url = m.group(0)
        if not self.url:
            self.close(); raise SystemExit("cloudflared tunnel did not start")
        threading.Thread(target=lambda: [None for _ in self.proc.stderr], daemon=True).start()   # drain logs

    def wait_ready(self, name):
        """Check the file is reachable from outside. Resolve through 1.1.1.1: macOS caches the 'not found' answer
        it gets for a brand-new hostname, so a plain local lookup can keep failing for minutes."""
        host = self.url.split("//")[1]
        time.sleep(6)
        for _ in range(20):
            ip = subprocess.run(["dig", "+short", "@1.1.1.1", host], capture_output=True, text=True).stdout.split()
            if ip:
                code = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "15", "-w", "%{http_code}",
                                       "--resolve", f"{host}:443:{ip[0]}", f"{self.url}/{name}"],
                                      capture_output=True, text=True).stdout
                if code == "200":
                    return
            time.sleep(3)
        raise SystemExit("tunnel URL not reachable")

    def close(self):
        self.proc.terminate(); self.httpd.shutdown()


def wait_container(cid, timeout=600):
    t = time.time()
    while time.time() - t < timeout:
        s = call("GET", cid, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise SystemExit(f"container {cid} {s}: {call('GET', cid, fields='status')}")
        time.sleep(5)
    raise SystemExit(f"container {cid} not ready after {timeout}s")


def reel_container(uid, mp4, caption):
    """Resumable upload: create the container, POST the bytes to rupload.facebook.com, wait for FINISHED."""
    r = call("POST", f"{uid}/media", media_type="REELS", upload_type="resumable", caption=caption, share_to_feed="true")
    cid = r["id"]
    uri = r.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{API.rsplit('/', 1)[1]}/{cid}"
    data = Path(mp4).read_bytes()
    req = urllib.request.Request(uri, data=data, method="POST", headers={
        "Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(data))})
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            res = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"reel upload error {e.code}: {e.read().decode()[:600]}")
    if not res.get("success"):
        raise SystemExit(f"reel upload failed: {str(res)[:600]}")
    wait_container(cid)
    return cid


def publish(post_dir):
    post_dir = Path(post_dir)
    meta = json.loads((post_dir / "post.json").read_text())
    uid, kind, cap = ig_user_id(), meta["type"], meta["caption"]
    if kind == "reel":
        cid = reel_container(uid, post_dir / "reel.mp4", cap)
        media_id = call("POST", f"{uid}/media_publish", creation_id=cid)["id"]
    else:
        tun = Tunnel(post_dir)
        try:
            if kind == "carousel":
                files = sorted(post_dir.glob("ig_*.jpg"), key=lambda p: int(p.stem.split("_")[1]))
                tun.wait_ready(files[0].name)
                kids = [call("POST", f"{uid}/media", image_url=f"{tun.url}/{f.name}", is_carousel_item="true")["id"]
                        for f in files]
                for k in kids:
                    wait_container(k)
                cid = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=cap)["id"]
            else:
                f = sorted(post_dir.glob("ig_*.jpg"))[0]
                tun.wait_ready(f.name)
                cid = call("POST", f"{uid}/media", image_url=f"{tun.url}/{f.name}", caption=cap)["id"]
            wait_container(cid)
            media_id = call("POST", f"{uid}/media_publish", creation_id=cid)["id"]
        finally:
            tun.close()
    link = call("GET", media_id, fields="permalink").get("permalink")
    (post_dir / "published.json").write_text(json.dumps({"media_id": media_id, "permalink": link,
                                                         "at": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1))
    print("published", link)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        print("token owner:", call("GET", "me", fields="id,name"))
        uid = ig_user_id()
        print("ig user:", call("GET", uid, fields="username,followers_count,media_count"))
        print("recent:", [m.get("timestamp") for m in call("GET", f"{uid}/media", fields="timestamp", limit=3)["data"]])
    elif sys.argv[1] == "publish":
        publish(sys.argv[2])
    elif sys.argv[1] == "stage":
        d = Path(sys.argv[2])
        cid = reel_container(ig_user_id(), d / "reel.mp4", json.loads((d / "post.json").read_text())["caption"])
        print("staged, not published (expires in 24 h):", cid)
