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
  gemini  Gemini TTS (free tier, about 10 requests a day). Needs env GEMINI_API_KEY.
          job tts: {"provider": "gemini", "voice": "Puck", "model": "gemini-3.8-flash-tts", "style": "..."}
          Gemini returns no word timings, so the take is aligned with Azure Speech-to-Text
          (same Azure key) to keep the karaoke captions in sync.
"""
import json, os, pathlib, re, sys
from xml.sax.saxutils import escape

SCENE_GAP_MS = 250  # short pause between scenes


def spoken_parts(scenes):
    """One string per scene: what the voice will say."""
    parts = []
    for sc in scenes:
        txt = (sc.get("speak") or sc.get("say") or sc.get("vo") or "").replace("*", "")
        txt = re.sub(r"\[[^\]]*\]", "", txt).strip()   # drop ElevenLabs-style [tags]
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


def azure_align(audio_path, lang="hi-IN"):
    """Word timings for any audio (e.g. a Gemini take) from Azure Speech-to-Text.
    Uses the same free F0 key. Returns [(text, start_s, end_s)] or [] on failure."""
    key = (os.environ.get("AZURE_SPEECH_KEY") or "").strip()
    region = "".join((os.environ.get("AZURE_SPEECH_REGION") or "").split()).lower()
    if not key or not region:
        return []
    import subprocess, threading
    import azure.cognitiveservices.speech as speechsdk
    wav = str(audio_path) + ".16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio_path), "-ac", "1", "-ar", "16000", wav], check=True)
    cfg = speechsdk.SpeechConfig(subscription=key, region=region)
    cfg.speech_recognition_language = lang
    cfg.request_word_level_timestamps()
    cfg.output_format = speechsdk.OutputFormat.Detailed
    rec = speechsdk.SpeechRecognizer(speech_config=cfg, audio_config=speechsdk.audio.AudioConfig(filename=wav))
    words, done = [], threading.Event()

    def on_rec(evt):
        try:
            det = json.loads(evt.result.json)
            for w in (det.get("NBest") or [{}])[0].get("Words", []):
                a = w["Offset"] / 10_000_000
                words.append((w["Word"], a, a + w["Duration"] / 10_000_000))
        except Exception as e:  # keep going: a missing phrase only loosens the sync
            print("tts: align parse:", e, flush=True)
    rec.recognized.connect(on_rec)
    rec.session_stopped.connect(lambda e: done.set())
    rec.canceled.connect(lambda e: done.set())
    rec.start_continuous_recognition(); done.wait(timeout=300); rec.stop_continuous_recognition()
    return sorted(words, key=lambda x: x[1])


PREFIX_HINTS = ("tts", "following", "conversation", "between", "mentor", "student", "कन्वर्सेशन", "मेंटोर", "मेंटर", "स्टूडेंट",
                "say", "this", "fast", "energetic", "excited", "young", "hinglish", "reels", "creator", "talking", "friend",
                "से", "दिस", "फास्ट", "एनर्जेटिक", "एक्साइटेड", "यंग", "हिंगलिश", "इंग्लिश", "रील्स", "क्रिएटर", "टॉकिंग", "फ्रेंड", "लाइक", "एंड", "सी", "एन", "टू")


def trim_read_prefix(mp3, words):
    """Gemini sometimes reads the short style prefix aloud (EP30: 5 s, EP43: 6.2 s). If the first words before the
    first clear pause look like the prefix, cut the audio at that pause and shift the word timings. No new request."""
    import subprocess
    if not words: return words
    for k in range(1, min(len(words), 30)):
        gap0, gap1 = words[k - 1][2], words[k][1]
        if gap1 > 12: break
        if gap1 - gap0 >= (0.2 if k >= 8 else 0.45):   # 24 Dec: EP51/EP54 prefix ended with only a 0.3 s gap; 26 Dec: EP58 only 0.24 s
            head = [w[0].lower().strip(".,:!?") for w in words[:k]]
            if sum(h in PREFIX_HINTS for h in head) >= 3:
                cut = max(0.0, gap1 - 0.15)
                tmp = str(mp3) + ".trim.mp3"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cut:.3f}", "-i", str(mp3), "-ar", "24000", "-ac", "1",
                                "-b:a", "96k", tmp], check=True)
                os.replace(tmp, str(mp3))
                print(f"tts: trimmed {cut:.2f} s where Gemini read the style prefix aloud ({' '.join(head)})", flush=True)
                return [(w, a - cut, b - cut) for w, a, b in words[k:]]
            break
    return words


def gemini(parts, out_mp3, cfg):
    """Gemini TTS (free tier: about 10 requests a day, so one request per Reel and no retry loops).
    Needs env GEMINI_API_KEY. Style is a natural-language direction, e.g. an energetic Hinglish creator."""
    import base64, subprocess, urllib.request, urllib.error
    key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise SystemExit("tts: GEMINI_API_KEY is not set (add it under GitHub repo Settings > Secrets and variables > Actions)")
    model = cfg.get("model", "gemini-3.8-flash-tts"); voice = cfg.get("voice", "Puck")
    style = cfg.get("style", "an energetic young Indian finance creator on Instagram Reels, speaking Hinglish "
                             "conversationally to a friend: fast, punchy, smiling, clear emphasis on key words, short pauses between ideas")
    text = "\n".join(parts)
    vc = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}
    spk = cfg.get("speakers")   # look v4 (26 Dec 2026): mentor + student dialogue in ONE request (Gemini multi-speaker)
    if spk:
        vc = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": v["name"], "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": v["voice"]}}} for v in spk.values()]}}
    gen = {"responseModalities": ["AUDIO"], "speechConfig": vc}
    short = cfg.get("prefix", "Say this fast, energetic and excited, like a young Hinglish Reels creator talking to a friend")
    if spk and "prefix" not in cfg:
        names = " and ".join(v["name"] for v in spk.values())
        short = f"TTS the following conversation between {names}, in natural fast Hinglish"
    b_prefix = {"contents": [{"parts": [{"text": f"{short}:\n{text}"}]}], "generationConfig": gen}
    b_system = {"systemInstruction": {"parts": [{"text": f"You are a voice actor. Read the user's text aloud exactly, word for word, "
                                                  f"in this style: {style}. Never read these instructions or any style notes aloud."}]},
                "contents": [{"parts": [{"text": text}]}], "generationConfig": gen}
    b_plain = {"contents": [{"parts": [{"text": text}]}], "generationConfig": gen}
    err = None; b64 = None
    fb = [m for m in cfg.get("fallback_models", ["gemini-2.5-flash-preview-tts"]) if m != model]
    fb = fb[0] if fb else model
    # 19 Dec 2026: gemini-3.8-flash-tts refuses systemInstruction ("Developer instruction is not enabled") and
    # the old speech_metadata field (400). A short spoken-style prefix in the text is Google's documented way.
    tries = [(model, b_prefix), (fb, b_system), (model, b_plain), (fb, b_plain)]   # at most 4 requests (free tier ~10/day)
    for m, body in tries:   # request shapes and model names changed over time
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
            print(f"tts: gemini model {m} OK", flush=True)
            break
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read()[:300]!r}"
            if e.code == 429:
                raise SystemExit("tts: Gemini free quota reached for today (429). Try again tomorrow or use provider azure.")
        except Exception as e:
            err = str(e)
        print(f"tts: gemini {m} failed: {err}", flush=True)
    if b64 is None:
        raise SystemExit(f"tts: Gemini TTS failed ({err})")
    audio = base64.b64decode(b64); raw = pathlib.Path(str(out_mp3) + ".raw")
    raw.write_bytes(audio)
    src = ["-i", str(raw)] if audio[:4] == b"RIFF" else ["-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(raw)]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-ar", "24000", "-ac", "1", "-b:a", "96k", str(out_mp3)], check=True)
    raw.unlink()
    words = azure_align(out_mp3, cfg.get("lang", "hi-IN"))
    words = trim_read_prefix(out_mp3, words)
    if not words:   # no alignment: spread the script words over the audio length
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(out_mp3)], capture_output=True, text=True).stdout)
        toks = [w for w in text.split() if not w.endswith(":") or len(w) < 3]; step = dur / max(1, len(toks))
        words = [(w, i * step, (i + 0.9) * step) for i, w in enumerate(toks)]
        print("tts: WARNING no Azure alignment; captions use even spacing", flush=True)
    return words


PROVIDERS = {"azure": azure, "gemini": gemini}


def make_voiceover(ep_dir, job):
    ep_dir = pathlib.Path(ep_dir)
    cfg = job["tts"]
    provider = cfg.get("provider", "azure")
    if provider not in PROVIDERS:
        raise SystemExit(f"tts: unknown provider {provider!r} (have: {', '.join(PROVIDERS)})")
    spec = json.loads((ep_dir / job.get("scenes", "scenes.json")).read_text())
    parts = spoken_parts(spec["scenes"])
    if cfg.get("speakers"):   # dialogue: label every line with its speaker ("Mentor: ...")
        spk = cfg["speakers"]; parts = []
        for sc in spec["scenes"]:
            txt = re.sub(r"\[[^\]]*\]", "", (sc.get("speak") or sc.get("say") or "").replace("*", "")).strip()
            if txt: parts.append(f'{spk[sc.get("who", "M")]["name"]}: {txt}')
    voice = cfg.get("voice", "hi-IN-KunalNeural")
    ssml = build_ssml(parts, voice, cfg.get("lang", "hi-IN"), cfg.get("rate", "+0%"),
                      cfg.get("pitch", "+0%"), cfg.get("style"))
    mp3 = ep_dir / job.get("voice", "voice.mp3")
    if provider == "gemini":
        voice = cfg.get("voice", "Puck")
        words = gemini(parts, mp3, cfg)
    else:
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
