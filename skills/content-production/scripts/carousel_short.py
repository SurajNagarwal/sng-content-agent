#!/usr/bin/env python3
"""Carousel -> YouTube Short (1080x1920, 30 fps). Turns a rendered carousel
(slide_NN.png, 1080x1350) into a voiced slideshow Short: one slide per scene,
karaoke captions at the top, brand mark, disclaimer, music bed and a whoosh
on every slide change. Brand look unchanged (white + faint sky grid, Navy/Sky,
Plus Jakarta Sans).

Env: SLIDES_DIR (slide_*.png), SCENES_FILE ({"scenes": [{"slide": n, "vo", "speak"}]}),
     WORDS_FILE (words.json from tools/tts.py), VOICE (mp3), FONT_DIR, OUT, OUTNAME.
Scenes are matched to word timings by position (vo word counts); if the counts
differ a little, boundaries are scaled proportionally so nothing drifts badly.
"""
import glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
WHITE = (255, 255, 255); SKY = (14, 165, 233); NAVY = (11, 31, 58)
MUTED = (100, 116, 139); GRID = (236, 244, 252); DIM = (176, 190, 207)
FD = os.environ.get("FONT_DIR", "")
FB = os.path.join(FD, "PlusJakartaSans-ExtraBold.ttf"); FR = os.path.join(FD, "PlusJakartaSans-Medium.ttf")
for p in (FB, FR):
    if not os.path.exists(p):
        raise SystemExit(f"carousel_short: brand font missing: {p}")
def font(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)

spec = json.load(open(os.environ["SCENES_FILE"], encoding="utf-8"))
scenes = spec["scenes"]
slides = sorted(glob.glob(os.path.join(os.environ["SLIDES_DIR"], "slide_*.png")))
if not slides:
    raise SystemExit("carousel_short: no slide_*.png in SLIDES_DIR")
voice = os.environ["VOICE"]
wj = json.load(open(os.environ["WORDS_FILE"], encoding="utf-8"))
words = [w for w in (wj["words"] if isinstance(wj, dict) else wj) if w.get("type", "word") == "word"]
dur_a = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", voice],
                             capture_output=True, text=True).stdout.strip())
TAIL = float(spec.get("tail", 0.8)); DUR = dur_a + TAIL

def toks(s): return [t for t in re.sub(r"[.,?!:;।]", " ", s).split() if t.strip("*")]
vo_words = [toks(sc["vo"]) for sc in scenes]
n_vo = sum(len(v) for v in vo_words); n_w = len(words)
# scene start times + a time for every vo word (karaoke)
starts, wtimes, k = [], [], 0
for i, v in enumerate(vo_words):
    idx = min(n_w - 1, round(k * n_w / n_vo)) if n_w else 0
    starts.append(0.0 if i == 0 else float(words[idx]["start"]) - 0.15)
    for j in range(len(v)):
        wi = min(n_w - 1, round((k + j) * n_w / n_vo)) if n_w else 0
        wtimes.append((float(words[wi]["start"]), float(words[wi]["end"])) if n_w else (0, 0))
    k += len(v)
ends = starts[1:] + [DUR]

# ---------- static layers ----------
def base():
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    for x in range(0, W, 54): d.line([x, 0, x, H], fill=GRID, width=1)
    for y in range(0, H, 54): d.line([0, y, W, y], fill=GRID, width=1)
    d.rectangle([0, 0, W, 330], fill=WHITE)                   # caption area stays clean
    d.ellipse([W - 300, 52, W - 286, 66], fill=SKY)
    d.text((W - 278, 46), "SNG Chart Labs", font=font(22, False), fill=MUTED)
    d.text((60, 46), spec.get("episode", "") + " · " + spec.get("series", "Learning Journal"), font=font(22, False), fill=MUTED)
    d.text((60, H - 300), spec.get("disclaimer", "Educational only. Not investment advice."), font=font(24, False), fill=MUTED)
    d.rectangle([0, H - 14, W, H], fill=SKY)
    return im
BASE = base()
SW, SH = 960, 1200; SX, SY = 60, 360
cards = []
for sc in scenes:
    n = int(sc.get("slide", len(cards) + 1)); im = Image.open(slides[min(n, len(slides)) - 1]).convert("RGB").resize((SW, SH))
    cards.append(im)
shadow = Image.new("L", (SW + 80, SH + 80), 0); ImageDraw.Draw(shadow).rounded_rectangle([40, 52, SW + 40, SH + 52], 28, fill=70)
shadow = shadow.filter(ImageFilter.GaussianBlur(18))
mask = Image.new("L", (SW, SH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, SW, SH], 28, fill=255)

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def caption(d, i, t):
    v = vo_words[i]; off = sum(len(x) for x in vo_words[:i]); f = font(50)
    lines, cur, cw = [], [], 0
    for j, w in enumerate(v):
        ww = d.textlength(w.strip("*") + " ", font=f)
        if cur and cw + ww > W - 140: lines.append(cur); cur, cw = [], 0
        cur.append(j); cw += ww
    if cur: lines.append(cur)
    # show the 2-line window that holds the current word
    cur_j = max([j for j in range(len(v)) if wtimes[off + j][0] <= t] or [0])
    li = next((n for n, L in enumerate(lines) if cur_j in L), 0); li -= li % 2
    y = 120
    for L in lines[li:li + 2]:
        tw = sum(d.textlength(v[j].strip("*") + " ", font=f) + (24 if v[j].startswith("*") else 0) for j in L); x = (W - tw) / 2
        for j in L:
            w = v[j].strip("*"); a, b = wtimes[off + j]; on = t >= a; now = a <= t < b + 0.12
            col = SKY if now else (NAVY if on else DIM)
            pill = v[j].startswith("*")
            if pill: x += 12
            if pill and on:
                bw = d.textlength(w, font=f); d.rounded_rectangle([x - 12, y - 4, x + bw + 12, y + 64], 16, fill=SKY); col = WHITE
            d.text((x, y), w, font=f, fill=col); x += d.textlength(w + " ", font=f) + (12 if pill else 0)
        y += 78

def frame(t):
    i = max(j for j in range(len(scenes)) if starts[j] <= t or j == 0)
    im = BASE.copy(); p = ease((t - starts[i]) / 0.35)
    y = SY + int((1 - p) * 60)
    im.paste(Image.new("RGB", shadow.size, (214, 228, 242)), (SX - 40, y - 40), shadow)
    card = cards[i] if p >= 1 or i == 0 else Image.blend(cards[i - 1], cards[i], p)
    im.paste(card, (SX, y), mask)
    d = ImageDraw.Draw(im); caption(d, i, t)
    prog = min(1.0, t / DUR); d.rectangle([60, 86, 60 + int((W - 120) * prog), 90], fill=SKY)
    return im

def main():
    out = os.path.join(os.environ.get("OUT", "."), os.environ.get("OUTNAME", "short.mp4"))
    tmp = os.environ.get("TMP", "/tmp"); silent = os.path.join(tmp, "cshort_silent.mp4"); mixed = os.path.join(tmp, "cshort_mix.wav")
    snaps = [float(s) for s in os.environ.get("SNAPS", "").split(",") if s]
    for n_, s in enumerate(snaps): frame(s).save(os.path.join(os.environ.get("SNAPDIR", "."), f"snap_{n_:02d}.png"))
    if os.environ.get("SNAPS_ONLY"): return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
                          "-maxrate", "12M", "-bufsize", "24M", "-crf", "20", silent], stdin=subprocess.PIPE)
    for f in range(int(DUR * FPS)): p.stdin.write(frame(f / FPS).tobytes())
    p.stdin.close(); p.wait()
    import sfx_mix
    cues = [("boom", 0.0)] + [("whoosh", s) for s in starts[1:]]
    sfx_mix.build(voice, cues, DUR, mixed, music=spec.get("music", True))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", mixed, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", out], check=True)
    print("carousel_short:", out, f"{DUR:.1f}s")

if __name__ == "__main__":
    main()
