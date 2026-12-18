"""Generate images with Z-Image-Turbo + your character LoRA (mflux, Apple Silicon). Model loaded once per LoRA.
Run with the mflux interpreter:  ~/.local/share/uv/tools/mflux/bin/python tools/gen.py jobs.json
jobs.json = [{"prompt", "out", "seed", "lora"?, "scale"?, "w"?, "h"?}]; missing lora/scale come from config.json
(lora.path, lora.scale). Existing outputs are skipped, so an interrupted batch can simply be re-run.
config.json gpu_yield_pattern: optional `pgrep -f` pattern of another GPU job this one should wait for.
mflux writes the prompt and the LoRA's full file path (with your macOS user name) into each PNG's metadata; it is
stripped here unless config.json "keep_image_metadata" is true."""
import json, subprocess, sys, time
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import get, path
from PIL import Image
from mflux.models.z_image.cli.z_image_turbo_generate import build_parser, ZImageTurboCommand as C

YIELD = get("gpu_yield_pattern")


def strip_metadata(out):
    im = Image.open(out); im.load()
    clean = Image.new(im.mode, im.size); clean.paste(im)
    clean.save(out)


def wait_for_gpu():
    waited = 0
    while YIELD and subprocess.run(["pgrep", "-f", YIELD], capture_output=True).returncode == 0:
        if not waited:
            print("another GPU job is running, waiting…", flush=True)
        time.sleep(60); waited += 1
    if waited:
        print(f"resumed after {waited} min", flush=True)


jobs = [j for j in json.loads(Path(sys.argv[1]).read_text()) if not Path(j["out"]).exists()]
for j in jobs:
    j.setdefault("lora", str(path(get("lora.path"))))
    j.setdefault("scale", get("lora.scale", 1.0))
key = lambda j: (j["lora"], j["scale"])
for (lora, scale), group in groupby(sorted(jobs, key=key), key=key):
    sys.argv = ["mflux", "--prompt", "x", "--model", get("lora.model", "mflux-community/z-image-turbo-mflux-q8"),
                "--base-model", "z-image-turbo", "--steps", str(get("lora.steps", 8)),
                "--lora-paths", lora, "--lora-scales", str(scale)]
    args = build_parser().parse_args()
    model = C.load(args)
    for j in group:
        wait_for_gpu()
        t = time.time()
        args.width, args.height = j.get("w", 1024), j.get("h", 1280)
        Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
        C.generate(model, args, j.get("seed", 1), j["prompt"]).save(path=j["out"])
        if not get("keep_image_metadata", False):
            strip_metadata(j["out"])
        print(f"{time.time() - t:.1f}s {j['out']}", flush=True)
    del model
