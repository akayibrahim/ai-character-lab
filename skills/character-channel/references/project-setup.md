# Project setup: layout, config keys, post folders

One project folder holds everything; the scripts of all three skills are copied into its `tools/`.

## Layout
```
<project>/
  config.json            from assets/config.example.json (identical in all three skills)
  CHARACTER.md           character bible (character-channel/assets/CHARACTER.template.md)
  dataset.json           LoRA training set (character-lora/assets/dataset.example.json)
  .gitignore             see below
  tools/                 scripts/ of character-lora, instagram-autopublish and character-channel
                         (project.py is the same file in each; copying all three is fine)
  ops/publish.sh         instagram-autopublish/assets/ops/publish.sh
  ops/weekly.sh          character-channel/assets/ops/weekly.sh (only if you want the weekly loop)
  secrets/               instagram_token.txt, ig_user_id.txt (cache), telegram.json (optional)
  refs/master_face.png   refs/picked/ (source images)    lora/    train/
  music/<mood>/          one folder per entry in plan.moods, with clips you have the rights to
  content/queue.json     content/log.md   content/insights.json   content/<YYYY-Www>/<post_id>/
  logs/
```
`.gitignore`:
```
secrets/
logs/
lora/
train/runs/
dataset/
content/**/*.png
content/**/*.mp4
.DS_Store
__pycache__/
```

## Which Python
- `/usr/bin/python3` (standard library only) is enough for `ig.py`, `scheduler.py`, `insights.py`, `notify.py`.
- `media.py`, `build_dataset.py` and `weekly.py` need Pillow; `gen.py` and `weekly.py` need mflux. Simplest: run
  all of them with the mflux interpreter, `~/.local/share/uv/tools/mflux/bin/python` (it has Pillow).

## config.json keys
| Key | Used by | Meaning |
|---|---|---|
| `instagram.handle` | ig.py | account to publish to (looked up once, id cached in secrets/) |
| `instagram.api_version` | ig.py | Graph API version, e.g. `v27.0` |
| `character.name` | weekly.py | name used in prompts; in scene text it is replaced by `subject`/`possessive` |
| `character.subject`, `character.possessive` | weekly.py | pronouns that replace the name in image prompts (`she`/`her`, `he`/`his`, `they`/`their`) |
| `character.file`, `character.setting` | weekly.py | bible path; real city whose calendar and season the planner uses |
| `character.master_face` | weekly.py | reference image for the review gate |
| `character.prefix`, `character.suffix` | weekly.py | identity prefix (trigger + drift-prone features) and style suffix of every image prompt |
| `character.cast` | weekly.py | `{"Name": "exact look"}`; the planner writes `{Name}` and it is replaced by the look |
| `lora.path`, `lora.scale`, `lora.model`, `lora.steps` | gen.py, weekly.py | the trained LoRA and generation settings |
| `mflux_python` | weekly.py, weekly.sh | interpreter used for generation |
| `gpu_yield_pattern` | gen.py | `pgrep -f` pattern of another GPU job to wait for (empty = none) |
| `keep_image_metadata` | gen.py | false (default) strips prompt + LoRA path from PNGs |
| `schedule.slots` | weekly.py | `[[weekday, "HH:MM"], ...]`, weekday 0 = Monday; one post per slot |
| `plan.model`, `plan.min_reels`, `plan.language`, `plan.moods` | weekly.py | planner settings; moods = music folders |
| `notify.prefix` | notify.py | text in front of every phone message |
| `claude_cli` | llm.py | path of the `claude` CLI (launchd's PATH is short) |

The trigger's class word should fit the character (`novawoman`, `kaiman`, `...person`): it tells the base model
what kind of subject the token is.

## A post folder
`content/<YYYY-Www>/<pN_slug>/`, where the week is the ISO week (`%G-W%V`) of the post's date; weekly.py names them
this way, hand-made posts should too.
- `1.png, 2.png, ...` frames (reel: 3-5; carousel: up to 10)
- `hook.txt` optional, reels: one line shown over the first 3 s
- `post.json`: `{"type": "reel"|"carousel"|"image", "caption": "..."}` (weekly.py also stores `at` and `mood` for
  reference; the publishing time that counts is the one in `queue.json`)
- built by `media.py`: `reel.mp4` (reel) or `ig_1.jpg, ...` (carousel; for a single `image` post run the
  carousel mode on one frame)
- written by publishing: `attempts.log`, `published.json`
Queue it: `content/queue.json` += `{"dir": "content/2027-W01/p1_test", "at": "2027-01-05 19:00"}`.
Hold a post: add `"hold": true` to its queue item; remove the item to drop it.
Before installing the launchd jobs, remove test items from the queue: anything due will be published.

## Dry runs
- `python3 tools/scheduler.py --dry` prints the post that is due, or "nothing due".
- `weekly.py --dry-plan` calls the LLM (and tries to pull insights; without a token it plans with "no data yet").
