#!/usr/bin/env python3
"""Make a Reel voiceover (voice.mp3 + words.json) from an episode's scenes.json.

Called by tools/cloud_render.py for jobs that carry a "tts" block, e.g.

  {"type": "reel", "scenes": "scenes.json", "words": "words.json",
   "tts": {"provider": "azure", "voice": "hi-IN-MadhurNeural", "rate": "+0%"}}

What is spoken: each scene's "speak" text if it has one (Devanagari Hindi, with
English terms left in Latin script, reads far better on hi-IN voices), otherwise
its Roman Hinglish "vo". Subtitles always use "vo"; the renderer maps the word
timings onto the vo words by position, so the two only need to say the same thing.

Writes into the episode folder, and these files are committed so a take is never
generated twice:
  voice.mp3    24 kHz mono MP3
  words.json   {"words": [{"text", "start", "end", "type": "word"}], ...}
  tts.json     receipt: provider, voice, characters billed, duration

Providers
  azure   Azure AI Speech (free F0 tier: 0.5M neural characters a month).
          Needs env AZURE_SPEECH_KEY and AZURE_SPEECH_REGION (GitHub secrets).
          Word timings come from the SDK's word-boundary events.
"""
import json, os, pathlib, sys
from xml.sax.saxutils import escape

SCENE_GAP_MS = 250  # short pause between scenes


def spoken_parts(scenes):
    """One string per scene: what the voice will say."""
    parts = []
    for sc in scenes:
        txt = (sc.get("speak") or sc.get("vo") or "").replace("*", "").strip()
        if txt:
            parts.append(txt)
    if not parts:
        raise SystemExit("tts: scenes.json has no vo/speak text")
    return parts


def build_ssml(parts, voice, lang="hi-IN", rate="+0%", pitch="+0%", style=None):
    gap = f'<break time="{SCENE_GAP_MS}ms"/>'
    body = gap.join(escape(p) for p in parts)
    body = f'<prosody rate="{escape(rate)}" pitch="{escape(pitch)}">{body}</prosody>'
    if style:
        body = f'<mstts:express-as style="{escape(style)}">{body}</mstts:express-as>'
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            'xmlns:mstts="https://www.w3.org/2001/mstts" '
            f'xml:lang="{escape(lang)}"><voice name="{escape(voice)}">{body}</voice></speak>')


def azure(ssml, out_mp3):
    """Synthesize with the Azure Speech SDK. Returns [(text, start_s, end_s)]."""
    key = (os.environ.get("AZURE_SPEECH_KEY") or "").strip()
    # Tolerate "Central India", stray spaces or newlines: Azure wants e.g. "centralindia".
    region = "".join((os.environ.get("AZURE_SPEECH_REGION") or "").split()).lower()
    known = {"centralindia", "southindia", "westindia", "eastus", "eastus2", "westus", "westus2", "westus3",
             "centralus", "northeurope", "westeurope", "uksouth", "southeastasia", "eastasia", "japaneast",
             "australiaeast", "canadacentral", "francecentral", "germanywestcentral", "swedencentral",
             "switzerlandnorth", "uaenorth", "koreacentral", "brazilsouth", "southcentralus", "northcentralus"}
    if region and region not in known:
        raise SystemExit(f"tts: AZURE_SPEECH_REGION is not a known region id ({len(region)} characters, "
                         "first letter " + region[:1] + "). Set it to e.g. centralindia")
    if region and not region.isalnum():
        raise SystemExit("tts: AZURE_SPEECH_REGION must be just the region id, e.g. centralindia "
                         f"(got {len(region)} characters that are not letters/digits)")
    if not key or not region:
        raise SystemExit("tts: AZURE_SPEECH_KEY / AZURE_SPEECH_REGION are not set "
                         "(add them under GitHub repo Settings > Secrets and variables > Actions)")
    import azure.cognitiveservices.speech as speechsdk

    cfg = speechsdk.SpeechConfig(subscription=key, region=region)
    cfg.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Audio24Khz96KBitRateMonoMp3)
    synth = speechsdk.SpeechSynthesizer(speech_config=cfg, audio_config=None)
    words = []

    def on_word(evt):
        if evt.boundary_type != speechsdk.SpeechSynthesisBoundaryType.Word:
            return
        start = evt.audio_offset / 10_000_000          # 100-ns ticks -> seconds
        words.append((evt.text, start, start + evt.duration.total_seconds()))

    synth.synthesis_word_boundary.connect(on_word)
    res = synth.speak_ssml_async(ssml).get()
    if res.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        detail = getattr(res, "cancellation_details", None)
        msg = f"{detail.reason}: {detail.error_details}" if detail else str(res.reason)
        raise SystemExit(f"tts: Azure synthesis failed ({msg})")
    out_mp3.write_bytes(res.audio_data)
    return words


PROVIDERS = {"azure": azure}


def make_voiceover(ep_dir, job):
    ep_dir = pathlib.Path(ep_dir)
    cfg = job["tts"]
    provider = cfg.get("provider", "azure")
    if provider not in PROVIDERS:
        raise SystemExit(f"tts: unknown provider {provider!r} (have: {', '.join(PROVIDERS)})")
    spec = json.loads((ep_dir / job.get("scenes", "scenes.json")).read_text())
    parts = spoken_parts(spec["scenes"])
    voice = cfg.get("voice", "hi-IN-MadhurNeural")
    ssml = build_ssml(parts, voice, cfg.get("lang", "hi-IN"), cfg.get("rate", "+0%"),
                      cfg.get("pitch", "+0%"), cfg.get("style"))
    mp3 = ep_dir / job.get("voice", "voice.mp3")
    words = PROVIDERS[provider](ssml, mp3)
    words_path = ep_dir / job.get("words", "words.json")
    words_path.write_text(json.dumps({
        "provider": provider, "voice": voice,
        "words": [{"text": t, "start": round(a, 3), "end": round(b, 3), "type": "word"}
                  for t, a, b in words]}, ensure_ascii=False, indent=1))
    chars = sum(len(p) for p in parts)
    (ep_dir / "tts.json").write_text(json.dumps({
        "provider": provider, "voice": voice, "characters": chars,
        "words": len(words), "duration_s": round(words[-1][2], 2) if words else None},
        indent=1))
    print(f"tts: {ep_dir.name} {provider}/{voice}: {chars} chars, {len(words)} words", flush=True)
    return mp3


if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1])
    make_voiceover(d, json.loads((d / "job.json").read_text()))
