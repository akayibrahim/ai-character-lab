# Building the dataset

## Source images
- ~20 images is enough for a face LoRA. Fewer, consistent images beat many slightly different ones: the LoRA learns
  the average of what you give it.
- Vary everything that is *not* identity: outfits, rooms, streets, beach, night, daylight, close-ups, full body.
  If every image has the same sweater, the sweater becomes part of the "person".
- Keep one sharp, frontal, neutral close-up aside as the **master face**. It is the reference for choosing
  checkpoints and for automated quality review later.
- Frames from AI video are tempting but faces drift between frames; leave them out unless you checked each one.
- Duplicates (same image twice under different names) silently overweight one look. Check by eye.

## Trigger word
Use a rare made-up token plus the class word, e.g. `novawoman` (written as "a photo of novawoman"). A real
name or common word already means something to the model and fights the adapter.

## Captions: describe everything except the identity
Each image gets a `.txt` caption starting with the trigger. Describe clothes, setting, pose, action, light and
framing. Do **not** describe face, hair, eye colour or body. Whatever the captions leave unexplained is what the
model attaches to the trigger word, so the identity binds to `novawoman` and the clothes stay changeable.

Good: `a photo of novawoman, sitting at a wooden table in a cafe, wearing an oversized white shirt and gold hoops, holding a cup, soft daylight`
Bad: `a photo of novawoman, a beautiful woman with short black curly hair and brown eyes in a cafe`

## Face crops
For images where the face is small, add a square head-and-shoulders crop with the same caption plus
"head and shoulders". `build_dataset.py` does this when `"crop": true`, using macOS Vision for the face box
(no extra installs). Crops roughly double the face detail the LoRA sees.

## Preview prompts
Add 2-3 `previews` that are new scenes (not in the data). mflux-train renders them during training, which is the
only honest way to see whether the identity generalises instead of memorising the training images.

## dataset.json
See `assets/dataset.example.json`. `build_dataset.py` deletes and rebuilds `out` each run and re-encodes images,
which also removes EXIF/GPS metadata from the source files.
