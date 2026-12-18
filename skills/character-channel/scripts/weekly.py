"""Produce next week's posts end to end: plan (LLM) -> generate (local LoRA) -> review (LLM vision) -> media -> queue.
Run with the mflux interpreter (has Pillow):  ~/.local/share/uv/tools/mflux/bin/python tools/weekly.py [--dry-plan]
  --dry-plan   write/print plan.json only (no images, no queue). Delete plan.json to plan again.
Resumable: re-running continues from content/<week>/plan.json. Started daily by launchd (ops/weekly.sh); it only
works when the queue ends within 2 days. Settings: config.json (character, schedule, plan, lora)."""
import datetime as dt, json, re, subprocess, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import llm, notify
from project import ROOT, get, path

C = get("character", {})
NAME = C.get("name", "the character")
MFLUX_PY = str(path(get("mflux_python", "~/.local/share/uv/tools/mflux/bin/python")))
LORA = str(path(get("lora.path", "lora/character.safetensors")))
SCALE = get("lora.scale", 1.1)
MASTER = str(path(C.get("master_face", "refs/master_face.png")))
PREFIX = C.get("prefix", "")             # e.g. "a photo of novawoman with dark brown eyes and short black curly hair, "
SUFFIX = C.get("suffix", ", candid phone photo, natural skin texture, realistic")
CAST = C.get("cast", {})                 # {"Ana": "her friend Ana, a woman with ..."}  exact looks, used in prompts
SLOTS = get("schedule.slots", [[1, "19:00"], [3, "19:00"], [5, "12:00"], [6, "18:30"]])   # weekday 0 = Monday
MOODS = get("plan.moods", ["night", "sea", "cosy", "city"])
SIZE = {"reel": (864, 1536), "carousel": (1024, 1280)}

PLAN = """You run the Instagram account @{handle} for {name}, an openly AI-generated character.
Plan NEXT WEEK ({monday} to {sunday}) as {n} posts.

CHARACTER BIBLE (source of truth):
{character}

STORY LOG (what already happened; continue it, never contradict it):
{log}

LAST POSTS' PERFORMANCE (newest first; views = plays, avg_watch_ms = average watch time):
{perf}

Rules:
- Exactly {n} posts in publishing order. At least {min_reels} must be "reel". Reels 4 frames, carousels 4-5 frames.
- Reels are watched only a few seconds on average: frame 1 must be the most striking, motion-rich moment
  (action, laughter, dramatic light), never a calm establishing shot.
- Use the real calendar and season of that week in {setting} (weather, daylight, holidays, typical events).
- Mix the content pillars from the bible; include the recurring cast; keep it social and fun.
- Each frame "scene" describes ONE photographable moment: setting, {name}'s outfit and action, light, time of day.
  Do NOT describe {name}'s face or hair. Refer to cast members only as {cast_ph} (these placeholders are
  replaced with their exact look). Max 2 cast members per frame.
- No readable text, signs, logos, brands, real people, screens with text.
- Captions: {language}, {name}'s voice (first person), 1-3 short sentences, then a blank line and 3-5 specific
  hashtags. {name} is openly an AI character; never claim to be human. End the sentence part with one short,
  easy question that invites a comment.
- Each reel gets a "hook": on-screen text over frame 1 for 3 seconds, max 8 words, no emoji, no hashtags. It must
  create curiosity or a laugh (e.g. "The map said twenty minutes", "POV: you said just one drink").
  Never just describe the photo.
- Each reel gets a music "mood", exactly one of {moods}. Carousels have no mood.

Return JSON: {{"posts": [{{"slug": "short_snake_case", "type": "reel"|"carousel", "mood": "...", "hook": "...",
  "caption": "...", "frames": [{{"scene": "..."}}]}}], "log": "2-4 sentences: what happened this week, for the story log"}}"""

REVIEW = """You are the quality gate for an Instagram account. Look at every image with the Read tool.
Reference photo of the main character {name} (the face must match): {master}

Reject an image if ANY of these is true:
- the person meant to be {name} clearly does not look like the reference (different face or hair);
- a cast member looks like a copy of {name}, or does not match the description in the scene;
- the time of day or setting clearly contradicts the scene;
- readable or fake text, signs with letters, logos, watermarks;
- deformed hands, extra limbs, melted faces, broken anatomy, plastic/CGI look;
- anything sexual, vulgar, or unsuitable for a general audience.
Small imperfections are fine; judge like a picky social media manager.

Images (key: file + intended scene):
{items}

Return a JSON object keyed by image key: {{"ok": true}} or {{"ok": false, "problem": "...", "scene": "rewritten
scene that avoids the problem (same moment, same {{Name}} placeholders)"}}"""


def queue():
    f = ROOT / "content/queue.json"
    return json.loads(f.read_text()) if f.exists() else []


def week_bounds():
    q = queue()
    last = max(dt.datetime.strptime(i["at"], "%Y-%m-%d %H:%M").date() for i in q) if q else dt.date.today()
    start = max(last, dt.date.today())
    monday = start + dt.timedelta(days=(7 - start.weekday()) % 7 or 7)
    return monday, monday + dt.timedelta(days=6)


def perf_summary():
    try:
        subprocess.run([sys.executable, str(TOOLS / "insights.py")], capture_output=True, timeout=900)
        d = json.loads((ROOT / "content/insights.json").read_text())
    except Exception:
        return "(no data yet)"
    lines = [f"followers: {d.get('followers')}"]
    for p in d["posts"][:20]:
        lines.append(f"{p['timestamp'][:10]} {p['type']} views={p.get('views')} reach={p.get('reach')} "
                     f"likes={p.get('likes')} avg_watch_ms={p.get('ig_reels_avg_watch_time')} | {p['caption'][:70]!r}")
    return "\n".join(lines)


def fill(scene):
    """Planner scene -> image prompt: identity prefix + scene with cast placeholders replaced by exact looks."""
    scene = re.sub(rf"\b{re.escape(NAME)}'s\b", C.get("possessive", "her"), scene)
    scene = re.sub(rf"\b{re.escape(NAME)}\b", C.get("subject", "she"), scene)
    return PREFIX + re.sub(r"\{(\w+)\}", lambda m: CAST.get(m.group(1), m.group(1)), scene) + SUFFIX


def generate(jobs, wdir):
    if jobs:
        jf = wdir / "jobs_run.json"
        jf.write_text(json.dumps(jobs, indent=1))
        subprocess.run(["caffeinate", "-i", MFLUX_PY, str(TOOLS / "gen.py"), str(jf)], check=True)


def job(p, f, out):
    w, h = SIZE[p["type"]]
    return {"prompt": fill(f["scene"]), "out": str(out), "seed": f["seed"], "lora": LORA, "scale": SCALE, "w": w, "h": h}


def main(dry_plan=False):
    q = queue()
    if q and not dry_plan:
        last = max(dt.datetime.strptime(i["at"], "%Y-%m-%d %H:%M").date() for i in q)
        if (last - dt.date.today()).days > 2:
            print(f"{dt.datetime.now():%F %T} queue runs until {last}; nothing to do"); return
    monday, sunday = week_bounds()
    wdir = ROOT / f"content/{monday:%G-W%V}"
    wdir.mkdir(parents=True, exist_ok=True)
    plan_f = wdir / "plan.json"
    logf = ROOT / "content/log.md"
    if not plan_f.exists():
        plan = llm.ask_json(PLAN.format(
            handle=get("instagram.handle", "your.account"), name=NAME, monday=monday, sunday=sunday, n=len(SLOTS),
            min_reels=get("plan.min_reels", 3), setting=C.get("setting", "the character's city"),
            language=get("plan.language", "English"), moods=", ".join(f'"{m}"' for m in MOODS),
            cast_ph=", ".join("{" + k + "}" for k in CAST) or "(no cast)",
            character=path(C.get("file", "CHARACTER.md")).read_text(),
            log=(logf.read_text() if logf.exists() else "(nothing yet: this is the first week)")[-6000:],
            perf=perf_summary()), model=get("plan.model", "opus"), timeout=1200)
        plan["posts"] = plan["posts"][:len(SLOTS)]
        for i, p in enumerate(plan["posts"]):
            day, hm = SLOTS[i]
            p["id"] = f"p{i + 1}_{re.sub(r'[^a-z0-9_]', '', p['slug'].lower())[:24]}"
            p["at"] = f"{monday + dt.timedelta(days=day)} {hm}"
            for j, f in enumerate(p["frames"]):
                f.update(n=j + 1, seed=int(f"{monday:%y%m%d}") % 100000 + i * 100 + j)
        plan_f.write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    plan = json.loads(plan_f.read_text())
    if dry_plan:
        print(json.dumps(plan, indent=1, ensure_ascii=False)); return

    generate([job(p, f, wdir / p["id"] / f"{f['n']}.png") for p in plan["posts"] for f in p["frames"]
              if not f.get("dropped") and not (wdir / p["id"] / f"{f['n']}.png").exists()], wdir)

    for rnd in range(3):   # review -> regenerate rejected frames up to 2 times -> drop
        items = {f"{p['id']}/{f['n']}": {"file": str(wdir / p["id"] / f"{f['n']}.png"), "scene": f["scene"]}
                 for p in plan["posts"] for f in p["frames"] if not f.get("ok") and not f.get("dropped")}
        if not items:
            break
        verdict = llm.ask_json(REVIEW.format(name=NAME, master=MASTER, items=json.dumps(items, indent=1)),
                               tools="Read", timeout=1800)
        jobs = []
        for p in plan["posts"]:
            for f in p["frames"]:
                v = verdict.get(f"{p['id']}/{f['n']}")
                if v is None or f.get("ok") or f.get("dropped"):
                    continue
                if v.get("ok"):
                    f["ok"] = True; continue
                img = wdir / p["id"] / f"{f['n']}.png"
                (wdir / "_rejected").mkdir(exist_ok=True)
                img.rename(wdir / "_rejected" / f"{p['id']}_{f['n']}_r{rnd}.png")
                f.setdefault("problems", []).append(v.get("problem"))
                if rnd == 2:
                    f["dropped"] = True; continue
                f["scene"] = v.get("scene") or f["scene"]; f["seed"] += 1000
                jobs.append(job(p, f, img))
        plan_f.write_text(json.dumps(plan, indent=1, ensure_ascii=False))
        generate(jobs, wdir)

    q, kept = queue(), []
    queued = {i["dir"] for i in q}
    for p in plan["posts"]:
        pdir = wdir / p["id"]
        good = [f for f in p["frames"] if f.get("ok") and not f.get("dropped")]
        if len(good) < 3:
            p["skipped"] = "fewer than 3 good frames"; continue
        for k, f in enumerate(good, 1):                      # renumber so media.py sees 1..n
            if f["n"] != k:
                (pdir / f"{f['n']}.png").rename(pdir / f"{k}.png"); f["n"] = k
        for stale in pdir.glob("[0-9]*.png"):
            if int(stale.stem) > len(good):
                stale.unlink()
        if p["type"] == "reel" and p.get("hook"):
            (pdir / "hook.txt").write_text(p["hook"].strip() + "\n")
        mood = p.get("mood") if p.get("mood") in MOODS else MOODS[0]
        mcmd = [sys.executable, str(TOOLS / "media.py"), str(pdir), p["type"], *([mood] if p["type"] == "reel" else [])]
        if subprocess.run(mcmd).returncode != 0:            # e.g. a broken clip failed the audio check:
            (pdir / "music.json").unlink(missing_ok=True)   # forget it so the retry picks the next clip
            subprocess.run(mcmd, check=True)
        (pdir / "post.json").write_text(json.dumps({"type": p["type"], "caption": p["caption"], "at": p["at"],
                                                    **({"mood": mood} if p["type"] == "reel" else {})},
                                                   indent=1, ensure_ascii=False))
        rel = str(pdir.relative_to(ROOT))
        if rel not in queued:
            q.append({"dir": rel, "at": p["at"]})
        kept.append(p)
    (ROOT / "content/queue.json").write_text(json.dumps(sorted(q, key=lambda i: i["at"]), indent=1))
    plan_f.write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    if not logf.exists() or f"## {monday:%G-W%V}" not in logf.read_text():
        with logf.open("a") as fh:
            fh.write(f"\n## {monday:%G-W%V} ({monday} – {sunday})\n{plan.get('log', '')}\n"
                     + "".join(f"- {p['at']} {p['type']}: {p['caption'].splitlines()[0]}\n" for p in kept))
    write_preview(wdir, kept)
    notify.photo(contact_sheet(wdir, kept), f"{monday:%G-W%V} ready: {len(kept)} posts queued "
                 f"({', '.join(p['at'][5:] for p in kept)}). Preview: {wdir / 'preview.html'}")
    print("queued", len(kept), "posts for", wdir.name)


def contact_sheet(wdir, posts):
    from PIL import Image
    W, H = 180, 270
    sheet = Image.new("RGB", (W * 5, H * max(1, len(posts))), "black")
    for r, p in enumerate(posts):
        for c, f in enumerate(sorted((wdir / p["id"]).glob("[0-9]*.png"))[:5]):
            im = Image.open(f).convert("RGB"); im.thumbnail((W, H)); sheet.paste(im, (c * W, r * H))
    out = wdir / "sheet.jpg"; sheet.save(out, quality=85)
    return out


def write_preview(wdir, posts):
    import html
    cards = []
    for p in posts:
        if p["type"] == "reel":
            media = f'<video src="{p["id"]}/reel.mp4" controls loop playsinline></video>'
        else:
            n = len(list((wdir / p["id"]).glob("ig_*.jpg")))
            media = '<div class="car">' + "".join(f'<img src="{p["id"]}/ig_{i}.jpg">' for i in range(1, n + 1)) + "</div>"
        cards.append(f'<section><h2>{p["at"]} · {p["type"]}</h2>{media}<p>'
                     f'{html.escape(p["caption"]).replace(chr(10), "<br>")}</p></section>')
    (wdir / "preview.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>' + wdir.name + '</title><style>body{font:15px -apple-system,'
        'sans-serif;background:#111;color:#eee;margin:24px}section{margin:0 0 48px}h2{font-size:15px;color:#9cf}'
        'video{height:640px;border-radius:12px}.car{display:flex;gap:8px;overflow-x:auto}.car img{height:480px;'
        'border-radius:12px}p{max-width:520px;line-height:1.45}</style><h1>' + html.escape(NAME) + ' — ' + wdir.name
        + '</h1>' + "".join(cards))


if __name__ == "__main__":
    try:
        main(dry_plan="--dry-plan" in sys.argv)
    except Exception as e:
        notify.text(f"weekly production failed: {type(e).__name__}: {str(e)[:300]}")
        raise
