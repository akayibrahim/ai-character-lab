# Prompting a character LoRA

## Identity prefix
Start every prompt with the same prefix: trigger + the two features that drift most, e.g.
`a photo of novawoman with dark brown eyes and short black curly hair, ...`
Without it, eye colour and hair texture slowly slide toward the base model's average across a batch. Keep the prefix
in config.json (`character.prefix`) so every script uses the same words.

Then the scene: setting, outfit, action, light, time of day. End with a style suffix such as
`, candid phone photo, natural skin texture, realistic` to avoid a glossy CGI look.

## Other people
Anyone in the frame who is not described in detail turns into a look-alike of the character, because the LoRA pulls
every face toward the identity. Give each recurring friend a fixed, distinctive description (hair, skin, glasses,
build) and paste it every time (`character.cast` in config.json; the weekly planner uses `{Name}` placeholders).
Two friends per image is about the limit before faces start to merge.

## Settings that worked
- LoRA scale 1.0-1.25 (1.1 as default). Higher looks more like the character but follows the scene less.
- 8 steps (Z-Image-Turbo). Fixed seeds per frame so a rejected frame can be redone with `seed + 1000`.
- Sizes: 1024x1280 for 4:5 feed images, 864x1536 for 9:16 reels (upscaled by media.py). About 100 s per
  1024x1280 image on an M4 Pro; much less at 512x640 for quick tests.

## Batches
`tools/gen.py jobs.json` loads the model once per LoRA, skips outputs that already exist (an interrupted batch just
resumes), and strips the PNG metadata mflux writes (prompt + absolute LoRA path).

## Things the model will not do well
- Readable text, signs and logos: keep them out of scenes, add text afterwards as an overlay.
- Hands holding small objects: frequent errors; an automated or manual review step is needed (see the
  character-channel skill).
