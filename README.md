# SNG Chart Labs: Content Agent (Claude skills)

An AI content agent for **SNG Chart Labs**, a Hinglish founder learning journal about learning Forex safely and legally in India. It researches, scripts, voices (ElevenLabs, Neeraj), renders branded motion Reels and carousels, publishes after the founder approves (Buffer + Meta Business Suite), and analyses performance. It runs every day at 10:00 IST.

> Educational content only. Not investment advice. This project never produces buy or sell calls, signals, predictions or broker promotions.

## Skills
| Skill | What it does |
|---|---|
| `skills/sng-daily-run` | The 10:00 IST routine: analyse → publish approved → produce tomorrow's 2 Reels + 1 carousel → report |
| `skills/sng-content-production` | Research, script, Neeraj voiceover, Reel and carousel rendering, caption, compliance QC (includes the renderers and fonts) |
| `skills/sng-publishing` | Instagram via Buffer; Facebook + Instagram via Meta Business Suite; only rows with Founder Approved = Y |
| `skills/sng-analytics` | 24h / 7d metrics into the Command Centre sheet, weekly report |

Each skill folder is self-contained (a `SKILL.md` plus its references, scripts and assets), so you can install them one by one.

## Install as Claude skills
- **Claude app:** zip a skill folder (for example `skills/sng-content-production`) and upload it under Settings → Capabilities → Skills. Repeat for each skill.
- **Claude Code:** copy the folders into `~/.claude/skills/` (or `.claude/skills/` in a project).

## Connectors the agent expects
Google Sheets + Google Drive (Command Centre), ElevenLabs, Buffer, the built-in browser (Meta Business Suite), and web search.

To let the agent upload videos to Buffer by itself, allow `uploads.buffer.com` (and `elevenlabsusercontent.com` to fetch renders) under claude.ai Settings → Capabilities.

## Cloud pipeline (GitHub Actions)
```
episodes/<EP>/job.json + scenes.json + words.json (+ voice_url or voice.mp3)
        │  git push (by the agent)
        ▼
.github/workflows/render.yml → tools/cloud_render.py → media/<EP>/*.mp4|png + manifest.json
        │  public raw URLs
        ▼
Buffer upload_asset(url) → create_post (only after Founder Approved = Y)
```
The repo must be **public** for Buffer to fetch the raw URLs. It contains no passwords or tokens.

## Render locally
```bash
cd skills/sng-content-production
pip install pillow            # ffmpeg must be on PATH
FONT_DIR=assets/fonts SCENES_FILE=examples/EP01_scenes.json \
WORDS_FILE=examples/EP01_words.json VOICE=voice.mp3 \
OUT=out OUTNAME=EP01.mp4 python3 scripts/reel_render.py

FONT_DIR=assets/fonts SPEC_FILE=examples/EP02_carousel.json OUT=out \
python3 scripts/carousel_render.py
```
Output:
- **Reel:** 1080x1920, 30 fps, H.264 High 4.1 + AAC 48 kHz stereo. Works for Instagram, Facebook and YouTube Shorts.
- **Carousel slides:** 1080x1350 PNG.

## Privacy
`references/accounts.md` in each skill holds account and file IDs (no passwords or tokens). The cloud pipeline needs a public repo; if you'd rather not publish the IDs, keep the skills in a private repo and use a separate public repo for `episodes/` and `media/`.

## Licences
Plus Jakarta Sans is under the SIL Open Font License (`assets/fonts/OFL.txt`). The renderer code is yours to licence as you choose.
