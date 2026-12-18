---
name: instagram-autopublish
description: Publish and schedule Instagram reels, carousels and images automatically from your own Mac through the official Instagram Graph API, with no paid scheduler, no web server and no file hosting account: reels go up by direct resumable upload, images are served briefly through an account-less Cloudflare quick tunnel, and a launchd job publishes a queue every 15 minutes with optional Telegram alerts. Use this whenever someone wants to auto-post or schedule Instagram content from scripts or a local machine, set up a Meta app or token for content publishing, debug container ERROR, "media not reachable", tunnel DNS failures or a stuck scheduled post, run jobs from ~/Documents under launchd, or pull per-post insights.
license: MIT
compatibility: macOS (launchd), Python 3 standard library, curl, dig, cloudflared (Homebrew) for image posts, an Instagram professional account and a Meta app.
---

# Instagram auto-publishing from a Mac

## How it fits together
```
content/queue.json ──(every 15 min, launchd → ops/publish.sh)──> tools/scheduler.py
   └─ first due post without published.json ─> tools/ig.py publish <post_dir>
        reel:     container (upload_type=resumable) → POST bytes to rupload.facebook.com → FINISHED → media_publish
        images:   local http server + cloudflared quick tunnel → containers with image_url → media_publish
   └─ <post_dir>/attempts.log, published.json; Telegram message on success / first failure
```

## Setup
1. **Meta side** (once, by hand): professional Instagram account, a Meta app, a long-lived token with content
   publishing and insights permissions. Read `references/meta-setup.md`. Store the token in
   `<project>/secrets/instagram_token.txt` (chmod 600, git-ignored) and the handle in config.json
   (`instagram.handle`; start from `assets/config.example.json`, this skill only needs `instagram.*` and
   `notify.prefix`; post folder format and all keys: character-channel `references/project-setup.md`). Never print the token, paste it into chat, or commit it.
2. **Scripts**: copy `scripts/*` to `<project>/tools/` and `assets/ops/publish.sh` to `<project>/ops/`.
   `python3 tools/ig.py check` is read-only and confirms the token, account and permissions.
3. **Safe first test**: `python3 tools/ig.py stage <post_dir>` uploads and processes a reel container without
   publishing it (it expires unpublished after 24 h). Only `publish` makes anything public.
4. **Schedule**: `content/queue.json` (remove test posts first: anything due gets published), then run
   `zsh <this skill>/assets/runner/install.sh <project> <label>` from anywhere. Read
   `references/scheduling.md` first: launchd jobs touching ~/Documents need the runner app or they hang silently.

## Rules that prevent the expensive mistakes
- **Never publish the same post twice.** `published.json` is the "done" marker the scheduler checks. If you
  publish by hand with `ig.py publish`, the scheduler will see the marker; if you call the API yourself, write the
  marker or remove the item from the queue first. Don't run a manual publish while a launchd run is in progress.
- **Reels need no public URL**; images do (the API downloads them). That is why images still depend on the tunnel.
  Read `references/publishing.md` for the tunnel's failure modes and the debugging steps that found them.
- **Throttle alerts**: a failing post retries every 15 min; the scheduler alerts on the first failure and then
  every 8th, otherwise a night-long outage becomes 30 phone notifications.
- **AI content**: if the account's content is AI-generated, say so in the bio/captions and follow Instagram's
  current AI-labelling rules. This code does not set any AI label through the API.
