# Scheduling on macOS

## The queue
`content/queue.json`: `[{"dir": "content/2027-W01/p1_example", "at": "2027-01-04 21:00"}]` in the Mac's local time.
`tools/scheduler.py` publishes the first due post without `published.json`, one per run; `--dry` shows what it
would do ("nothing due" otherwise); `"hold": true` on an item keeps it back. Logs: `logs/publish.log`, `logs/last_run` (proves the job runs at all), `<post_dir>/attempts.log`.

## launchd, and the ~/Documents trap
A launchd job that runs `/bin/zsh script.sh` inside `~/Documents` (or Desktop, Downloads) is blocked by macOS
privacy controls (TCC): no prompt, the job just hangs or fails. Fix used here: a tiny compiled app
(`assets/runner/runner.c`) that launchd starts instead of zsh. macOS asks once "allow access to Documents" for that
app (click Allow), and the app only ever runs this project's own `ops/publish.sh` / `ops/weekly.sh`.

```bash
zsh <path to this skill>/assets/runner/install.sh ~/Documents/my-character com.mycharacter
```
(Not to be confused with the repo's top-level `install.sh`, which only links the skills for your agent.)
builds `~/Applications/com.mycharacter Runner.app`, writes and loads `com.mycharacter.publish` (every 15 min,
`StartInterval 900`) and, only if `ops/weekly.sh` exists (it comes from the character-channel skill),
`com.mycharacter.weekly` (daily 00:30). Re-run after moving the
project. Check with `launchctl list | grep mycharacter` and `cat logs/last_run`.

## Being a good citizen on a shared Mac
- Heavy jobs (image generation) at night, only on AC power (`ops/weekly.sh` waits up to 6 h for the charger) and
  under `caffeinate -i` so the Mac does not sleep mid-batch.
- If other scheduled GPU work exists, make generation wait for it (`gpu_yield_pattern`).
- launchd has a minimal PATH: scripts set PATH explicitly and use absolute interpreter paths.

## Notifications (optional)
`tools/notify.py` sends to your own Telegram bot (`secrets/telegram.json` with `token` and `chat_id`); without
that file messages are just printed to the log. Two lessons:
- Only one program may poll a bot's updates (`getUpdates`); a second consumer silently steals button presses.
- If a bot token was ever pasted into a chat or a log, revoke it with BotFather and make a new one.
