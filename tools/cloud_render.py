#!/usr/bin/env python3
"""Cloud render step used by GitHub Actions (.github/workflows/render.yml).

For every episodes/<ID>/job.json that has no finished render in media/<ID>/,
download the voiceover (if any), render the Reel or carousel and write:
  media/<ID>/<ID>.mp4             (reel)
  media/<ID>/slide_NN.png         (carousel)
  media/<ID>/manifest.json        public raw URLs for Buffer upload_asset(url=...)

job.json:
  {"type": "reel", "scenes": "scenes.json", "words": "words.json",
   "tts": {"provider": "azure", "voice": "hi-IN-MadhurNeural"}}   # voiced here (tools/tts.py)
  add "renderer": "viral" to use scripts/reel_viral.py (viral format v1) instead of reel_render.py
  {"type": "reel", "renderer": "v2", "spec": "../EPV2T/spec.json", "bars": "../EPV2T/bars.csv",
   "voice_url": "https://...mp3", "tempo": 1.25}   # Format v2 Missed Move (scripts/reel_v2.py)
  {"type": "reel", "scenes": "scenes.json", "words": "words.json",
   "voice_url": "https://...mp3"}          # or "voice": "voice.mp3" in the folder
  {"type": "carousel", "spec": "carousel.json"}
  {"type": "carousel_short", "spec": "../EP20/carousel.json", "scenes": "scenes.json", "words": "words.json",
   "tts": {"provider": "azure", "voice": "hi-IN-KunalNeural", "rate": "+30%"}}   # carousel as a voiced Short
  {"type": "recap", "spec": "recap.json"}   # weekly recap: the week's Reels joined into one long video
Set "force": true to re-render. Jobs with "published": true (already posted) are skipped.
A "tts" job is voiced once: voice.mp3 and words.json are committed and reused after that.
A Reel is never rendered without a voice: if the voice is missing the episode fails
and the others still render.
"""
import json, os, pathlib, subprocess, sys, traceback, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tts  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
SK = ROOT / "skills" / "content-production"
FONTS = SK / "assets" / "fonts"
REPO = os.environ.get("GITHUB_REPOSITORY", "OWNER/sng-content-agent")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}"


def run(cmd, env):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, env={**os.environ, **{k: str(v) for k, v in env.items()}})


def render(job_path):
    ep = job_path.parent.name; job = json.loads(job_path.read_text())
    out = ROOT / "media" / ep; man = out / "manifest.json"
    if (man.exists() or job.get("published")) and not job.get("force"):
        return False
    files = []
    if job["type"] == "reel":
        if job.get("renderer") == "v4" and not job.get("force"):   # owner 27 Dec 2026: never duplicate content (checked before any TTS request)
            r = subprocess.run([sys.executable, ROOT / "tools" / "dup_check.py", job_path.parent], capture_output=True, text=True)
            print(r.stdout, r.stderr, flush=True)
            if r.returncode != 0:
                raise SystemExit(f"{ep}: blocked by dup_check (see above); fix the topic, do not force")
        voice = job_path.parent / job.get("voice", "voice.mp3")
        if job.get("tts") and not voice.exists():
            tts.make_voiceover(job_path.parent, job)
        if job.get("voice_url") and not voice.exists():
            urllib.request.urlretrieve(job["voice_url"], voice)
        if not voice.exists():
            raise SystemExit(f"{ep}: no voiceover (add a tts block, voice_url or voice.mp3)")
        out.mkdir(parents=True, exist_ok=True)
        name = f"{ep}.mp4"
        if job.get("renderer") in ("v2", "v3", "v4"):   # v4 = "Trading Class" mentor + student look, owner 26 Dec 2026
            # Format v2 Missed Move (v3 = owner's reference look, 20 Dec 2026, no emoji)
            env = {"FONT_DIR": FONTS, "SPEC_FILE": (job_path.parent / job["spec"]).resolve(),
                   "BARS_FILE": (job_path.parent / job["bars"]).resolve(), "VOICE": voice, "OUT": out, "OUTNAME": name}
            if job.get("tempo"): env["TEMPO"] = job["tempo"]
            words = job_path.parent / job.get("words", "words.json")
            if words.exists(): env["WORDS_FILE"] = words
            run([sys.executable, SK / "scripts" / {"v3": "reel_v3.py", "v4": "reel_v4.py"}.get(job.get("renderer"), "reel_v2.py")], env)
            man.write_text(json.dumps({"episode": ep, "type": "reel", "files": [f"{RAW}/media/{ep}/{name}"]}, indent=1))
            return True
        script = "reel_viral.py" if job.get("renderer") == "viral" else "reel_render.py"
        run([sys.executable, SK / "scripts" / script], {
            "FONT_DIR": FONTS, "SCENES_FILE": job_path.parent / job.get("scenes", "scenes.json"),
            "WORDS_FILE": job_path.parent / job.get("words", "words.json"),
            "VOICE": voice if voice.exists() else "", "OUT": out, "OUTNAME": name})
        files = [name]
    elif job["type"] == "carousel_short":
        # A carousel turned into a voiced YouTube Short (scripts/carousel_short.py)
        voice = job_path.parent / job.get("voice", "voice.mp3")
        if job.get("tts") and not voice.exists():
            tts.make_voiceover(job_path.parent, job)
        if not voice.exists():
            raise SystemExit(f"{ep}: no voiceover (add a tts block)")
        slides = pathlib.Path(os.environ.get("RUNNER_TEMP", "/tmp")) / f"{ep}_slides"
        slides.mkdir(parents=True, exist_ok=True)
        run([sys.executable, SK / "scripts" / "carousel_render.py"], {
            "FONT_DIR": FONTS, "SPEC_FILE": (job_path.parent / job["spec"]).resolve(), "OUT": slides})
        out.mkdir(parents=True, exist_ok=True); name = f"{ep}.mp4"
        run([sys.executable, SK / "scripts" / "carousel_short.py"], {
            "FONT_DIR": FONTS, "SLIDES_DIR": slides, "SCENES_FILE": job_path.parent / job.get("scenes", "scenes.json"),
            "WORDS_FILE": job_path.parent / job.get("words", "words.json"), "VOICE": voice, "OUT": out, "OUTNAME": name})
        files = [name]
    elif job["type"] == "recap":
        # Weekly recap: the week's Reels joined into one long YouTube video (scripts/recap_render.py)
        out.mkdir(parents=True, exist_ok=True); name = f"{ep}.mp4"
        run([sys.executable, SK / "scripts" / "recap_render.py"], {
            "FONT_DIR": FONTS, "SPEC_FILE": job_path.parent / job.get("spec", "recap.json"),
            "MEDIA_DIR": ROOT / "media", "OUT": out, "OUTNAME": name})
        files = [name]
    elif job["type"] == "carousel":
        out.mkdir(parents=True, exist_ok=True)
        run([sys.executable, SK / "scripts" / "carousel_render.py"], {
            "FONT_DIR": FONTS, "SPEC_FILE": job_path.parent / job.get("spec", "carousel.json"), "OUT": out})
        files = sorted(p.name for p in out.glob("slide_*.png"))
    man.write_text(json.dumps({"episode": ep, "type": job["type"],
                               "files": [f"{RAW}/media/{ep}/{f}" for f in files]}, indent=1))
    return True


def main():
    done, failed = [], []
    for job_path in sorted((ROOT / "episodes").glob("*/job.json")):
        try:
            if render(job_path):
                done.append(job_path.parent.name)
        except BaseException as e:  # SystemExit included: one bad episode must not stop the rest
            if isinstance(e, KeyboardInterrupt):
                raise
            traceback.print_exc()
            failed.append(f"{job_path.parent.name} ({e})")
    print("rendered:", ", ".join(done) or "nothing new")
    if failed:
        print("FAILED:", "; ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
