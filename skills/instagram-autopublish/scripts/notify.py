"""Optional phone notifications through your own Telegram bot. Senders never raise.
secrets/telegram.json = {"token": "...", "chat_id": "..."}; without it, messages are only printed.
config.json notify.prefix: text put in front of every message (default "🤖 ").
  python3 tools/notify.py "hello"     send a test message"""
import json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import SECRETS, get

CFG = SECRETS / "telegram.json"


def _post(method, fields, file=None):
    if not CFG.exists():
        print("[notify]", fields.get("text") or fields.get("caption"), flush=True)
        return {}
    try:
        c = json.loads(CFG.read_text())
        cmd = ["curl", "-s", "-m", "60", "--form-string", f"chat_id={c['chat_id']}"]
        for k, v in fields.items():
            cmd += ["--form-string", f"{k}={v}"]
        if file:
            cmd += ["-F", f"{file[0]}=@{file[1]}"]
        r = subprocess.run(cmd + [f"https://api.telegram.org/bot{c['token']}/{method}"], capture_output=True, timeout=90)
        return json.loads(r.stdout or "{}")
    except Exception as e:
        print("notify failed:", type(e).__name__, file=sys.stderr)
        return {}


def text(msg):
    _post("sendMessage", {"text": (get("notify.prefix", "🤖 ") + msg)[:4000], "disable_web_page_preview": "true"})


def photo(path, caption=""):
    _post("sendPhoto", {"caption": (get("notify.prefix", "🤖 ") + caption)[:1000]}, ("photo", str(path)))


if __name__ == "__main__":
    text(" ".join(sys.argv[1:]) or "test")
