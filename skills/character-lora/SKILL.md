---
name: character-lora
description: Give an invented, fictional character the same face in every AI image by training a LoRA identity adapter locally on an Apple Silicon Mac (mflux + Z-Image-Turbo, no cloud GPU), then prompting it so the identity does not drift. Use this whenever someone wants a consistent AI character, persona or virtual influencer face, asks how to build or caption a LoRA training dataset, train with mflux-train, pick a checkpoint, fix eyes/hair drifting or side characters turning into clones, or generate batches with a character LoRA on a Mac, even if they never say "LoRA". Not for real people's faces.
license: MIT
compatibility: macOS on Apple Silicon (tested on an M4 Pro with 48 GB), Python 3, uv, mflux, Pillow, Swift (Xcode command line tools).
---

# Character LoRA on a Mac

Train a small adapter (a LoRA) that ties one invented person's face to a trigger word, then use it to generate
new scenes of that person. Everything runs locally; nothing is uploaded.

## Ground rule: invented people only

Train only on images of a character you created (with an image generator, a 3D tool, your own drawings) or have
explicit rights to. Never train on a real person's face, including your own unless you mean it, a celebrity, or a
stranger's photos: a working identity LoRA is exactly the tool for impersonation and non-consensual imagery,
and the person cannot take it back once it exists. If the user asks for that, decline and offer the invented
route instead.

## Workflow

Scripts live in `scripts/` and are meant to be copied into the user's project as `<project>/tools/` (they find
the project root and `config.json` through `tools/project.py`). Start `<project>/config.json` from
`assets/config.example.json`; this skill uses `lora.*`, `gpu_yield_pattern` and `keep_image_metadata` (all keys:
character-channel `references/project-setup.md`).

1. **Source images.** About 20 good images of the same invented person: varied outfits, places, light, distance,
   plus one canonical close-up kept as the "master face" for later comparison. Consistency matters more than
   count; drop any image where the face is subtly off. Read `references/dataset.md`.
2. **Dataset.** Write `<project>/dataset.json` (template: `assets/dataset.example.json`), then
   `python3 tools/build_dataset.py`. It adds face crops (macOS Vision, `tools/faces.swift`) and one caption per
   image. The captioning rule is the whole trick: describe everything *except* the identity.
3. **Train.** `uv tool install mflux`, copy `assets/train_config.json` to `<project>/train/config.json`, replace
   `__PROJECT__`, then `mflux-train --config config.json`. Memory is the constraint on a laptop; read
   `references/training.md` before choosing a resolution.
4. **Pick a checkpoint.** Compare previews of several checkpoints against the master face on scenes that were not
   in the data. Keep the final one and an earlier one.
5. **Generate.** `~/.local/share/uv/tools/mflux/bin/python tools/gen.py jobs.json`. Start every prompt with the
   identity prefix and describe every other person fully. Read `references/prompting.md`.

## What tends to go wrong (short version)

- Training at 768 or 1024 px on a 48 GB Mac swapped or was killed; 512 px with `low_ram` worked (~2.5 h).
- Without eye and hair colour in the prompt prefix, both drift toward the base model's average.
- Undescribed friends become copies of the character.
- mflux writes the prompt and the LoRA's full path (including the macOS user name) into PNG metadata; `gen.py`
  strips it. Re-encode anything else before sharing.
