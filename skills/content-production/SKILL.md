---
name: content-production
description: Produce SNG Chart Labs Instagram/Facebook content end to end - research, Hinglish script, Hindi voiceover (Azure AI Speech free tier, voiced in GitHub Actions), branded motion Reel (1080x1920) and carousel (1080x1350) renders, caption and compliance QC. Use when making any SNG Reel, carousel or episode.
---

# SNG content production

SNG Chart Labs is a founder learning journal ("main seekh raha hoon, aap bhi seekho") teaching Indian beginners to learn Forex safely and legally. Read `business/brand-guide.md` before making anything; it is locked.

## Output per day
- **No duplicates (owner, 27 Dec 2026):** add the `dup` block to spec.json and a row to `business/content-history.json`, then run `python3 tools/dup_check.py episodes/EPxx` (also `--also EPyy` for the same day's sibling) before pushing; the cloud render refuses a duplicate. Rules: `business/format-v2.md` top note.
- **Current (owner, 26 Dec 2026): look v4 "Trading Class"**, renderer `scripts/reel_v4.py` (job `"renderer": "v4"`): mentor + student dialogue, checklist tabs, real chart in a cream card, two Gemini voices in one request (`tts.speakers`). Spec: `business/format-v2.md` top note; example `episodes/EPV4T/`. Fonts: Playfair Display (OFL) + Plus Jakarta Sans.
- **New Reels use the viral format** (`references/viral-format.md`, renderer `scripts/reel_viral.py`, job `"renderer": "viral"`): 30-40 s. Older episodes keep `reel_render.py`.
- **2 motion Reels:** 45-60 s (classic format), 1080x1920, 30 fps, H.264 High 4.1, AAC 48 kHz stereo, faststart. One file works for Instagram Reels, Facebook Reels and YouTube Shorts.
- **Carousels: stopped by the owner on 15 Dec 2026.** Don't make carousels or carousel Shorts (sections 5b and 6 are kept only for reference).

## Steps

### 1. Pick the topic
Read `business/profile.md` first: it sets the niche, language, pillars, cadence and rules. Everything SNG-specific below is that profile's example.

**No repeats.** Before scripting, check the row's Topic Key against the Content Ledger tab. If it is already there, don't make it: pick the next unused topic and log the swap. Never re-voice or re-render an episode that already has `media/<EP>/manifest.json`.

Take the next row from the Publishing Calendar in the Command Centre sheet (IDs in `business/accounts.md`). Check the facts on official sources first (federalreserve.gov, ecb.europa.eu, rbi.org.in, bls.gov, sebi.gov.in) and write each source into the production row. For a date-driven topic (CPI, a rate decision), use only released numbers.

### 2. Write the script (Hinglish, Roman script)
- Hook in the first 2 seconds: a question or an Indian everyday analogy (FD, bank, chai, cricket).
- One concept per post. 110-150 spoken words for a Reel.
- Write numbers as they should be spoken ("point two five percent") and show digits on screen.
- End with the takeaway, "Yeh sirf education hai, trading advice nahi", the next topic, and "Follow karo SNG Chart Labs".
- Split the script into scenes following `references/spec-format.md`. Each scene's `vo` is exactly what is spoken during it.

### 3. Compliance check (block if any fail)
- No buy or sell calls, signals, targets or price predictions.
- No broker, app or platform names or links.
- Hypothetical charts are labelled "Hypothetical".
- The India framing is correct: RBI-authorised entities, recognised exchanges (NSE, BSE, MSE), FEMA, RBI Alert List.
- The caption ends with the disclaimer from the brand guide.

### 4. Voiceover (Azure AI Speech, free tier; from 13 Dec 2026)
The voice is made inside the GitHub render workflow (`tools/tts.py`), not by a connector. Nothing to call: put a `tts` block in `job.json` (step 5) and push.
- Voice: the one set in `business/brand-guide.md` (default `hi-IN-KunalNeural`, native Hindi male, from 14 Dec 2026). Same voice on every Reel.
- **Free allowance:** 500,000 characters a month on the F0 tier. A Reel is about 800–900 characters (≈ 3 Reels a day = 80K a month). Each episode writes `episodes/<EP>/tts.json` with the characters used. If a month's total in `tts.json` files passes 400K, warn the owner.
- **What it reads:** each scene's `speak` if set, otherwise its `vo`. hi-IN voices read Devanagari far better than Roman Hinglish, so give every Reel scene a `speak` line in Devanagari Hindi, saying the same words as `vo`, and keep English terms in Latin ("stop loss", "R:R", "NSE"). Write numbers as words. Subtitles still come from `vo`.
- Word timings come back with the audio and are saved as `words.json`. `voice.mp3`, `words.json` and `tts.json` are committed, so a take is never made twice.
- If the workflow fails with "AZURE_SPEECH_KEY / AZURE_SPEECH_REGION are not set" or an Azure error, don't retry in a loop: tell the owner and leave the row at Script Ready.
- ElevenLabs (Neeraj `H9oourY5nVeVuzarh4D5`, `eleven_v4`) is retired for new Reels. Use it only if the owner asks. EP01–EP15 keep their ElevenLabs voices; never re-voice them.

### 5. Render the Reel
The motion design is word-synced. Lines, cards, chips and chart marks animate in when Neeraj says the matching word, highlighted words pulse while they are spoken, and subtitles pop word by word over floating particles, with a sky wipe between scenes. Write scene visuals that reuse the spoken words, and use `say` / `word` (see the spec) to pin a trigger.

**Path C, GitHub Actions (preferred, works in the cloud).**
1. Commit `episodes/<EP>/scenes.json` and `job.json` to the repo:
   `{"type": "reel", "scenes": "scenes.json", "words": "words.json", "tts": {"provider": "azure", "voice": "hi-IN-KunalNeural", "rate": "+25%"}}`
   (Kunal at +0% is slow; +25% keeps a 140-word classic script near 60 s, +30% keeps a 100-word viral script near 35 s.)
   (Older form, still supported: `voice_url` with an audio URL, or a committed `voice.mp3` plus `words.json`.)
2. The `Render SNG content` workflow voices the episode, renders it, and commits `media/<EP>/` with `manifest.json` (public URLs) and the voice files. A Reel with no voice fails instead of rendering silent. The other episodes still render.
3. Pass those URLs to Buffer `upload_asset(url=...)`.

**Path A, the ElevenLabs sandbox (unattended).**
1. Build the script: `python3 scripts/build_sandbox.py scripts/reel_render.py`.
2. Add a `sandbox` node (`eleven_sandbox`) with that script, `timeout_seconds` 180, and output `reel.mp4` (video).
3. Wire the inputs:
   - `voice` (audio): the pinned take
   - `font_bold` and `font_regular` (text): base64 from `scripts/encode_fonts.py`, kept as reusable text nodes in the flow
   - `scenes` and `words` (text): inline JSON
4. Run it once.

**Path B, local (when the sandbox is busy or the audio is on disk).**
```
FONT_DIR=assets/fonts SCENES_FILE=scenes.json WORDS_FILE=words.json VOICE=voice.mp3 \
OUT=out OUTNAME=SNG_EP01_Topic.mp4 python3 scripts/reel_render.py
```
A 53-second Reel renders in about 20 seconds. Add `SNAPS=3,20,45 SNAPDIR=out` to save preview frames.

The renderer stops with an error rather than silently falling back if a font is missing or corrupt. Never publish anything rendered in a fallback font.

### 5b. Carousel as a YouTube Short (from 14 Dec 2026)
Every carousel also gets a voiced slideshow Short, because carousels can't go to YouTube and get little Instagram reach.
- Folder `episodes/<EP>S/` with `scenes.json` (one scene per slide: `slide`, `vo`, `speak`, same rules as Reels: vo/speak word counts equal, 70-90 words, end with the comment question + "Yeh sirf education hai, follow karo SNG Chart Labs") and
  `job.json`: `{"type": "carousel_short", "spec": "../<EP>/carousel.json", "scenes": "scenes.json", "words": "words.json", "tts": {"provider": "azure", "voice": "hi-IN-KunalNeural", "rate": "+30%"}}`
- Renderer: `scripts/carousel_short.py` (slide card, karaoke captions on top, music bed, whoosh per slide). Output `media/<EP>S/<EP>S.mp4`.
- It goes to YouTube only (and, if the owner wants, Facebook Reels). Put its URL in the carousel row notes; it is approved together with the carousel.

### 5c. Weekly recap video (Thursday)
`episodes/RECAP_W<n>/recap.json`: `{"title", "sub", "lessons": [{"ep": "EP16", "title": "Hawkish vs Dovish"}, ...], "outro"}` and job `{"type": "recap", "spec": "recap.json"}`. Use the week's published Reels only. Renderer `scripts/recap_render.py` adds an intro card, a LESSON n card before each Reel and a subscribe outro. It is a regular (long) YouTube video, not a Short; it needs owner approval like every post.

### 6. Render the carousel
Write a spec (`references/spec-format.md`, example `examples/EP02_carousel.json`) and render it:
- **Locally:** `FONT_DIR=assets/fonts SPEC_FILE=spec.json OUT=out python3 scripts/carousel_render.py`
- **In the sandbox:** use one node per slide with `SLIDE=n`, because a sandbox node produces only one output file.

### 7. QC before review
- Look at the preview frames: no text overflow, subtitles readable, the hypothetical label is visible, and the brand mark is small.
- Run `ffprobe` and check: 1080x1920, 30 fps, h264 High, aac 48000 2ch.
- Write the caption: hook line, 2-3 short Hinglish lines, the takeaway, a next/follow CTA, the full disclaimer, and 6-10 hashtags.
- Set the Calendar status to **Ready for Review** and fill in the Final Caption. Log the action in System Activity Log.
- Publishing is a separate skill (`publishing`) and only runs after Founder Approved = Y.

## Files
- `scripts/reel_viral.py`: viral-format Reel renderer (default from EP19). Scene types: big, road, promise, meter, spread, spike, stamp, checklist, comment.
- `scripts/reel_render.py`: classic motion Reel renderer. Scene types: hook, compare, stat, chart, chips, bullets, rule, end.
- `scripts/carousel_render.py`: carousel renderer. Slide types: cover, point, steps, compare, formula, rule, cta.
- `scripts/build_sandbox.py`: wraps a renderer for the ElevenLabs sandbox (≤27 KB).
- `scripts/encode_fonts.py`: subsets a font and encodes it as base64 for the sandbox.
- `assets/fonts/`: Plus Jakarta Sans ExtraBold, Medium and ExtraBoldItalic (SIL OFL, see OFL.txt).
- `examples/`: EP01 Reel scenes and word timings, and the EP02 carousel spec.
