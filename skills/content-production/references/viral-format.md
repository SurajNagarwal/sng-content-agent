# Viral format v1 (from Dec 2026, EP19 onwards)

Taken from two reference Reels with millions of views (see the project doc "Viral Reel Format v1"). Use this for every new Reel unless the founder says otherwise. The brand look (white, Sky, Navy, Plus Jakarta Sans) does not change.

## Rules
- 30-40 s, about 100-110 spoken words, `tts.rate` "+35%".
- 0-1.5 s: the hook is the payoff. One giant word or number (`big` scene). No intro.
- One continuous canvas: beats drift in and out, no wipes (`reel_viral.py` does this).
- Karaoke captions at the top, from `vo`. Wrap 1 key word per sentence in `*...*` inside `vo`: it gets a Sky pill when spoken.
- Numbered beats (`num` 1, 2, 3) and a `promise` scene ("3 cheezein") so the viewer knows how long is left.
- Something moves every 1-2 s: use the mock-up scenes (meter, spread, spike, road, checklist).
- A twist beat in the middle or near the end (`stamp`, e.g. "trade mana hai? NAHI").
- End on a comment question (`comment`), not a keyword that promises a DM, plus Save/Follow and "Yeh sirf education hai".
- Compliance is unchanged: Hypothetical labels on every chart or mock-up, no signals or broker names, full disclaimer in the caption.

## job.json
{"type": "reel", "renderer": "viral", "scenes": "scenes.json", "words": "words.json",
 "tts": {"provider": "azure", "voice": "hi-IN-KunalNeural", "rate": "+30%"}}

## Scene types (scripts/reel_viral.py)
| type | fields |
|---|---|
| big | `lines` (giant; `*x*` = Sky with underline, `~x` = Sky italic sub-line), `say` [per line trigger word], `chip`, `chip_say` |
| road | analogy card: `tag`, `big`, `say` (word that starts the bike) |
| promise | `title`, `items` [3 labels], `note` |
| meter | `num`, `label`, `say` (people fade), `bar_say`, `bar_to` (0-1), `bar_label` |
| spread | `num`, `label`, `say` (gap widens) |
| spike | `num`, `label`, `say` (spike candle), `chip` |
| stamp | `lines`, `stamp` (e.g. NAHI), `say`, `sub` |
| checklist | `title`, `items` [{`head`, `say`}] |
| comment | `type_text` (what the comment box types), `say`, `save_say` |
| candles | `num`, `label`, `bars` [[o,h,l,c],...] (hypothetical units), `say` (start drawing), `draw_time`, `level` {`y`,`label`,`say`,`col`}, `line` {`pts` [[i,v],[j,v]],`say`,`col`}, `marks` [{`i`,`text`,`say`,`pos` up/down,`col`}], `chip`/`chip_say`, `foot` (default "Hypothetical chart"). Colours: sky, red, green, navy, deep. Added 19 Dec 2026 (EP31). |

Preview without a voice: `FONT_DIR=assets/fonts SCENES_FILE=... OUT=out SNAPDIR=out SNAPS_ONLY=1 SNAPS=1,5,10 python3 scripts/reel_viral.py`

## Sound (from 13 Dec 2026)
`reel_viral.py` mixes the voice with an original synthesized music bed (112 BPM, Am-F-C-G, ducked about 9 dB under the voice) and UI sound effects on every visual beat: whoosh (scene change), boom (hook), pop (chips, badges), tick (checklist), vroom (analogy bike), hit (spike), stamp, typing keys and a ding (comment posted). All generated in `scripts/sfx_mix.py`, so there is no copyright music. Turn off with `"sound": false` or just the bed with `"music": false` in scenes.json.

## Voice
Default (owner choice, 14 Dec 2026): Azure `hi-IN-KunalNeural`, native Hindi male voice, rate +30%. Alternative if the owner asks:  Preferred: Gemini TTS (`"provider": "gemini"`, voice `Puck` = upbeat or `Fenrir` = excitable, with a `style` direction). It needs the `GEMINI_API_KEY` GitHub secret. The free tier allows about 10 requests a day, so voice each Reel once. Word timings come from Azure Speech-to-Text on the Gemini take.
