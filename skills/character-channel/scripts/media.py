"""Turn generated frames (<post_dir>/1.png, 2.png, ...) into Instagram-ready files. Needs Pillow + ffmpeg.
  python3 tools/media.py <post_dir> reel [mood]   -> reel.mp4: 1080x1920 H.264, ~3.2 s per frame, slow zoom +
                                                   crossfades; optional hook text over the first 3 s
                                                   (<post_dir>/hook.txt); optional music (below)
  python3 tools/media.py <post_dir> carousel      -> ig_1.jpg ... (1080x1350, Instagram's 4:5)
Music (optional): put instrumental clips you have the rights to in music/<mood>/*.mp3|wav|m4a. The least recently
used clip of that mood is picked (music/usage.json) and remembered in <post_dir>/music.json; no clip -> silent track.
The result is checked for real sound, because a silent "music" reel is easy to ship by accident."""
import json, re, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import ROOT

d, kind = Path(sys.argv[1]), sys.argv[2]
frames = sorted(d.glob("[0-9]*.png"), key=lambda p: int(p.stem))

if kind == "carousel":
    for f in frames:
        Image.open(f).convert("RGB").resize((1080, 1350), Image.LANCZOS).save(d / f"ig_{f.stem}.jpg", quality=92)
    print(f"{len(frames)} jpgs -> {d}")
    sys.exit()


def pick_music(mood):
    chosen = d / "music.json"
    if chosen.exists():                                   # re-render keeps the same clip
        p = ROOT / json.loads(chosen.read_text())["file"]
        if p.exists():
            return p
    files = [p for p in sorted((ROOT / "music" / (mood or "")).glob("*")) if p.suffix in (".mp3", ".wav", ".m4a")]
    if not files:
        return None
    uf = ROOT / "music/usage.json"
    usage = json.loads(uf.read_text()) if uf.exists() else {}
    rel = lambda p: str(p.relative_to(ROOT))
    c = sorted(files, key=lambda p: (usage.get(rel(p), ""), p.name))[0]   # never used first, then oldest
    usage[rel(c)] = time.strftime("%Y-%m-%dT%H:%M:%S")
    uf.write_text(json.dumps(usage, indent=1))
    chosen.write_text(json.dumps({"file": rel(c), "mood": mood}))
    return c


DUR, FADE, FPS, HOOK_S = 3.2, 0.5, 30, 3.0
n = int(DUR * FPS)
inputs, filt = [], []
for i, f in enumerate(frames):
    inputs += ["-loop", "1", "-t", str(DUR), "-i", str(f)]
    zoom = "1+0.0010*on" if i % 2 == 0 else "1.10-0.0010*on"          # alternate zoom in / out
    filt.append(f"[{i}:v]scale=2160:3840,zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={n}:s=1080x1920:fps={FPS},setsar=1,format=yuv420p[v{i}]")
prev, off = "v0", DUR - FADE
for i in range(1, len(frames)):
    filt.append(f"[{prev}][v{i}]xfade=transition=fade:duration={FADE}:offset={off:.2f}[x{i}]")
    prev, off = f"x{i}", off + DUR - FADE
total = DUR * len(frames) - FADE * (len(frames) - 1)
clip = pick_music(sys.argv[3] if len(sys.argv) > 3 else None)
if not clip:
    print(f"warning: no music clip in music/{sys.argv[3] if len(sys.argv) > 3 else ''} -> silent reel", file=sys.stderr)
if clip:
    audio_in = ["-ss", "1.0", "-t", f"{total:.2f}", "-i", str(clip)]
    filt.append(f"[{len(frames)}:a]aresample=44100,afade=t=in:d=0.4,afade=t=out:st={total - 1.2:.2f}:d=1.2,"
                f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]")
    amap = "[aout]"
else:
    audio_in = ["-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
    amap = f"{len(frames)}:a"


def font(size):
    for f, idx in (("/System/Library/Fonts/Avenir Next.ttc", 8), ("/System/Library/Fonts/Helvetica.ttc", 1)):
        try:
            return ImageFont.truetype(f, size, index=idx)
        except OSError:
            pass
    return ImageFont.load_default(size)


def hook_png(text, out):
    """White heavy text on a soft dark box, 1080x1920 transparent PNG, centred at ~18% height."""
    text = "".join(ch for ch in text if ord(ch) < 0x2000).strip()        # Pillow can't draw colour emoji
    fnt = font(70)
    draw = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) > 860 and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    lh = 88
    bw = int(max(draw.textlength(l, font=fnt) for l in lines)) + 80
    bh = lh * len(lines) + 50
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    x0, y0 = (1080 - bw) // 2, int(1920 * 0.18) - bh // 2
    dr.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=28, fill=(0, 0, 0, 150))
    for k, l in enumerate(lines):
        dr.text(((1080 - dr.textlength(l, font=fnt)) / 2, y0 + 22 + k * lh), l, font=fnt, fill="white")
    img.save(out)


hook_f = d / "hook.txt"
if hook_f.exists() and hook_f.read_text().strip():
    png = d / "hook.png"
    hook_png(hook_f.read_text().strip(), png)
    hi = len(frames) + 1                                   # after the frames and the audio input
    audio_in += ["-loop", "1", "-t", f"{HOOK_S}", "-i", str(png)]
    filt.append(f"[{hi}:v]format=rgba,fade=t=in:st=0:d=0.2:alpha=1,fade=t=out:st={HOOK_S - 0.4}:d=0.4:alpha=1[hk]")
    filt.append(f"[{prev}][hk]overlay=0:0:eof_action=pass,format=yuv420p[vout]")
    prev = "vout"
tmp = d / "reel.tmp.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, *audio_in, "-filter_complex", ";".join(filt),
                "-map", f"[{prev}]", "-map", amap, "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}",
                "-movflags", "+faststart", str(tmp)], check=True)
if clip:   # make sure the music really made it in (mean level well above silence)
    out = subprocess.run(["ffmpeg", "-v", "info", "-i", str(tmp), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", out)
    if not m or float(m.group(1)) < -35:
        tmp.unlink(missing_ok=True)
        sys.exit(f"audio check failed for {d}: {m.group(0) if m else 'no volumedetect output'}")
tmp.replace(d / "reel.mp4")
print(f"reel {total:.1f}s music={clip.name if clip else 'none'} hook={'yes' if hook_f.exists() else 'no'} -> {d / 'reel.mp4'}")
