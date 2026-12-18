"""Build the LoRA training set from dataset.json: full frames + face-centred crops, each with a .txt caption.
  python3 tools/build_dataset.py            (needs Pillow; face boxes from tools/faces.swift via macOS Vision)
dataset.json (project root):
{"trigger": "a photo of novawoman",               <- rare token + class word; starts every caption
 "out": "dataset",                                <- rebuilt from scratch on every run
 "items": [{"key": "01_cafe", "src": "refs/picked/cafe.jpg",
            "caption": "leaning on a balcony railing, wearing a yellow raincoat, looking down at the street",
            "crop": true}],                       <- also add a head-and-shoulders crop of this image
 "previews": ["riding a bicycle along a river path, wearing a grey hoodie, morning"]}   <- new scenes to watch training
Captions describe clothes, setting, pose and light, never the face or hair: what is NOT described binds to the
trigger word. Images are re-encoded, which also drops EXIF/location metadata."""
import json, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import ROOT, path

spec = json.loads((ROOT / "dataset.json").read_text())
T, OUT = spec["trigger"], path(spec.get("out", "dataset"))
CROP_CAP = "head and shoulders, "


def faces(paths):
    r = subprocess.run(["swift", str(ROOT / "tools/faces.swift"), *paths], capture_output=True, text=True, check=True)
    out = {}
    for line in r.stdout.splitlines():
        p, *rest = line.split("\t")
        out[p] = None if len(rest) < 3 or rest[2] == "NONE" else tuple(map(int, rest[2].split(",")))
    return out


if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
fb = faces([str(path(i["src"])) for i in spec["items"]])
crops = 0
for it in spec["items"]:
    src = path(it["src"])
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    im.save(OUT / f"{it['key']}.jpg", quality=95)
    (OUT / f"{it['key']}.txt").write_text(f"{T}, {it['caption']}")
    box = fb.get(str(src))
    if it.get("crop") and box:
        x, y, w, h = box
        s = min(max(512, int(4.2 * h)), im.width, im.height)          # square around the face, ~4x its height
        left = min(max(0, x + w // 2 - s // 2), im.width - s)
        top = min(max(0, y - int(0.22 * s)), im.height - s)
        im.crop((left, top, left + s, top + s)).save(OUT / f"{it['key']}_crop.jpg", quality=95)
        (OUT / f"{it['key']}_crop.txt").write_text(f"{T}, {CROP_CAP}{it['caption']}")
        crops += 1
    elif it.get("crop"):
        print(f"no face found in {src.name}, no crop", file=sys.stderr)
for k, p in enumerate(spec.get("previews", []), 1):                    # mflux-train monitoring prompts
    (OUT / f"preview{k}.txt").write_text(f"{T}, {p}")
print(f"{len(spec['items'])} full frames + {crops} crops -> {OUT}")
