#!/usr/bin/env python3
"""Weekly recap video for YouTube: joins the week's rendered Reels into one
vertical video (1080x1920, 30 fps, H.264 High, AAC 48 kHz stereo) with a short
title card before each lesson and an intro + outro card. Over 3 minutes, so
YouTube treats it as a regular video, not a Short.

Env: SPEC_FILE ({"episode", "title", "sub", "lessons": [{"ep": "EP16", "title": "..."}], "outro"}),
     MEDIA_DIR (repo media/ folder), FONT_DIR, OUT, OUTNAME.
"""
import json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
WHITE = (255, 255, 255); SKY = (14, 165, 233); NAVY = (11, 31, 58); MUTED = (100, 116, 139); GRID = (236, 244, 252); SUN = (255, 196, 0)
FD = os.environ.get("FONT_DIR", "")
FB = os.path.join(FD, "PlusJakartaSans-ExtraBold.ttf"); FR = os.path.join(FD, "PlusJakartaSans-Medium.ttf")
for p in (FB, FR):
    if not os.path.exists(p):
        raise SystemExit(f"recap_render: brand font missing: {p}")
def font(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)

def wrap(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > maxw and cur: out.append(cur); cur = w
        else: cur = t
    return out + ([cur] if cur else [])

def card(path, kicker, title, sub=""):
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    for x in range(0, W, 54): d.line([x, 0, x, H], fill=GRID)
    for y in range(0, H, 54): d.line([0, y, W, y], fill=GRID)
    d.ellipse([W - 300, 52, W - 286, 66], fill=SKY); d.text((W - 278, 46), "SNG Chart Labs", font=font(22, False), fill=MUTED)
    f = font(36); kw = d.textlength(kicker, font=f)
    d.rounded_rectangle([(W - kw) / 2 - 28, 640, (W + kw) / 2 + 28, 706], 33, fill=SUN); d.text(((W - kw) / 2, 650), kicker, font=f, fill=NAVY)
    y = 760; ft = font(84)
    for ln in wrap(d, title, ft, W - 140):
        d.text(((W - d.textlength(ln, font=ft)) / 2, y), ln, font=ft, fill=NAVY); y += 104
    if sub:
        fs = font(40, False)
        for ln in wrap(d, sub, fs, W - 160):
            d.text(((W - d.textlength(ln, font=fs)) / 2, y + 30), ln, font=fs, fill=SKY); y += 56
    d.text((60, H - 300), "Educational only. Not investment advice.", font=font(24, False), fill=MUTED)
    d.rectangle([0, H - 14, W, H], fill=SKY); im.save(path)

ENC = ["-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k"]

def still(png, secs, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", str(secs), "-i", png, "-f", "lavfi", "-t", str(secs),
                    "-i", "anullsrc=r=48000:cl=stereo", "-vf", f"scale={W}:{H},fps=30", *ENC, "-shortest", out], check=True)

def norm(src, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"scale={W}:{H},fps=30", *ENC, out], check=True)

def main():
    spec = json.load(open(os.environ["SPEC_FILE"], encoding="utf-8")); media = os.environ["MEDIA_DIR"]
    tmp = tempfile.mkdtemp(); parts = []
    card(f"{tmp}/intro.png", spec.get("kicker", "WEEKLY RECAP"), spec["title"], spec.get("sub", ""))
    still(f"{tmp}/intro.png", 3, f"{tmp}/p00.mp4"); parts.append(f"{tmp}/p00.mp4")
    for n, ls in enumerate(spec["lessons"], 1):
        src = os.path.join(media, ls["ep"], f"{ls['ep']}.mp4")
        if not os.path.exists(src):
            raise SystemExit(f"recap_render: missing {src}")
        card(f"{tmp}/c{n}.png", f"LESSON {n}", ls["title"]); still(f"{tmp}/c{n}.png", 2, f"{tmp}/c{n:02d}.mp4")
        norm(src, f"{tmp}/r{n:02d}.mp4"); parts += [f"{tmp}/c{n:02d}.mp4", f"{tmp}/r{n:02d}.mp4"]
    card(f"{tmp}/outro.png", "SUBSCRIBE", spec.get("outro", "Har hafte naye sabak. Subscribe karo!"), "Yeh sirf education hai, trading advice nahi.")
    still(f"{tmp}/outro.png", 4, f"{tmp}/p99.mp4"); parts.append(f"{tmp}/p99.mp4")
    lst = f"{tmp}/list.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    out = os.path.join(os.environ.get("OUT", "."), os.environ.get("OUTNAME", "recap.mp4"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, *ENC, "-movflags", "+faststart", out], check=True)
    print("recap_render:", out)

if __name__ == "__main__":
    main()
