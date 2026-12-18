# AI Character Lab

Notes and agent skills from one learning project: **train an identity LoRA on my own Mac, then find out what it
takes to run an automated Instagram account for an invented, openly AI character.**

I wanted to learn three things hands-on, without cloud GPUs or paid tools:
1. How LoRA training actually works, and what "identity" means to an image model.
2. How far a laptop GPU (Apple Silicon) gets you for training and daily generation.
3. What running a character/influencer-style account feels like when the production loop is automated:
   planning a story, keeping a face and a cast consistent, publishing on schedule, reading the numbers.

The result is a pipeline that runs every night on one Mac, and three skills that teach an AI coding agent
(written for Claude Code; opencode reads the same folders) to build the same thing for your own character.

## The skills

| Skill | What it teaches the agent |
|---|---|
| [`character-lora`](skills/character-lora/SKILL.md) | Build a dataset for an invented character, train a LoRA with mflux on Apple Silicon, pick a checkpoint, prompt without identity drift. |
| [`instagram-autopublish`](skills/instagram-autopublish/SKILL.md) | Publish reels/carousels through the official Instagram Graph API from a Mac (direct reel upload, quick tunnel for images), schedule with launchd, alerts, insights. |
| [`character-channel`](skills/character-channel/SKILL.md) | The weekly loop: character bible → LLM plan → LoRA images → LLM vision review → reels with hooks and music → queue. |

Each skill has a short `SKILL.md`, `references/` with the details and lessons, and `scripts/` that were run on a
real account (see "What was tested").

## Install

```bash
git clone <this repo> ~/ai-character-lab
zsh ~/ai-character-lab/install.sh       # links the skills into ~/.claude/skills and ~/.agents/skills
```
- **Claude Code** reads `~/.claude/skills`.
- **opencode** reads `~/.claude/skills` and `~/.agents/skills` (its docs list both as compatible locations).
- **OpenAI Codex**: its docs point to `~/.agents/skills` as well; not tried here.
Then ask your agent something like *"I want to create an AI character and run an Instagram account for her,
start with the LoRA"*.

Requirements: a Mac with Apple Silicon (tested on an M4 Pro with 48 GB), Python 3, ffmpeg, uv + mflux, Homebrew
cloudflared (for image posts), an Instagram professional account with a Meta app, and an LLM CLI for planning and
review (Claude Code's `claude -p` here; swap `tools/llm.py` for another).

## The journey, roughly in order

**Day 0: a face.** The character started as a few dozen images from a hosted image generator. I picked about 20
where the face was clearly the same person and set one sharp close-up aside as the "master face". Frames from AI
video looked fine at first glance but the face drifted, so they stayed out.

**Day 1: the dataset.** The idea that made it work: captions describe *everything except the identity*
(clothes, place, light, pose), so the face and hair bind to a made-up trigger word. Face crops (found with macOS's
built-in Vision framework, no installs) doubled the face detail.

**Day 1: training.** Z-Image-Turbo + mflux on the Mac. 1024 px and 768 px runs grew to 36-48 GB, swapped
(40-68 s per step) or got killed. 512 px with `low_ram`: 6.4 s per step, 1224 steps, about 2.5 hours, and the
step-600 previews already showed the character in scenes that were not in the data.

**Day 1: prompting.** Eye colour and hair texture drift unless named in every prompt. Friends who are not
described in detail turn into clones of the character. Both rules ended up in config, not in my memory.

**Day 1-2: publishing.** Official Graph API with a never-expiring system-user token. Images need a public URL,
and I did not want a hosting account tied to my identity, so files are served from the Mac through an
account-less Cloudflare quick tunnel for the minute it takes. Lesson: macOS caches "not found" for brand-new
hostnames, so the readiness check resolves through 1.1.1.1.

**Day 2: scheduling.** launchd every 15 minutes. Jobs inside ~/Documents silently hung until a tiny compiled
"runner" app got the one-time Documents permission.

**Day 3-5: the weekly loop.** An LLM plans next week from the character bible, the story log and the last posts'
numbers; the LoRA renders frames overnight; a second LLM pass compares every frame with the master face and
rejects clones, broken hands, text and wrong lighting, rewriting the scene for a retry.

**Day 3: music.** The API cannot attach Instagram's licensed music, so I generated a small pool of instrumental
clips locally with an open model (ACE-Step 1.5), listened, and rejected about a quarter.

**Day 5: hooks.** Average watch time on the first reels was under 2 seconds. Added an on-screen hook for the first
3 seconds, put the most striking frame first, ended captions with a question.

**Day 6: being a good neighbour.** The Mac also runs other GPU jobs. Generation now waits for them, runs at night
and only on AC power.

**Day 10: the outage.** One evening every publish failed with "tunnel URL not reachable". New quick tunnels
registered fine but never got a DNS record, not even on Cloudflare's own nameservers. Nothing to fix locally. Reels
moved to Meta's direct resumable upload (no public URL at all); repeated failure alerts were throttled from every
15 minutes to every 2 hours.

## Honest results
- **The automation mostly works**: weeks get planned, rendered, reviewed, queued and published on schedule, and
  the face stays consistent. It still needs a human now and then: the first automatic week needed fixes, and
  the tunnel outage needed a code change. The review gate catches many bad frames, not all of them.
- **Growth did not happen by itself.** It is a tiny account, and reach and watch time are still low. Automation
  solves production, not attention. Treat this repo as a learning log, not a growth recipe.
- The skills encode what worked and what broke. Expect Meta's API and model tooling to change under you.

## Ethics, briefly
- Invented characters only. Never train an identity LoRA on a real person's face.
- Say clearly that the account is AI-generated, and follow Instagram's current labelling rules. No fake real
  people, no real brands in images.
- Keep tokens in `secrets/` (git-ignored), never in chats or logs.

## What was tested
The scripts are generalised from a pipeline that publishes to a real account every week. In this generalised form,
in a test project: dataset building with face crops, LoRA image generation (with metadata stripping), reel and
carousel rendering with hook and music, `ig.py check` (including the first-time account lookup by handle) and `ig.py stage` (a reel
uploaded and processed, not published), insights, the scheduler (dry run, failure path, alert throttling), a `weekly.py --dry-plan` with the
example character, compiling the runner app, and the top-level `install.sh` against a scratch home folder.
A separate agent with no prior context also set up a new character project from the skills alone, up to a
rendered test reel and the scheduler dry run; its confusion points were fixed.

Not run in this form: `ig.py publish` (the same code publishes the original account's reels), carousel publishing
through the tunnel, the account lookup for Page tokens (`me/accounts`), a full weekly run end to end, `install.sh` loading launchd jobs, and LoRA training itself
(`train_config.json` is the configuration that was used).

## License
MIT. See [LICENSE](LICENSE).
