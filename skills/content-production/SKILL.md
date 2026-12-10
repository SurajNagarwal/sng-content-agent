---
name: content-production
description: Produce SNG Chart Labs Instagram/Facebook content end to end - research, Hinglish script, Neeraj voiceover on ElevenLabs, branded motion Reel (1080x1920) and carousel (1080x1350) renders, caption and compliance QC. Use when making any SNG Reel, carousel or episode.
---

# SNG content production

SNG Chart Labs is a founder learning journal ("main seekh raha hoon, aap bhi seekho") teaching Indian beginners to learn Forex safely and legally. Read `business/brand-guide.md` before making anything; it is locked.

## Output per day
- **2 motion Reels:** 45-60 s, 1080x1920, 30 fps, H.264 High 4.1, AAC 48 kHz stereo, faststart. One file works for Instagram Reels, Facebook Reels and YouTube Shorts.
- **1 carousel:** 6-8 slides, 1080x1350 PNG.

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

### 4. Voiceover (ElevenLabs)
- Voice: **Neeraj**, `H9oourY5nVeVuzarh4D5`, model `eleven_v4`. Never use another voice.
- Check credits first (`account_get_usage`). About 800 credits per 50-second take.
- Create one flow per episode (`creative_create_flow`), add a TTS node with the full joined `vo` text, and run it with `generations_count: 1`.
- Read the word timings from `creative_get_flow_run_status` (the `words` array). Pin the take with `creative_add_flow_asset_node`.
- If a generation call fails, never repeat it in the same turn, because each call charges.

### 5. Render the Reel
The motion design is word-synced. Lines, cards, chips and chart marks animate in when Neeraj says the matching word, highlighted words pulse while they are spoken, and subtitles pop word by word over floating particles, with a sky wipe between scenes. Write scene visuals that reuse the spoken words, and use `say` / `word` (see the spec) to pin a trigger.

**Path C, GitHub Actions (preferred, works in the cloud).**
1. Commit `episodes/<EP>/scenes.json`, `words.json` and `job.json` to the repo. Put the ElevenLabs audio URL in `voice_url` (it expires in about 2 hours), or commit `voice.mp3`.
2. The `Render SNG content` workflow renders the episode and commits `media/<EP>/` plus `manifest.json` with public URLs.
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
- `scripts/reel_render.py`: motion Reel renderer. Scene types: hook, compare, stat, chart, chips, bullets, rule, end.
- `scripts/carousel_render.py`: carousel renderer. Slide types: cover, point, steps, compare, formula, rule, cta.
- `scripts/build_sandbox.py`: wraps a renderer for the ElevenLabs sandbox (≤27 KB).
- `scripts/encode_fonts.py`: subsets a font and encodes it as base64 for the sandbox.
- `assets/fonts/`: Plus Jakarta Sans ExtraBold, Medium and ExtraBoldItalic (SIL OFL, see OFL.txt).
- `examples/`: EP01 Reel scenes and word timings, and the EP02 carousel spec.
