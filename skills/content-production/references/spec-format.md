# Spec formats

Text markup used everywhere:
- `*word*` is a key word, shown in Sky Blue with an underline (Navy with a white underline on Sky cards).
- A line starting with `~` is an accent line, shown in Sky Blue italic. Use one per scene at most.

## Reel scenes (`scenes` input of reel_render.py)

```json
{
  "episode": "EP01",
  "series": "LEARNING JOURNAL",
  "disclaimer": "Educational content only. Not investment advice.",
  "tail": 0.8,
  "scenes": [ { "type": "...", "vo": "Roman Hinglish voiceover for this scene", "...": "..." } ]
}
```

Every scene needs `vo`: the exact Roman Hinglish words spoken during that scene. The subtitles and scene timings come from the `vo` text matched to the TTS word timings by position.

Optional `speak` (Reels voiced by `tools/tts.py`): the same sentence in Devanagari Hindi for the voice, with English terms kept in Latin script and numbers written as words, e.g. `"vo": "Stop loss trading ka brake hai."`, `"speak": "Stop loss ट्रेडिंग का ब्रेक है।"`. Keep about the same number of words as `vo` so the subtitles stay in sync. Without `speak`, the voice reads `vo`.

Animations follow the voice. Each headline line, card, chip and bullet enters at the moment its words are spoken, so put the spoken word in the visual (or set `say`). Key words (`*word*`) pulse with a glow and sparks while they are spoken. Subtitles pop word by word, and a sky wipe runs between scenes.

Optional on every scene: `section`, which overrides the top-left label (defaults: hook THE QUESTION, compare SAMJHO, stat THE NUMBER, chart ON THE CHART, chips WHAT TO WATCH, bullets KEY POINTS, rule THE RULE, end TAKEAWAY).

| type | fields |
|---|---|
| hook | `kicker` (small label), `lines` [..], `size` (default 86) |
| compare | `title`, `cards` [{`name`, `value`, `sub`, `win`, `say`}] x2, `arrow` (text under arrow), `note` |
| stat | `kicker`, `value` (auto-fits), `dir` up/down, `lines` |
| chart | `title`, `candles` [[o,h,l,c],...], `marks` [{`i`, `label`, `pos` top/bottom, `color`, `word` or `at` sec}], `levels` [{`y`, `label`, `color`, `at`}], `build` sec, `note` (must say Hypothetical) |
| chips | `title`, `items` [{`head`, `sub`, `say`}] (2-4); each chip enters when its `say` word (or head) is spoken |
| bullets | `title`, `items` [text] |
| rule | `lines` [..], `size` (default 64) |
| end | `kicker` (default AAJ KA TAKEAWAY), `takeaway`, `lines`, `next` |

Colours for `color`: sky, navy, sun/amber, up/green, down/red.

Word timings (`words` input): the TTS result's `{"words":[{"text","start","end"}]}`, read from `creative_get_flow_run_status` for the chosen take.

## Carousel spec (`spec` input of carousel_render.py)

```json
{ "episode": "EP02", "disclaimer": "...", "slides": [ { "type": "...", "...": "..." } ] }
```

| type | fields |
|---|---|
| cover | `kicker`, `title`, `sub`, `tag` |
| point | `num`, `title`, `bullets` [..], `example` (optional), `card_h` |
| steps | `title`, `items` [{`head`, `sub`, `n`}] x4 (2x2 grid; optional `n` replaces the badge number), `highlight` (0-3, the card index to fill Sky) |
| compare | `title`, `cards` [{`name`, `value`, `points` [..], `win`}] x2, `win_label`, `note` |
| formula | `title`, `formula`, `fsize`, `rows` [[label, value]], `note` |
| rule | `lines` [..], `size` |
| cta | `takeaway`, `next` |

6-8 slides; always start with cover and end with rule + cta. Env `SLIDE=n` renders one slide to `$OUT/slide.png`; without it all slides are written as `slide_NN.png`.

`say` is a spoken word that triggers an element (for example "pehla", "doosra", "teesra"). `word` does the same for a chart mark.
