# Training with mflux on Apple Silicon

## Install
```bash
uv tool install mflux                 # puts mflux-generate, mflux-train, ... in ~/.local/bin
~/.local/share/uv/tools/mflux/bin/python -c "import mflux"     # the interpreter gen.py runs with
```
The base model (Z-Image-Turbo, 8 steps, quantised `mflux-community/z-image-turbo-mflux-q8`) downloads on first use.

## Config
`assets/train_config.json` is the configuration that worked. Copy it to `<project>/train/config.json`, replace
`__PROJECT__` with the absolute project path, then:
```bash
cd train && mflux-train --config config.json
mflux-train --resume runs/v1/checkpoints/<checkpoint>.zip    # continue an interrupted run
```
Key values: `max_resolution` 512, `low_ram` true, 36 epochs (1224 steps for 34 images), rank 16 on attention
and feed-forward layers, AdamW lr 1e-4, checkpoint every 200 steps, preview images every 600 steps.

## Memory is the real limit
On a 48 GB M4 Pro:
- 512 px + `low_ram`: ~6.4 s/step, the full run took about 2 h 35 min. Worked.
- 768 px and 1024 px: the process grew to 36-48 GB, the Mac swapped (40-68 s per step) or the run was killed.
  If you try higher resolutions, quit browsers, VMs and other GPU jobs first and watch memory pressure.
512 px training still generates good 1024x1280 images afterwards; resolution of training mostly limits fine
facial detail, not output size.

## Reading the previews
- Step 0 previews show a generic person: that is the base model, expected.
- Around step 600 the character should start to appear; by 1200 it should be clearly them in new scenes.
- If previews copy training images (same pose, same outfit) instead of the new scene, it is overfitting: use an
  earlier checkpoint or fewer epochs.

## Choosing a checkpoint
Generate the same 4-6 new scenes with two or three checkpoints and place them next to the master face. Pick the
one closest to the master face that still follows the prompt. Keep one earlier checkpoint as a fallback. The final
checkpoint at LoRA scale 1.0-1.25 was the best trade-off here; the earlier one was slightly further from the face.

## Sharing the GPU
Training and generation both saturate the GPU. If the Mac runs other scheduled GPU work, schedule around it
(`gen.py` can wait for another job via `gpu_yield_pattern` in config.json) and run long jobs on AC power with
`caffeinate -i` so the Mac does not sleep.
