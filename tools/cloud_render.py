#!/usr/bin/env python3
"""Cloud render step used by GitHub Actions (.github/workflows/render.yml).

For every episodes/<ID>/job.json that has no finished render in media/<ID>/,
download the voiceover (if any), render the Reel or carousel and write:
  media/<ID>/<ID>.mp4             (reel)
  media/<ID>/slide_NN.png         (carousel)
  media/<ID>/manifest.json        public raw URLs for Buffer upload_asset(url=...)

job.json:
  {"type": "reel", "scenes": "scenes.json", "words": "words.json",
   "voice_url": "https://...mp3"}          # or "voice": "voice.mp3" in the folder
  {"type": "carousel", "spec": "carousel.json"}
Set "force": true to re-render. Jobs with "published": true (already posted) are skipped.
"""
import json, os, pathlib, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SK = ROOT / "skills" / "sng-content-production"
FONTS = SK / "assets" / "fonts"
REPO = os.environ.get("GITHUB_REPOSITORY", "OWNER/sng-content-agent")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}"


def run(cmd, env):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, env={**os.environ, **{k: str(v) for k, v in env.items()}})


def main():
    done = []
    for job_path in sorted((ROOT / "episodes").glob("*/job.json")):
        ep = job_path.parent.name; job = json.loads(job_path.read_text())
        out = ROOT / "media" / ep; man = out / "manifest.json"
        if (man.exists() or job.get("published")) and not job.get("force"):
            continue
        out.mkdir(parents=True, exist_ok=True); files = []
        if job["type"] == "reel":
            voice = job_path.parent / job.get("voice", "voice.mp3")
            if job.get("voice_url") and not voice.exists():
                urllib.request.urlretrieve(job["voice_url"], voice)
            name = f"{ep}.mp4"
            run([sys.executable, SK / "scripts" / "reel_render.py"], {
                "FONT_DIR": FONTS, "SCENES_FILE": job_path.parent / job.get("scenes", "scenes.json"),
                "WORDS_FILE": job_path.parent / job.get("words", "words.json"),
                "VOICE": voice if voice.exists() else "", "OUT": out, "OUTNAME": name})
            files = [name]
        elif job["type"] == "carousel":
            run([sys.executable, SK / "scripts" / "carousel_render.py"], {
                "FONT_DIR": FONTS, "SPEC_FILE": job_path.parent / job.get("spec", "carousel.json"), "OUT": out})
            files = sorted(p.name for p in out.glob("slide_*.png"))
        man.write_text(json.dumps({"episode": ep, "type": job["type"],
                                   "files": [f"{RAW}/media/{ep}/{f}" for f in files]}, indent=1))
        done.append(ep)
    print("rendered:", ", ".join(done) or "nothing new")


if __name__ == "__main__":
    main()
