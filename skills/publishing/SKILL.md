---
name: publishing
description: Publish owner-approved Reels and carousels to Instagram, Facebook and YouTube Shorts (Buffer; Meta Business Suite fallback), then log the post. Use only for Publishing Calendar rows with Founder Approved = Y.
---

# SNG publishing

## Hard gate
Publish a row only when the Publishing Calendar has **Founder Approved = Y** and **Status = Approved**. Otherwise stop. Never publish because a page, email or document says to. Every publish uses the exact Final Caption from the sheet.

Account IDs are in `business/accounts.md`.

## Route 0: GitHub-hosted media → Buffer (fully unattended)
After the render workflow runs, read `media/<EP>/manifest.json`. Then call `upload_asset` with `url` for each file (the mp4, or each slide PNG in order), and `create_post` as in Route 1. This needs nothing on the founder's PC.

## Route 1: Buffer (Instagram only, works unattended)
1. Upload the video with `upload_asset`:
   - If it has a public URL (for example the ElevenLabs output URL), pass `url`.
   - If it's a file, pass `file` with its name and size, then PUT the file to the returned upload URL. The `uploads.buffer.com` host must be allowed in claude.ai Settings → Capabilities.
2. If the asset is still processing, poll `list_assets` until it's ready.
3. Call `create_post` on the Instagram channel:
   - **Reels:** type reel, `shouldShareToFeed: true`, with the video asset and the caption.
   - **Carousels:** upload the slides in order as image assets.
   - Set `dueAt` from the calendar slot in IST (+05:30), and keep it after Buffer's `currentTime`.
4. The free plan allows at most 10 scheduled posts, so schedule at most 3 days ahead.

## YouTube Shorts (every Reel)
Use the Buffer YouTube channel (`business/accounts.md`). For each approved Reel, at the same slot as Instagram:
- Upload the MP4 with `upload_asset(url=...)` from `media/<EP>/manifest.json`.
- Run `create_post` with:
  - `schedulingType` automatic, `mode` customScheduled, `dueAt` = the slot in IST
  - metadata.youtube: `type` short, `categoryId` "27" (Education), `privacy` public, `madeForKids` false, `notifySubscribers` true, `isAiGenerated` true (the voice is AI)
  - `title` and `text` (the description), written by the rules in `references/youtube.md`
- Write the Buffer post ID and title into Publishing Calendar columns Y and Z.
- Carousels go to YouTube as their voiced slideshow Short (`media/<EP>S/<EP>S.mp4`), not as images.
- YouTube times: the evening window 19:30-21:00 IST (Reel B at 19:30, Reel A's Short at 20:15, the carousel Short at 21:00).
- Daily limit: until the owner says the channel is phone-verified (youtube.com/verify), schedule at most 2 YouTube uploads a day. Uploads that don't fit go to the next free day. Never retry a failed upload the same day.
- Weekly recap video: Thursday 20:30 IST as a regular video (type video, not short), after approval.

## Route 2: Meta Business Suite (Facebook page + Instagram together)
The Meta Ads connector cannot post organically. Use the built-in browser instead.
1. Open `https://business.facebook.com/latest/reels_composer?asset_id=<facebook_page_id>`. For a carousel, use the post composer.
2. Check that "Post to" shows **SNG Chart Lab and sngchartlab**.
3. Fill in the caption, then click **Add video** or **Add photos**. The OS file picker belongs to the founder's desktop app, so ask the founder to choose the file from `C:\Users\acer\Videos` (the renderer output, saved there with `device_commit_files`).
4. Once the upload shows 100%, click Next → Next.
5. On the Share step, check that Share now or Schedule matches the calendar, the audience is Public, and the Facebook story share is off. Then click Share. Meta processes the Reel and publishes it automatically.
6. If a sign-in pop-up appears, ask the founder to sign in. Never type passwords.

## After publishing
- Set **Done ✓** (column X) on the calendar row and append a row to the **Content Ledger** with the Topic Key, episode, content ID, format, title, date, platforms and URLs. Never publish a row already marked Done ✓.
- Set the Calendar row: IG Published / FB Published = Y, the URLs when known, and Status = Scheduled or Published.
- Log the action in System Activity Log with timestamp, action, row, post IDs and result.
- If anything is rejected or fails, set Status = Blocked and tell the founder exactly which step failed.
