# Business profile

The agent reads this file first, every run. It decides what to make, for whom, in what voice and how to publish. To use this repo for another business, run the `business-setup` skill or edit this file, `brand-guide.md` and `accounts.md`.

## 0. Brand-match rule (owner, 15 Dec 2026, applies to every chat and run)
- This is the **SNG Chart Labs** project. Instagram: **@sngchartlab**. Facebook page: SNG Chart Lab.
- Before making any change on any platform (Buffer, SuperProfile, Meta, YouTube, Drive), check that the account, page name, handle, slug and links all match SNG Chart Labs / @sngchartlab. If they don't match, stop and tell the owner before changing anything.
- Every link we put in the Instagram bio, captions or video endings must point to an SNG Chart Labs page.
- Exception the owner approved (15 Dec 2026): SuperProfile products are hosted in the owner's `eliteconversionhub` account. That is allowed only if the product page itself is SNG-branded and we link only the product page (slug `sngchartlab-...`), never the store.

## 1. Business
- **Name:** SNG Chart Labs
- **Owner / approver:** Suraj Nagarwal (founder). Nothing goes public without his approval.
- **What it is:** a founder learning journal: "main seekh raha hoon, aap bhi seekho".
- **Niche:** Forex education for Indian beginners. How to learn safely and legally under Indian law.
- **Audience:** Indian beginners aged 18–35, mobile-first, Hinglish speakers.
- **Goal:** trust and education, measured by saves, shares and follows. No selling.

## 1a. CURRENT FORMAT (owner, 20 Dec 2026): read business/format-v2.md top notes FIRST; they override everything older here
- **From 26 Dec 2026: look v4 "Trading Class"** (`renderer: "v4"`, mentor + student checklist lesson on a cream editorial card, real chart; spec in `format-v2.md` top note). Every new video uses it; v3 below is history.
- Every day: **2 Missed Move videos** (09:00 and 19:30 IST) in **look v3** (`renderer: "v3"`, the owner's 9 reference Reels). **No emoji anywhere.** Voice Gemini Puck.
- Old basics topics in the Publishing Calendar are NOT produced (rows are marked "Replaced"); carousels stopped; the ElevenLabs/Azure notes below are history.
- Failed approved posts are retried at 12:00 and 14:00 IST (scheduled task "SNG failed-post retry").

## 1b. Direction from 15 Dec 2026 (read first)
- New main theme: **learn trading and trade with AI**. 2 videos a day (09:00 Missed Move chart study, 19:30 Trade with AI). Full spec: `business/format-v2.md`.
- Transition: until the owner approves the first v2 test video, keep making 1-2 basics Reels a day from the calendar. After approval, follow `format-v2.md` only.
- Voice: ElevenLabs Neeraj again once the owner has ElevenLabs Pro (test 2-3 voices first).

## 2. Content
- **Language and tone:** Hinglish in Roman script. Simple, friendly, Indian analogies (FD, chai, cricket). One concept per post.
- **Pillars:**
  1. Foundations
  2. India legal (RBI, FEMA, NSE/BSE/MSE, RBI Alert List)
  3. Charts and price action (education only)
  4. Risk and psychology
  5. Macro news recaps (released facts only)
  6. Founder journey
- **Formats and cadence:** 3 posts a day.
  - Reel A at 09:00 IST: motion design, 45–60 s, 1080x1920.
  - ~~Carousel at 13:30 IST~~: **stopped by the owner on 15 Dec 2026. Make no new carousels or carousel Shorts.** Calendar carousel rows are on hold until the owner gives the new plan.
  - Reel B at 19:30 IST.
- **Hook types to rotate:** Question, Analogy, Visual-first, Story, Myth-buster, Number/List.
- **Weekly:** weekly report (the Thursday learning-journal carousel is stopped, 15 Dec 2026).

## 3. Rules (compliance)
- Education only: no buy or sell calls, signals, targets or predictions. No broker, app or platform names or links.
- Label hypothetical charts. Every fact needs an official source (federalreserve.gov, bls.gov, rbi.org.in, ecb.europa.eu, nseindia.com).
- India framing: forex only with RBI-authorised entities, on authorised ETPs or recognised exchanges (NSE, BSE, MSE), for permitted purposes under FEMA.
- On-screen disclaimer and caption disclaimer: see `brand-guide.md`.

## 4. No-repeat rule
- Every post has a **Topic Key** (Publishing Calendar column W).
- When a post goes live, set **Done ✓** (column X) and append it to the **Content Ledger** tab.
- Never make or post a Topic Key that is already in the Content Ledger. The only exception is when the owner explicitly asks for a repeat or a "part 2"; then use a new key ending in `-part-2`.
- Topics come from the Publishing Calendar (next 30 days, detailed) and the 90-Day Roadmap tab (weekly themes). Every Thursday, extend the calendar by one week from the next roadmap theme, with new unique keys.

## 5. Production
- **Voice:** Azure AI Speech (free F0 tier, 500K characters a month), `hi-IN-KunalNeural` (native Hindi male voice, chosen by the owner on 14 Dec 2026), one take per Reel, voiced in GitHub Actions by `tools/tts.py`. Scripts stay simple Hinglish. 13-14 Dec: Madhur (EP16, EP18). Before 13 Dec 2026: ElevenLabs Neeraj.
- **Visual style:** see `brand-guide.md`. Renderers: `skills/content-production/scripts/`.
- **Rendering:** GitHub Actions (`episodes/<EP>/` → `media/<EP>/`).

## 6. Publishing
- **Approval:** the owner sets Founder Approved = Y in the Publishing Calendar, or replies "approve EPxx".
- **Instagram:** Buffer, using media URLs from GitHub.
- **Facebook:** Buffer Facebook page channel (Meta Business Suite as a fallback).
- **YouTube:** Buffer YouTube channel. Every Reel is also posted as a YouTube Short, in the evening window 19:30-21:00 IST. Every Thursday a weekly recap video (the week's Reels joined) goes to YouTube. Max 2 YouTube uploads a day until the owner confirms the channel is phone-verified. See `skills/publishing/references/youtube.md`. See `skills/publishing/references/youtube.md` for titles, descriptions and tags.
- **Alerts:** a push notification immediately on any blocker, plus a daily summary.

## 7. Schedule
- The agent runs daily at 10:00 IST (Asia/Kolkata).
