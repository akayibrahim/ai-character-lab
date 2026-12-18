# Reels: attention, hooks, music

## What the numbers said
Early reels were a slideshow of 4 still frames with slow zoom and crossfades, no text, no sound. Average watch
time was under 2 seconds: people scrolled past before anything happened. Changes made after that:
1. **Hook text over the first 3 seconds** (`<post_dir>/hook.txt`, max 8 words, upper third, heavy white font on a
   dark box): it should create curiosity or a joke ("POV: you said just one drink"), never describe the photo.
2. **Strongest frame first**: action or laughter, not an establishing shot.
3. **A question at the end of every caption** to invite comments.
4. **Music** on every reel (a mood without clips in `music/<mood>/` gives a silent reel and a warning).
It is too early to say how much each helped; measure with `insights.py` (`ig_reels_avg_watch_time`, views, reach)
and let the planner see the numbers.

## Music
The API cannot attach Instagram's licensed music library, so audio has to be baked into the file and shows as
"Original audio". Options:
- Clips you have the rights to, in `music/<mood>/`. `media.py` picks the least recently used clip of the reel's
  mood, fades and loudness-normalises it, and refuses a result that is effectively silent.
- Generate a pool locally with an open music model. ACE-Step 1.5 (MIT-licensed code and weights) ran on the same
  Mac: ~24 instrumental clips in four moods in one evening, ~10 GB of model downloads on first run. Generated
  music varies a lot in quality; a person should listen and reject the bad ones before they are used.

## Video format
1080x1920, ~3.2 s per frame, 0.5 s crossfades, alternate slow zoom in/out, H.264 + AAC, `+faststart`.
Reel frames are generated at 864x1536 and upscaled; that was sharp enough on a phone.
