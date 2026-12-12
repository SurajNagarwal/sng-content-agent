---
name: business-setup
description: Onboard a new business onto this content agent repo - interview the owner, then write business/profile.md, brand-guide.md, accounts.md, the content calendar and the daily schedule. Use when someone forks or first uses the repo, or wants to change their niche, voice, brand or publishing setup.
---

# Business setup (onboarding)

This repo is a reusable content agent. Everything business-specific lives in `business/`. The other skills (`daily-run`, `content-production`, `publishing`, `analytics`) read those files and never hard-code a business.

## 1. Interview the owner
Ask the following in a few short rounds. Skip anything already answered, and offer the current `business/profile.md` values as defaults.

1. **Business:** name, what you do, who approves posts.
2. **Audience and goal:** who it's for, what they should learn, feel or do, and how success is measured (saves, leads, sales).
3. **Language and tone:** language or script (e.g. Hinglish Roman), formality, words to avoid.
4. **Content pillars:** 4–6 themes, plus topics never to cover.
5. **Formats and cadence:** Reels, carousels, posts; how many per day; time slots and time zone.
6. **Rules and compliance:** legal or industry rules, disclaimers, claims to avoid, required sources.
7. **Brand:** colours (hex), font (an uploaded font file or a Google Font), logo or name treatment, example posts or videos they like.
8. **Voice:** an Azure AI Speech neural voice for the business's language (free F0 tier; the owner adds `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` as GitHub Actions secrets). ElevenLabs is optional and paid.
9. **Publishing:** platforms, tools (Buffer, Meta Business Suite and so on), whether everything needs approval (recommended: yes), and the notification preference.
10. **Data:** the Google Sheet to use, or create one with the same tabs as the template: Publishing Calendar, Content Ledger, 90-Day Roadmap, Analytics, Weekly Reports, System Activity Log.

## 2. Write the files
- `business/profile.md`: same sections as the current file. Keep the **No-repeat rule** section.
- `business/brand-guide.md`: palette, fonts, layout, logo rules, on-screen and caption disclaimers.
- `business/accounts.md`: sheet ID, Drive folders, Buffer org and channel IDs, page IDs, voice ID. IDs only, never passwords or tokens.
- To change the renderer colours or brand mark, edit the constants at the top of `skills/content-production/scripts/reel_render.py` and `carousel_render.py`, or pass `"brand"` in the episode spec. Then render one preview and get the owner's OK.

## 3. Build the plan
- Make a 90-day roadmap: 13 weekly themes drawn from the pillars.
- Make a detailed 30-day Publishing Calendar. Every row gets a unique Topic Key, the date, slot, format, hook type and Status = New.
- Check that no Topic Key repeats, and none is already in the Content Ledger.

## 4. Schedule
Create one scheduled task at the owner's chosen time and time zone that runs `skills/daily-run`. Its prompt must be self-contained: the repo name, the sheet ID, the approval rule, the alert rule and "one voice take".

## 5. Confirm
Show the owner the profile summary, the first week of the calendar and one rendered sample, and get their OK before the first publish.
