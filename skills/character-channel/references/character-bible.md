# The character bible

`CHARACTER.md` is pasted into the planner prompt every week, so it is the single source of truth. Keep it under a
page or two; long bibles get skimmed by the model just like by people.

## What it needs
- **Identity**: name, age, city, job, personality, voice in captions. State that the character is openly AI.
- **Look**, for humans reading the file only: the LoRA carries the face, and scene text must not describe it
  (describing it fights the adapter). The identity prefix in config.json carries the drift-prone features.
- **Recurring cast** with fixed, very distinct looks (hair colour and length, skin, glasses, build). Friends
  make posts social and give the story recurring jokes, but undescribed friends become clones of the character,
  so the exact descriptions live in `config.json` → `character.cast` and the planner refers to them as `{Name}`.
- **Content pillars** and the formats you use, so a week is a mix and not five versions of one idea.
- **Rules**: no real people or brands, no readable text, audience limits.
- **Why this setting**: a real city with seasons, holidays and weather gives the planner free, specific material
  (the plan uses the real calendar of the coming week).

## Story continuity
- `content/log.md` is append-only; each week the job adds a 2-4 sentence summary and one line per post. The planner
  gets the last ~6000 characters, so old weeks fade naturally. Summarise big arcs into the bible by hand now and then.
- Story beats that worked well: small running jokes about one friend, seasonal events, a trip that spans a weekend.
- After a pause in posting, let the story acknowledge it (the character was away, busy, travelling) instead of
  pretending no time passed.
