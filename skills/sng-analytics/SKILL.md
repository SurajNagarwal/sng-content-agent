---
name: sng-analytics
description: Pull 24h and 7d performance for SNG Chart Labs Instagram and Facebook posts into the Command Centre Analytics tab, compare formats, slots and hooks, and write the weekly report. Use for daily checks and the Thursday review.
---

# SNG analytics

## Daily (part of the 10:00 IST run)
1. **Find the posts to check:** posts published yesterday get a 24h check, and posts published 7 days ago get a 7d check. Both come from the Publishing Calendar (columns 24h Check / 7d Check).
2. **Instagram:** use Buffer `get_post` (with metrics) for each post, or `get_aggregated_post_metrics` for a date range.
3. **Facebook:** open Meta Business Suite → Insights → Content in the built-in browser and read reach, plays, reactions, comments, shares and saves for each post.
4. Append one row per post per check to **Analytics**: date, Content ID, platform, check point (24h/7d), format, slot, hook type, reach, plays/impressions, likes, comments, shares, saves, follows. The ARRAYFORMULA columns compute the Engagement Rate and the Save + Share Rate. Don't overwrite them.
5. Tick the check column on the Calendar row and log the action in System Activity Log.

## Metrics that matter (education account)
- **Save + Share rate** is the main signal: it means people want to come back to it or teach someone.
- **3-second hold / average watch time** for Reels shows whether the hook works.
- **Completion rate** for Reels, and **swipe-through** (reach on the last slide vs the first) for carousels.
- **Follows per post.**

## Weekly (Thursday)
- Compare Reels vs carousels, the 09:00 / 13:30 / 19:30 slots, and hook types (question, analogy, number, myth).
- Find the top 3 posts and the bottom 3, and say why for each in one line.
- Make 3 concrete changes for next week (slot, hook style, topic) and propose next week's 21-post calendar.
- Write it to **Weekly Reports** and send the founder a 5-line summary.

Never present a guess as data. If a number can't be read, leave it blank and say so.
