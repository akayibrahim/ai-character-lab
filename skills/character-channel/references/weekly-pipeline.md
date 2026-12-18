# The weekly pipeline in detail

## Planning prompt (in weekly.py)
Things that made plans usable:
- Exact number of posts and their types; reels 4 frames, carousels 4-5.
- "Each frame is ONE photographable moment" with setting, outfit, action, light, time of day. Abstract frames
  ("she feels nostalgic") generate badly.
- Never describe the character's face or hair in scenes; cast only as `{Name}` placeholders; max 2 per frame.
- No readable text, signs, logos, brands, real people, screens with text.
- Frame 1 of a reel is the most striking, motion-rich moment; never a calm establishing shot.
- The real calendar and season of the coming week in the character's city.
- The performance summary of recent posts, so the plan can react (e.g. more of what held attention).
- Output as JSON with a fixed shape; `llm.ask_json` tolerates stray prose around it.
Fixed seeds per frame (derived from the week and position) make runs reproducible and resumable.

## The review gate
An LLM that can read images compares every frame with the master face and the intended scene and rejects:
identity mismatch, a cast member who looks like the character or not like their description, wrong time of day,
text/logos/watermarks, broken anatomy or a CGI look, anything unsuitable. A rejection comes with a rewritten scene;
the frame is regenerated with a new seed, at most twice, then dropped. In practice it catches most hand and
clone problems. It is still a model judging a model: the human preview stays.

## Failure handling
- Every step is resumable from `plan.json` (frames already generated or approved are kept).
- Heavy work waits for AC power and for other GPU jobs; the LLM wrapper waits for a usage-limit reset instead
  of failing the night.
- If anything raises, a notification says which step failed; the next night's run continues.

## Cost
All local except the LLM calls (a subscription CLI, no per-token billing in this setup). A week is roughly
20-25 images at ~100 s each plus review rounds: about an hour of GPU time at night.
