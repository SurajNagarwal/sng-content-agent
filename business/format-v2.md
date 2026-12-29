# SNG Chart Labs: Format v2, "Learn trading and trade with AI" (decided 15 Dec 2026)

The owner set this format on 15 Dec 2026, in one live session.

> **SEARCH-LED 7-DAY TEST, 31 Dec 2026 - 7 Jan 2027 (owner, 29 Dec 2026, live chat, after the growth report).** These rules override everything below for rows marked "search-led 7-day test" in the Publishing Calendar (rows 65-88). Owner's words: "focus on what exactly people are searching on the Instagram and the Facebook and the video on the YouTube... it should be interest grabbing and attention grabbing video that have the 2 seconds of hook"; "we are not going to approve the comment keyword checklist... for this CTA... check the bio and you will get the link"; "proceed with the new method"; "test for next 7 days".
> - **Topic = a search phrase people already type** (each row's "Search phrase"). India's #1 trending search of 2026 was "Gold rate today" and #6 "Silver rate today" (Google Year in Search, 9 Dec 2026), so gold/silver topics lead. Each row in the calendar already holds the topic, the hook, the chart and the facts to verify.
> - **Hook in the first 2 seconds:** the first frame shows the payoff or the pain as one giant line, and the first spoken line says it. Never open with the date, the pair or the timeframe.
> - **Length 30-35 s, one idea.** No MSS/FVG/sweep jargon in the first 10 s (say "trap", "stop hunt", "fake breakout"). Look v4 Trading Class stays, and every video still uses a real chart (Tauric bars) with the hypothetical label.
> - **CTA = bio link only:** "Poori research link bio mein" + a follow line ("Follow karo: roz 1 trading sawal, 30 second mein"). **No comment keyword, no Auto-DM.** The Move Finder coupon card goes on at most 1 video in 3; the product link stays in the bio.
> - **Captions:** line 1 = the hook in different words from the voiceover, then a 3-line summary, the bio-link line, the full disclaimer and 6-8 hashtags.
> - **Instagram:** post as Trial Reels (metadata.instagram.trialReelGraduationStrategy "automatic") when the account qualifies; if Buffer refuses, post as a normal Reel and note it.
> - **YouTube:** only these search-led videos go to YouTube, with the title in column Z. Buffer currently refuses every YouTube upload ("maximum ... in a day (0)"): the owner must phone-verify the channel at youtube.com/verify. Until then, don't attempt YouTube posts more than once a day.
> - **Production:** the 10:00 run produces D+1 and D+2 as usual. Gemini TTS free tier is about 10 requests a day, so produce ahead when possible, but never more than the free limit.
> - **EP77 is marked "Part 2 of EP04":** it needs the owner's OK before production (Topic Key rule).
> - **After 7 Jan:** a results report comparing these 16 videos with the previous 28 (views, average watch, shares, saves, follows, Facebook reach). If there's no growth, the owner and the agent pick a new direction.

> **NO DUPLICATES, owner 27 Dec 2026 (live chat): "this is your responsibility to check each time, don't duplicate any content. I saw video that say 23 dec ki subah and 22 ki sham repeatedly".** Found on 27 Dec: 4 videos in a row about 23 Dec (EP51, EP52, EP53, EP54), two of them on the same BTC 23 Dec chart (EP51's window ran from 22 Dec night into 23 Dec morning), EP46 repeated EP41's lesson, EP55 repeated EPV4T's lesson (withdrawn before posting), EP58 repeats EP47's lesson (on hold). Hard rules from now on:
> - Every episode's spec.json carries a `dup` block (pair, chart_date, lesson key, hook) and gets a row in `business/content-history.json` BEFORE rendering. `tools/dup_check.py` runs in the cloud before any TTS request and blocks the render on a duplicate. Never use `force` to get past it.
> - One video per pair per chart day, and no chart window that overlaps another video's window on the same pair (no "22 ki shaam + 23 ki subah" crossovers).
> - No two videos on the same publish day from the same chart date. Spread the chart dates (e.g. one from yesterday, one from 2-3 days back on a different market) and never more than 2 videos in a row about the same chart date.
> - A lesson key (e.g. no-mss-no-trade, no-fill-dont-chase, perfect-setup-still-loses) is not used again within the last 15 videos.
> - The hook never opens with the date ("23 Dec ko..."): open with the student's question or the moment ("Student ne sweep pe sell kar diya..."); the date goes inside the video. No two hooks in the last 10 start with the same 3 words.
> - Before asking for approval and before scheduling, re-check the pending videos against what is already posted or scheduled (Buffer + Content Ledger), not only against the last 5.

> **LOOK v4 "Trading Class", owner 26 Dec 2026 (live chat, reference Reel sent): "whatever you will create use this way of representation... change the methodology and type of representation"; "new videos after schedule going through this way only".** Every video produced from now on (anything not already scheduled in Buffer) uses `reel_v4.py` (job `"renderer": "v4"`). Our content stays ours (real charts from Tauric bars, our liquidity strategy, Move Finder ending, compliance); what changes is the method and the presentation:
> - **Method: a mentor + student lesson built around a checklist.** Title = "<action> se pehle <N> check" (e.g. "Sell se pehle 4 check", "Entry se pehle 3 check"). The student asks the beginner's question or makes the beginner's move ("ye kya hai?", "toh ab buy?", "maine sell le liya"); the mentor answers and walks through the checks one by one on the real chart. Each check ticks green (passed) or crosses red (failed) in the header tabs. End on the summary card ("Aapki checklist" with every row ticked or crossed, SAVE ribbon, one verdict line), then the comment question, then the Move Finder coupon (exact wording from `products.md`).
> - **Look:** cream paper page, serif title with a red accent part, "TRADING CLASS" / "<pair · TF>" small caps, step tabs; one card holding the real chart (hollow up / filled down candles), dashed liquidity line, red sweep wick + italic "sweep", blue MSS line, green hatched FVG, entry/stop box with 1:N lines; red rubber stamps ("ABHI NAHI", "CHASE MAT KARO"), yellow sticky notes for the student's question, red italic margin notes. Below the card: MENTOR (navy M) left, STUDENT (maroon S) right, active speaker filled with a live voice meter, karaoke caption between them (key word underlined). "Sirf education ke liye · investment advice nahi" + @sngchartlab under them. One continuous canvas, no punch-zooms, calm pencil/tick/stamp SFX. No emoji anywhere.
> - **Voice:** one Gemini multi-speaker request per video: Mentor = Puck (the owner's voice), Student = Leda (job `tts.speakers`). Tempo 1.2.
> - **Length:** 45-55 s (dialogue needs a little more time than v3); short lines, 3-8 words per caption chunk.
> - **Spec fields** (see `episodes/EPV4T/spec.json`): `title`, `title_accent`, `kicker`, `checks[{name, sub, icon: liq|sweep|mss|fvg|rr|fib}]`, `verdict`, `product`; per scene `who` (M/S), `step`, `card`, `check [i, ok|fail|skip, delay_s]`, `stamp`, `note`, `ask` (+ `_at` positions), `summary`, `product`, plus the v3 `marks` / `reveal_to` / `anchor`. Setup adds `mss_ok` (false = MSS did not happen) and `mss_window`. Crop the chart window to about 35-45 candles; the liquidity line may start off-screen.
> - Everything else above (daily output, dates, variety, honesty rule, approval, YouTube, retries, compliance) is unchanged. The chart is always real data with the "Hypothetical study, not a signal" label in the card footnote (the reference's "Example chart" is not used: we never invent a chart).
> - Already-made v3 videos (EP57, EP58 for 28 Dec) and anything already scheduled stay as they are unless the owner asks for a remake.

> **DAILY OUTPUT, owner 20 Dec 2026 (live chat): "do it now everyday 2 videos of Missed Move".** Every day = 2 Missed Move videos in look v3 (09:00 and 19:30 IST), no "Trade with AI" video until the owner asks again. How the 10:00 production run makes them:
> - Make tomorrow's 2 videos (D+1 09:00 and D+1 19:30) from the latest complete IST day's charts (yesterday). Two different markets (rotate BTC/USDT, ETH/USDT, XAUUSD, EURUSD; FX/gold have no weekend bars), or two clearly different setups. Find setups by code (rules below), keep the honesty rule (at least 1 in 5 a miss).
> - Say the date, never "kal" (the video goes out 1-2 days after the move): e.g. "20 Dec ko Ethereum pe...".
> - Each video gets its own row in the Publishing Calendar (replace any old-format row in that slot), Topic Key `missed-move-<YYYY-MM-DD>-<pair>-<tf>`, Final Caption with no emoji and the full disclaimer, Status Ready for Review. The 22:00 run asks for approval and schedules. YouTube: Buffer allows 1 upload a day, so only the 09:00 video goes to YouTube.
> - Voice: Gemini Puck, one request per video (free tier ~10/day); tts.py trims the read-aloud style prefix automatically.
> - **Rejected = dropped, owner 21 Dec 2026 (live chat): "whatever I rejected don't take it back and ask for that, you have to drop that".** A video the owner rejects, or lets lapse unapproved, is dropped for good: mark its calendar row DROPPED, never re-produce, re-ask or re-schedule it, and never mention it in approval requests or reminders. (EP44 dropped 21 Dec.)
> - **Variety, owner 21 Dec 2026: "people get bored to see one thing only each and every time".** Before making a video, compare it with the last 5 published Missed Move videos (Content Ledger). If the hook, setup shape (e.g. equal lows -> sweep -> MSS -> FVG -> 1:N "in one candle") or lesson is the same as a recent one, don't make it: find another direction or angle instead. Rotate, for example: a different setup type (PDH/PDL sweep, Asian range, trendline liquidity, breaker, order block), a miss and why, a "what the beginner did vs what the chart did" story, a timeframe comparison (15m vs 1h of the same day), a myth-buster, a weekly recap of the best and worst setups, or one rule explained on 3 past charts. Two videos on the same day must differ in angle, not only in pair. Only real data mapping (real bars, marks on the real chart) is uploaded; never invent a chart.
> - **YouTube, owner 21 Dec 2026 (live chat): "if you missed then upload every day for YouTube in Buffer and don't schedule, make it published".** Every day, one approved Short goes to YouTube. A YouTube Short that was missed or failed is published with Buffer `shareNow` (publish immediately), never re-scheduled for later. Buffer's YouTube limit counts 24 h from the last upload, so publish the missed Short as soon as 24 h have passed since the previous YouTube upload (check `sentAt` of the last sent YouTube post first; one attempt, no retry loop).
> - **Retries (owner 20 Dec):** an approved post that Buffer fails to publish is retried at 12:00 and 14:00 IST by the scheduled task "SNG failed-post retry".

> **LOOK v3, owner 20 Dec 2026 (live chat): "this type only and don't add any emoji".** The owner sent 9 reference Reels. All v2 videos now use `reel_v3.py` (job `"renderer": "v3"`): **no emoji and no emoji characters anywhere (video, title, captions, post text)**; the chart is the hero (full-width light chart panel), title bar on top + "WATCH TILL THE END", big glowing condensed captions under the chart (white, one key word yellow/green/red), hand-drawn red circles on equal lows and the sweep, red arrows, blue liquidity zone, black MSS line, grey FVG box, green/red position box with 1:1-1:N ticks, "15 MIN TF" + @sngchartlab in the panel, punch-zoom on each step, "LINK IN BIO" ending. Old basics Reels (EP31-EP42 rows) are never produced or posted. The emoji BEGINNER/MENTOR skit layout below is retired. First v3 video: EP43.

> **LIVE since 19 Dec 2026 (owner: "Approved new version only").** Only v2 videos are made, approved and published from now on. The old basics Reels (EP27, EP28, EP30-EP36 in the old viral format) are **not published**. Carousels stay stopped. **Voice: Google Gemini TTS** (`provider: gemini`, voice `Puck`, as in test option G, tempo 1.25), chosen by the owner on 19 Dec; this replaces the ElevenLabs Neeraj plan below. Missed Move timing: the 09:00 video studies the previous IST day's chart, so it is produced in the 22:00 IST run (the day's chart up to then) or early the same morning.

## Daily output: 2 videos
| Slot (IST) | Video | What it is |
|---|---|---|
| 09:00 | **Missed Move** | Yesterday's real chart. The move a liquidity setup would have caught (or a day it failed), explained step by step. |
| 19:30 | **Trade with AI** | How to use AI to read and mark a chart, using the same strategy. Naming AI assistants (ChatGPT, Claude, Gemini) is allowed. Never name brokers, exchanges or trading apps. |
Both go to Instagram and Facebook Reels. YouTube Shorts: **Buffer allows 1 YouTube upload per day**, so post the Missed Move Short on YouTube and move any extra Shorts to free days.

## Missed Move: how to make it
1. **Pick the chart yourself, every day.** Choose the market people research most that day (BTC/USDT, XAUUSD, EURUSD, ETH/USDT; rotate). Data: Tauric `list_crypto_history` / `list_fx_history` (15m and 1h bars, recent window). Draw the chart in our own renderer: no platform screenshots, no platform logos.
2. **Find the move from yesterday (IST day)** with the strategy below. Crop to the part that matters (about 60-120 candles).
3. **Bottom label (always):** `<date of the move> · <pair> · <timeframe> · Hypothetical study, not a signal`, e.g. `14 Dec 2026 · BTC/USDT · 15m`.
4. **Honesty rule: hits and misses.** Most days show a move the setup caught. Some days (at least 1 in 5) show where the same setup failed and why. Never claim "you would have made X"; say "setup ne yahan se 1:3 tak move diya" with R multiples only, no money amounts.
5. **No forward calls.** Never say what price will do next. Every video is about a move that is already over.

## The strategy (taken from the owner's 9 reference videos and the Move Finder study)
Liquidity first, then confirmation:
1. **Mark liquidity:** previous day high/low (PDH/PDL), Asian session high/low, equal highs/lows, trendline touches, the prior swing.
2. **Sweep:** a wick takes that level and the candle closes back inside.
3. **MSS / BOS:** price closes through the last swing on the other side (within about 12 candles).
4. **FVG / demand-supply zone:** the imbalance left by the displacement candle (within about 6 candles).
5. **Entry, stop and targets:** entry on the return to the FVG, stop beyond the sweep wick, targets drawn as 1:1 to 1:5 lines; mark which were reached.
Move Finder (XAUUSD M5, 1 year) supports the teaching: sweep + MSS + FVG points reached 1:2 in 50% and 1:3 in 34% of cases, against 24% / 16% for all swing points. **But** MSS and FVG are only known after the swing, so real entries come later and at worse prices; it shows where moves start, not a tested edge. Say this whenever these numbers are used.

## Look and feel (from the reference videos, made faceless)
- **Layout:** top 40% = emoji character(s) (narrator emoji + "beginner" emoji) reacting: shocked, thinking, facepalm, celebrating; bottom 60% = the chart. This copies the references' face-plus-chart split without a real face.
- **Chart marks animate in on the spoken word:** hand-drawn circles on the sweep, a purple liquidity line, a dashed MSS line, an orange FVG box, a red/green R:R box, 1:1-1:5 dotted lines with ✓ / ✗.
- **Big bold captions** with one coloured key word (green = good, red = danger, yellow = key term), as in the references ("BOS", "FVG", "DEMAND ZONE", "STRONG LOW").
- **Title bar at the top** for the whole video (e.g. "YAHAN SE 1:4 MOVE MISS HUA 🎯").
- **Skits:** characters (beginner and mentor) act out the mistake, e.g. "maine breakout pe buy kiya…", "wahi toh liquidity thi 😅".
- Colours: still waiting for the owner's look reference. Until then, use the dark chart theme (the references are mostly dark charts with bright marks) with the brand Sky Blue as the accent.

## Sound and voice
- **ElevenLabs Neeraj** (`H9oourY5nVeVuzarh4D5`, eleven_v4, one take, generations_count 1) once the owner buys ElevenLabs Pro. The v2 test video (15 Dec) gave 3 voice options; the owner picks one, and no more multi-voice tests are made. Check credits before every generation; never repeat a paid call.
- High energy: a punchy beat, plus whoosh, boom, pop, riser and "ding ✓" when a target is reached.
- Tone: curious and emotional ("touch the heart"). The hook makes the viewer feel they missed something ("Kal ye move dekha? Sirf 4 candle mein 1:4…").

## ElevenLabs credit budget (owner, 15 Dec 2026: credits are expensive)
The owner bought 30,000 credits on 15 Dec; 17,566 were left at 22:50 IST (reset about 15 Jan 2027). Every run follows these rules:
1. **One voice, one take.** Never generate several voices or takes for a choice. The voice is fixed once the owner picks it.
2. **Short scripts:** 30-40 s, about 650 characters (about 170 credits). Trim the script before generating, never after.
3. **Product ending is recorded once** (`assets/audio/move_finder_ending.mp3`) and joined onto every video; never re-voice it.
4. **Estimate first, cap 400 credits a day.** Call `account_get_usage` and `creative_generate_speech` with `estimate_only` before every generation. If the day's total would pass 400 credits, or fewer than 3,000 credits are left, stop and ask the owner.
5. Never repeat a paid call to retry. Log every generation's credits in the System Activity Log.
6. If credits run short, fall back to Azure (free tier) and tell the owner.

## Hook and angle
- 30-40 s. A curiosity hook in the first 2 seconds, then the skit, the 5 steps on the chart, the result (✓ or ✗), and the lesson.
- **Ending (every video):** comment question + the product ending from `business/products.md` (exact wording) + "Yeh sirf education hai."

## Products (₹199 each, Superprofile; link in bio)
1. **Move Finder XAUUSD M5 (1 year)**: the existing PDF (Drive `1rIlHxwQAbDLqS2MWd1EsdTqnPGm-P222`). Sell as a research study, not a strategy.
2. **Move Finder BTC/USDT (1 year)**: still to build. It needs 1 year of 5m or 15m BTC/USDT data. Tauric only holds about 2 weeks of intraday bars, so the owner must supply the data export or approve another source.
The owner creates the Superprofile pages and sends the links; the agent writes the listing copy.

## Compliance (unchanged, plus crypto)
- Education only: no buy/sell calls, signals, targets or predictions for the future. No broker, exchange or trading-app names or links. Every chart is labelled "Hypothetical study, not a signal".
- Forex in India: only with RBI-authorised entities, on ETPs or recognised exchanges (NSE, BSE, MSE), under FEMA; check the RBI Alert List. XAUUSD and EURUSD charts are studies only; never suggest trading them on overseas platforms.
- Crypto: say "crypto is high risk and unregulated in many ways; India taxes it; learn before you risk money". Never name an exchange.
- Nothing goes public without the owner's approval.

## Open items (ask the owner)
- ~~Owner, 19 Dec 2026: update the v2 video format as soon as possible.~~ Done 20 Dec: look v3 (see top). EP30 (the first live v2) was approved on the current look as a stopgap. Get the owner's new look and changes, then update reel_v2.py before more v2 videos.
- The 19:30 "Trade with AI" video has no renderer yet.
- Look reference for colours (dark vs light).
- Superprofile links for both products.
- ElevenLabs Pro bought? Then make the v2 test video with 2-3 voices.
- BTC/USDT 1-year data source for product 2.
- Audio of the reference videos was not transcribed (no speech-to-text tool here); the strategy above comes from their on-screen charts and captions.
