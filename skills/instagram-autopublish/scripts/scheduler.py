"""Publish due posts from content/queue.json, one per run. Run every 15 min by launchd (see references/scheduling.md).
queue.json = [{"dir": "content/2027-W01/p1_example", "at": "2027-01-05 19:00"}]   (the Mac's local time)
  add "hold": true to an item to keep it from publishing until you remove the flag
  python3 tools/scheduler.py          publish the first due, unpublished post (if any)
  python3 tools/scheduler.py --dry    only say what would be published
Writes <post_dir>/attempts.log (one line per try) and <post_dir>/published.json (on success, marks it done)."""
import json, subprocess, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notify
from project import ROOT

qf = ROOT / "content/queue.json"
q = json.loads(qf.read_text()) if qf.exists() else []
now = datetime.now()
for item in sorted(q, key=lambda i: i["at"]):
    d = ROOT / item["dir"]
    if item.get("hold") or (d / "published.json").exists() or datetime.strptime(item["at"], "%Y-%m-%d %H:%M") > now:
        continue
    name = item["dir"].split("/")[-1]
    if "--dry" in sys.argv:
        print("due:", item["dir"], item["at"]); break
    print(f"{now:%F %T} publishing {item['dir']}", flush=True)
    r = subprocess.run([sys.executable, str(ROOT / "tools/ig.py"), "publish", str(d)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip()[-800:], flush=True)
    log = d / "attempts.log"
    err = " ".join(r.stderr.strip()[-300:].split())      # one line per attempt
    same = 0   # earlier attempts in a row that failed with this same error: don't ping the phone every 15 min
    for line in reversed(log.read_text().splitlines() if log.exists() else []):
        if " rc=0 " in line or not err or not line.endswith(err):
            break
        same += 1
    log.open("a").write(f"{now:%F %T} rc={r.returncode} {r.stdout.strip()} {err}\n")
    if r.returncode == 0:
        notify.text(f"published: {name}\n{r.stdout.strip().split()[-1]}")
    elif same % 8 == 0:   # first failure, then about every 2 h while the same error repeats
        notify.text(f"could not publish {name} (retrying every 15 min{f', attempt {same + 1}' if same else ''})\n{err}")
    break   # one post per run
else:
    if "--dry" in sys.argv:
        print("nothing due")
