---
name: character-channel
description: Run an openly AI-generated character's Instagram account as an automated weekly loop on your own Mac — character bible, weekly content plan written by an LLM from the story so far and last week's insights, images from the character's LoRA, an LLM vision review against the master face that regenerates or drops bad frames, reels with hook text and music, then a publishing queue. Use this whenever someone wants to build, automate or improve an AI influencer, virtual persona or fictional character channel, plan a week of posts for one, keep a character's story and friends consistent across posts, or make reels that hold attention, even if they only say "AI Instagram account". Builds on the character-lora and instagram-autopublish skills.
license: MIT
compatibility: macOS on Apple Silicon, Python 3 + Pillow, ffmpeg, mflux, Claude Code CLI (`claude -p`) or another LLM you wire into tools/llm.py; plus everything the other two skills need.
---

# An automated AI character channel

This is a learning project shape, not a growth hack: it automates the production loop so you can spend time on
the character and the story, and see what an audience does with it.

## Ground rules
- **The character is invented** and trained only on images you made or have rights to (see character-lora).
- **Openly AI**: the bio says so, captions never claim the character is human, and Instagram's current AI-content
  labelling rules are followed. No real people, no real brands or logos in images. Sponsored posts, if any ever
  happen, need Instagram's paid-partnership label.
- A human stays in the loop: the weekly job sends a preview and contact sheet; anything can be pulled from the
  queue before it goes out.

## Project layout
```
<project>/
  config.json        settings for every script (template: assets/config.example.json)
  CHARACTER.md       the character bible the planner reads every week (template: assets/CHARACTER.template.md)
  dataset.json       LoRA training set (character-lora)
  tools/             scripts/ of all three skills, copied here
  ops/               publish.sh (instagram-autopublish/assets/ops) + weekly.sh (this skill's assets/ops)
  secrets/           tokens, git-ignored
  refs/master_face.png   lora/   music/<mood>/   content/   logs/
```

## The weekly loop (`tools/weekly.py`, daily at 00:30 via launchd; acts when the queue ends within 2 days)
1. **Insights** → `content/insights.json` (views, reach, average watch time per post).
2. **Plan** (LLM): bible + story log (`content/log.md`) + insights → N posts with type, frames (one photographable
   scene each), caption, reel hook, music mood → `content/<YYYY-Www>/plan.json`.
3. **Generate** each frame with the LoRA (`gen.py`), cast members inserted via `{Name}` placeholders.
4. **Review** (LLM with image reading): compare each frame to the master face and the scene; rejected frames are
   regenerated with a rewritten scene up to 2 times, then dropped; a post with fewer than 3 good frames is skipped.
5. **Media**: `media.py` → `reel.mp4` (hook over the first 3 s, music) or `ig_N.jpg`.
6. **Queue + log + preview**: `queue.json`, a story-log entry, `preview.html`, a contact sheet to your phone.
Then `scheduler.py` (instagram-autopublish) publishes each post at its slot.

`~/.local/share/uv/tools/mflux/bin/python tools/weekly.py --dry-plan` only writes and prints the plan (it needs
the LLM CLI; insights are optional): use it to tune the
bible and prompts before spending GPU hours. Delete `plan.json` to plan again. Re-running resumes.

## Where to look next
- `references/project-setup.md`: start here when setting up. Layout, every config key, which Python, post
  folder format, holding a post, `.gitignore`.
- `references/character-bible.md`: what the planner needs to know, keeping story and cast consistent.
- `references/weekly-pipeline.md`: prompts, the review gate, failure handling, cost.
- `references/reels.md`: hooks, watch time, music (including generating your own locally), what the numbers said.
