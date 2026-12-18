# Publishing: what the API actually needs

## Reels: direct (resumable) upload
1. `POST /{ig-user-id}/media` with `media_type=REELS`, `upload_type=resumable`, `caption`, `share_to_feed=true`
   → returns `id` (container) and `uri` (`https://rupload.facebook.com/ig-api-upload/<version>/<id>`).
2. `POST <uri>` with headers `Authorization: OAuth <token>`, `offset: 0`, `file_size: <bytes>` and the mp4 as the
   body → `{"success": true}`.
3. Poll `GET /{container}?fields=status_code` until `FINISHED` (`ERROR`/`EXPIRED` = give up; fetch `status` for the
   reason). A 4-5 MB reel took about 1.5 min.
4. `POST /{ig-user-id}/media_publish` with `creation_id`. Only this step makes the post public.
Video specs that were accepted: 1080x1920, H.264 high profile, yuv420p, 30 fps, AAC 44.1 kHz, `+faststart`.

## Images and carousels: a public URL is required
The API only takes `image_url`; Meta's servers download the file. Without a web server or a file host, the files are
served from the Mac for the minute it takes:
- a local `http.server` on 127.0.0.1 (random port) serving only the post folder,
- `cloudflared tunnel --url http://127.0.0.1:<port>`: an account-less "quick tunnel" with a random
  `*.trycloudflare.com` name (no Cloudflare account, nothing tied to your identity),
- `wait_ready()` checks the file from outside before calling the API.

Carousel: one container per image (`is_carousel_item=true`), wait for each, then a `CAROUSEL` container with
`children`, then publish. 4:5 (1080x1350) JPEGs.

## Failure modes seen, and how they were debugged
- **macOS caches "not found" for brand-new hostnames.** Right after the tunnel starts, the local resolver may get
  NXDOMAIN and keep returning it for minutes. `wait_ready()` resolves through `dig @1.1.1.1` and calls
  `curl --resolve host:443:<ip>` so the local cache is bypassed.
- **Quick tunnels stop getting DNS at all.** One evening every new tunnel registered fine (cloudflared logs said
  "Registered tunnel connection") yet the hostname stayed NXDOMAIN, even when asking Cloudflare's own
  authoritative nameservers directly (`dig +norec @<ns>.ns.cloudflare.com <host>`), on QUIC and HTTP/2, for 6+
  minutes, with no incident on the status page and an unchanged cloudflared binary. Conclusion: provider side,
  nothing to fix locally. Quick tunnels have no uptime guarantee. The fix was to stop needing them for reels
  (resumable upload above). Images still depend on them; if this matters, a named tunnel or a file host is the
  sturdier option, at the cost of an account.
- **Debug order that worked**: does the tunnel register (cloudflared log)? → does the name resolve at the
  authoritative NS? → via 1.1.1.1? → locally? → does curl get 200? Each answer rules out one layer.
- **Container ERROR**: fetch `fields=status` for the reason; usually a format problem (codec, aspect ratio, a
  file Meta could not download).

## Idempotence
`publish()` writes `<post_dir>/published.json` (media id, permalink, time) after `media_publish`. The scheduler skips
any post that has it. If `media_publish` succeeded but the script crashed before writing it, check the account's
recent media before retrying, or the post goes out twice.
