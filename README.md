# Content Agent (Claude skills): example business SNG Chart Labs

An AI content agent for **SNG Chart Labs**, a Hinglish founder learning journal about learning Forex safely and legally in India. It researches, scripts, voices (Azure AI Speech, free tier, in GitHub Actions), renders branded motion Reels and carousels, publishes after the founder approves (Buffer + Meta Business Suite), and analyses performance. It runs every day at 10:00 IST.

> Educational content only. Not investment advice. This project never produces buy or sell calls, signals, predictions or broker promotions.

## How it works
1. **Your business lives in `business/`:** `profile.md` (niche, audience, language, pillars, cadence, rules, no-repeat rule, publishing), `brand-guide.md` and `accounts.md`. The skills read these and hard-code nothing.
2. **New user?** Fork the repo, then ask Claude to run the **`business-setup`** skill. It interviews you, rewrites `business/`, builds a 90-day roadmap and a detailed 30-day calendar with unique topics, and creates your daily scheduled task.
3. **Every day,** `daily-run` analyses, publishes only approved posts, produces the next posts, and sends you notifications and a report.
4. **No repeats:** every post has a unique Topic Key. Live posts are ticked **Done ✓** and logged in the **Content Ledger** sheet tab, and the agent never makes a ledger topic again unless you ask.

## Skills
| Skill | What it does |
|---|---|
| `skills/business-setup` | Onboarding: interview the owner, write `business/`, build the 90-day plan, schedule the agent |
| `skills/daily-run` | Daily routine: analyse → publish approved → produce (no repeats) → plan on Thursdays → alert and report |
| `skills/content-production` | Research, script, voiceover, word-synced Reel and carousel rendering, caption, compliance QC |
| `skills/publishing` | Buffer / Meta Business Suite, approved rows only, then ledger update |
| `skills/analytics` | 24h / 7d metrics and the weekly report |

## Install as Claude skills
- **Claude app:** zip a skill folder (for example `skills/content-production`) and upload it under Settings → Capabilities → Skills. Repeat for each skill.
- **Claude Code:** copy the folders into `~/.claude/skills/` (or `.claude/skills/` in a project).

## Connectors the agent expects
Google Sheets + Google Drive (Command Centre), Buffer, the built-in browser (Meta Business Suite), and web search.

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
cd skills/content-production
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
