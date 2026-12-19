#!/usr/bin/env python3
"""SNG Chart Labs "viral" Reel renderer (v1, Dec 2026). Brand look is unchanged
(white + faint sky grid, Navy/Sky, Plus Jakarta Sans); the structure follows
skills/content-production/references/viral-format.md:

  * the first frame is the payoff (giant word), no intro
  * one continuous canvas: no wipes, beats slide/scale in and drift out
  * karaoke captions at the TOP: the whole line sits dim, each word lights up
    as it is spoken, *key* words get a Sky pill
  * numbered beats (1 2 3), a moving mock-up every 1-2 s, a twist stamp,
    a comment-question CTA at the end

Same inputs as reel_render.py: VOICE, SCENES_FILE, WORDS_FILE, OUT, OUTNAME, FONT_DIR.
Scene types: big, road, promise, meter, spread, spike, stamp, checklist, comment.
"""
import json, math, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
OUTDIR = os.environ.get("OUT", ".")
WHITE = (255, 255, 255); SKY = (14, 165, 233); SKY_D = (3, 105, 161); SKY_L = (186, 230, 253)
NAVY = (11, 31, 58); SUN = (255, 196, 0); UP = (16, 185, 129); DOWN = (239, 68, 68)
MUTED = (100, 116, 139); GRID = (236, 244, 252); SHADOW = (222, 234, 246); RULE = (203, 213, 225); DIM = (196, 207, 221)

# ---------- fonts (stop if the brand font is missing: never render in a fallback) ----------
FD = os.environ.get("FONT_DIR", "")
FB = os.path.join(FD, "PlusJakartaSans-ExtraBold.ttf"); FR = os.path.join(FD, "PlusJakartaSans-Medium.ttf")
FI = os.path.join(FD, "PlusJakartaSans-ExtraBoldItalic.ttf")
for p in (FB, FR, FI):
    if not os.path.exists(p):
        raise SystemExit(f"reel_viral: brand font missing: {p}")
_fc = {}
def font(sz, bold=True, italic=False):
    k = (max(1, int(sz)), bold, italic)
    if k not in _fc: _fc[k] = ImageFont.truetype(FI if italic else (FB if bold else FR), k[0])
    return _fc[k]

def clamp(t): return max(0.0, min(1.0, t))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def ease_back(t):
    if t <= 0: return 0.0
    t = min(1.0, t); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def mix(a, b, t): t = clamp(t); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

ALPHA = [1.0]          # global fade used while a beat enters/leaves
def c(col): return mix(WHITE, col, ALPHA[0])

def read(env, envfile):
    p = os.environ.get(envfile)
    if p and os.path.exists(p): return open(p, encoding="utf-8").read()
    return os.environ.get(env, "")

spec = json.loads(read("SCENES", "SCENES_FILE")); scenes = spec["scenes"]
voice = os.environ.get("VOICE", "")
def audio_duration(p):
    if not p or not os.path.exists(p): return float(spec.get("duration", 38))
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())
TAIL = float(spec.get("tail", 0.8)); DUR = audio_duration(voice) + TAIL

# ---------- word timings (same mapping as reel_render.py) ----------
def parse_words(raw):
    out = []
    try: data = json.loads(raw) if raw.strip() else None
    except Exception: data = None
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("words"), list):
                for w in o["words"]:
                    if not isinstance(w, dict): continue
                    txt = (w.get("text") or w.get("word") or "").strip()
                    st = w.get("start", w.get("start_time")); en = w.get("end", w.get("end_time"))
                    if w.get("type", "word") != "word" or st is None or not re.sub(r"\W", "", txt): continue
                    out.append((txt, float(st), float(en if en is not None else st)))
                return
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    if data is not None: walk(data)
    if out and out[-1][2] > 1000: out = [(t, a / 1000, b / 1000) for t, a, b in out]
    return out

TTS = parse_words(read("WORDS", "WORDS_FILE"))
ROMAN = []   # (display word, scene index, is_key)
for k, sc in enumerate(scenes):
    for tok in sc["vo"].split():
        ROMAN.append((tok.replace("*", ""), k, tok.startswith("*") or tok.rstrip(",.?!").endswith("*")))
n = len(ROMAN); WORDS = []
if TTS:
    m = len(TTS)
    for i, (w, k, key) in enumerate(ROMAN):
        j0 = min(m - 1, round(i * m / n)); j1 = min(m - 1, max(j0, round((i + 1) * m / n) - 1))
        WORDS.append([w, TTS[j0][1], TTS[j1][2], k, key])
else:   # preview without a voice: spread words by length
    span = DUR - TAIL - 0.2; lens = [len(w) + 2 for w, _, _ in ROMAN]; acc = 0.1
    for (w, k, key), L in zip(ROMAN, lens):
        d0 = span * L / sum(lens); WORDS.append([w, acc, acc + d0 * 0.9, k, key]); acc += d0
first = {}
for w in WORDS: first.setdefault(w[3], w[1])
for k, sc in enumerate(scenes):
    sc["_t0"] = 0.0 if k == 0 else max(0.0, first.get(k, scenes[k - 1]["_t0"] + 2) - 0.15)
for k, sc in enumerate(scenes):
    sc["_t1"] = scenes[k + 1]["_t0"] if k + 1 < len(scenes) else DUR
def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())
for k, sc in enumerate(scenes):
    sc["_w"] = [(norm(w[0]), w[1] - sc["_t0"], w[2] - sc["_t0"]) for w in WORDS if w[3] == k]
CUR = {"sc": None, "t": 0.0}
CUES = {}   # key -> (sfx name, absolute time), read by sfx_mix.py
def cue(key, name, started):
    """Register a sound effect the first time an element starts."""
    if started and ALPHA[0] >= 0.99 and key not in CUES: CUES[key] = (name, round(CUR["t"], 3))
def when(word, default):
    """Local time when `word` is first spoken in the current scene."""
    sc = CUR["sc"]; key = norm(word or "")
    if not sc or not key: return default
    for nw, a, b in sc["_w"]:
        if nw == key or (len(key) >= 4 and nw.startswith(key[:5])): return max(0.0, a - 0.08)
    return default

# karaoke pages: per scene, lines of <= 20 chars, 2 lines per page
PAGES = []
for k in range(len(scenes)):
    ws = [w for w in WORDS if w[3] == k]; lines, cur = [], []
    for w in ws:
        if cur and len(" ".join(x[0] for x in cur + [w])) > 20: lines.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!]$", w[0]): lines.append(cur); cur = []
    if cur: lines.append(cur)
    for i in range(0, len(lines), 2): PAGES.append(lines[i:i + 2])

# ---------- drawing helpers ----------
def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=int(width))
def card(d, box, r=36, fill=WHITE, outline=SKY_L, width=4):
    rrect(d, [box[0] + 2, box[1] + 14, box[2] - 2, box[3] + 14], r, fill=c(SHADOW))
    rrect(d, box, r, fill=c(fill), outline=c(outline) if outline else None, width=width)
def text_c(d, y, s, f, col, cx=W / 2):
    d.text((cx - d.textlength(s, font=f) / 2, y), s, font=f, fill=c(col))
def chip(d, cx, y, s, col, size=32, txt=None):
    f = font(size); w = d.textlength(s, font=f) + 48
    rrect(d, [cx - w / 2, y, cx + w / 2, y + size * 1.9], size, fill=c(col))
    d.text((cx - w / 2 + 24, y + size * 0.36), s, font=f, fill=c(txt or (NAVY if col == SUN else WHITE)))
def fit(d, s, size, maxw, italic=False):
    while size > 30 and d.textlength(s, font=font(size, italic=italic)) > maxw: size -= 4
    return size
def badge(d, sc, lt, y=470):
    """Numbered beat label: (1) TITLE."""
    if not sc.get("num"): return y
    a = ease_back(lt / 0.4); r = 46 * max(0.01, a)
    lab = sc.get("label", ""); f = font(40); w = d.textlength(lab, font=f)
    x0 = W / 2 - (92 + 24 + w) / 2 + 46
    d.ellipse([x0 - r, y + 46 - r, x0 + r, y + 46 + r], fill=c(SKY))
    if a > 0.5: text_c(d, y + 20, str(sc["num"]), font(48), WHITE, x0)
    d.text((x0 + 70, y + 22), lab, font=f, fill=c(mix(WHITE, SKY_D, ease(lt / 0.4))))
    return y + 130

def make_bg():
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    for x in range(0, W, 72): d.line([(x, 0), (x, H)], fill=GRID)
    for y in range(0, H, 72): d.line([(0, y), (W, y)], fill=GRID)
    fade = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(fade)
    fd.rectangle([0, 0, W, 440], fill=255); fd.rectangle([0, H - 420, W, H], fill=255)
    fade = fade.filter(ImageFilter.GaussianBlur(50))
    im = Image.composite(Image.new("RGB", (W, H), WHITE), im, fade)
    ImageDraw.Draw(im).rectangle([0, H - 10, W, H], fill=SKY)
    return im
BG = make_bg()

def header(d, t):
    f2 = font(22); bm = "SNG Chart Labs"; bx = W - 64 - d.textlength(bm, font=f2)
    d.ellipse([bx - 22, 84, bx - 10, 96], fill=SKY); d.text((bx, 77), bm, font=f2, fill=MUTED)
    d.text((64, 77), spec.get("episode", "") + " · " + spec.get("series", "Forex Basics"), font=font(22, False), fill=MUTED)
    d.rectangle([64, 124, W - 64, 126], fill=RULE); d.rectangle([64, 123, 64 + (W - 128) * min(1, t / DUR), 127], fill=SKY)

def karaoke(d, t):
    """Top captions: dim line, spoken words go Navy, the current word is Sky, key words get a Sky pill."""
    page = None
    for pg in PAGES:
        if pg[0][0][1] - 0.25 <= t <= pg[-1][-1][2] + 0.3: page = pg
    if not page: return
    a = ease((t - page[0][0][1] + 0.25) / 0.2); f = font(60); y = 190 + (1 - a) * 20
    for line in page:
        total = sum(d.textlength(w[0], font=f) for w in line) + 20 * (len(line) - 1); x = (W - total) / 2
        for w in line:
            ww = d.textlength(w[0], font=f); said = t >= w[1] - 0.04; now = w[1] - 0.04 <= t <= w[2] + 0.06
            if w[4] and said:
                p = ease((t - w[1]) / 0.15)
                rrect(d, [x - 12, y + 4 - 4 * p, x + ww + 12, y + 80 + 2 * p], 18, fill=SKY)
                d.text((x, y - 2 * p), w[0], font=f, fill=WHITE)
            else:
                col = SKY if now else (NAVY if said else DIM)
                d.text((x, y - (6 if now else 0)), w[0], font=f, fill=mix(WHITE, col, a))
            x += ww + 20
        y += 88

# ---------- scene types ----------
STAGE = 470
def sc_big(d, sc, lt):
    y = STAGE + 60
    for i, ln in enumerate(sc["lines"]):
        acc = ln.startswith("~"); s = ln.lstrip("~").replace("*", "")
        t0 = 0.0 if i == 0 else when(sc.get("say", [None] * 9)[i] if sc.get("say") else None, 0.5 * i)
        a = ease_back((lt - t0) / 0.5); cue(("big", id(sc), i), "boom" if i == 0 else "pop", a > 0)
        size = fit(d, s, sc.get("size", 170) if not acc else 74, W - 120, acc) * (0.6 + 0.4 * a if a > 0 else 0)
        if not acc and a >= 1: size *= 1 + 0.06 * min(1.0, lt / 4.0) + 0.012 * math.sin(lt * 6)
        if a > 0:
            f = font(size, italic=acc); col = SKY if (acc or "*" in ln) else NAVY
            text_c(d, y + (1 - a) * 50, s, f, col)
            if "*" in ln and not acc:
                w = d.textlength(s, font=f) * ease((lt - t0 - 0.2) / 0.4)
                d.rectangle([W / 2 - d.textlength(s, font=f) / 2, y + size * 1.12, W / 2 - d.textlength(s, font=f) / 2 + w, y + size * 1.12 + 12], fill=c(SKY))
        y += (sc.get("size", 170) if not acc else 74) * 1.25
    if sc.get("chip"):
        a = ease_back((lt - when(sc.get("chip_say"), 1.0)) / 0.4)
        cue(("bigchip", id(sc)), "pop", a > 0)
        if a > 0: chip(d, W / 2, y + 40 + (1 - a) * 40, sc["chip"], SUN, 34)

def sc_road(d, sc, lt):
    """Analogy: an empty night road; one bike sounds loud."""
    y0 = STAGE + 40; a = ease_back(lt / 0.5); box = [90, y0 + (1 - a) * 80, W - 90, y0 + 640 + (1 - a) * 80]
    card(d, box, 44, fill=NAVY, outline=None)
    chip(d, W / 2, box[1] - 30, sc.get("tag", "Raat 2 baje"), SUN, 32)
    ry = box[1] + 360
    rrect(d, [box[0] + 40, ry - 110, box[2] - 40, ry + 110], 20, fill=c((30, 52, 86)))
    off = (lt * 420) % 140
    for x in range(int(box[0] + 40 - off), int(box[2] - 40), 140):
        if x > box[0] + 40: d.rectangle([x, ry - 6, min(x + 70, box[2] - 40), ry + 6], fill=c((120, 140, 170)))
    tb = when(sc.get("say", "bike"), 1.0); p = clamp((lt - tb) / 2.2); cue(("bike", id(sc)), "vroom", lt > tb)
    if lt > tb:
        bx = box[0] + 120 + (box[2] - box[0] - 300) * ease(p); by = ry + 50
        rrect(d, [bx - 70, by - 34, bx + 70, by + 34], 30, fill=SKY)
        d.text((bx - d.textlength("1 BIKE", font=font(30)) / 2, by - 18), "1 BIKE", font=font(30), fill=WHITE)
        for k in range(3):     # sound waves
            r = 60 + k * 38 + (lt * 90) % 38
            d.arc([bx - r - 70, by - r, bx + r - 70, by + r], 140, 220, fill=c(SUN), width=6)
        if p > 0.15:
            text_c(d, box[1] + 90, sc.get("big", "ZOR SE!"), font(96), SUN)
    else:
        text_c(d, box[1] + 110, "khaali...", font(70, italic=True), (150, 170, 200))

def sc_promise(d, sc, lt):
    y = STAGE + 30
    if sc.get("title"):
        a = ease(lt / 0.35); f = font(fit(d, sc["title"], 72, W - 120)); text_c(d, y + (1 - a) * 30, sc["title"], f, NAVY); y += 150
    items = sc["items"]; cw = 300; gap = 30; x0 = (W - (cw * 3 + gap * 2)) / 2
    for i, it in enumerate(items[:3]):
        a = ease_back((lt - 0.35 - i * 0.28) / 0.45); cue(("prom", id(sc), i), "pop", a > 0)
        if a <= 0: continue
        x = x0 + i * (cw + gap); yy = y + (1 - a) * 120
        card(d, [x, yy, x + cw, yy + 380], 36, fill=SKY if i == 0 else WHITE)
        cx = x + cw / 2; d.ellipse([cx - 50, yy + 50, cx + 50, yy + 150], fill=c(SUN if i == 0 else SKY_L))
        text_c(d, yy + 64, str(i + 1), font(60), NAVY, cx)
        f = font(fit(d, it, 44, cw - 30)); text_c(d, yy + 210, it, f, WHITE if i == 0 else NAVY, cx)
    if sc.get("note"): text_c(d, y + 460, sc["note"], font(34, False), MUTED)

def people(d, cx, cy, col, s=1.0):
    d.ellipse([cx - 18 * s, cy - 58 * s, cx + 18 * s, cy - 22 * s], fill=col)
    rrect(d, [cx - 30 * s, cy - 16 * s, cx + 30 * s, cy + 40 * s], 26 * s, fill=col)
def sc_meter(d, sc, lt):
    y = badge(d, sc, lt); a = ease_back((lt - 0.15) / 0.5); cue(("badge", id(sc)), "pop", a > 0)
    box = [90, y + (1 - a) * 80, W - 90, y + 640 + (1 - a) * 80]; card(d, box)
    gone = clamp((lt - when(sc.get("say", "chhutti"), 1.0)) / 1.4); keep = sc.get("keep", 4); tot = 12
    for i in range(tot):
        r, col_ = divmod(i, 6); cx = box[0] + 115 + col_ * 128; cy = box[1] + 140 + r * 150
        fade = clamp(gone * tot - (tot - 1 - i)) if i >= keep else 0
        people(d, cx, cy, c(mix(SKY, GRID, fade)))
    by = box[1] + 400; d.text((box[0] + 50, by), sc.get("bar_label", "Orders"), font=font(40), fill=c(NAVY))
    lvl = 1 - (1 - sc.get("bar_to", 0.3)) * ease((lt - when(sc.get("bar_say", "kam"), 1.6)) / 0.9)
    rrect(d, [box[0] + 50, by + 70, box[2] - 50, by + 130], 30, fill=c(GRID))
    rrect(d, [box[0] + 50, by + 70, box[0] + 50 + (box[2] - box[0] - 100) * lvl, by + 130], 30, fill=c(SKY if lvl > 0.6 else DOWN))
    text_c(d, box[3] + 40, "Hypothetical", font(28, False), MUTED)

def sc_spread(d, sc, lt):
    y = badge(d, sc, lt); a = ease_back((lt - 0.15) / 0.5); cue(("badge", id(sc)), "pop", a > 0)
    box = [90, y + (1 - a) * 80, W - 90, y + 600 + (1 - a) * 80]; card(d, box)
    g = ease((lt - when(sc.get("say", "chauda"), 1.2)) / 0.8); gap = 70 + 420 * g; cy = box[1] + 230; cx = W / 2
    for side, lab, col in ((-1, "BID", UP), (1, "ASK", DOWN)):
        x = cx + side * gap / 2; bw = 220; xs = x - bw if side < 0 else x
        rrect(d, [xs, cy - 70, xs + bw, cy + 70], 34, fill=c(col))
        text_c(d, cy - 26, lab, font(50), WHITE, xs + bw / 2)
    by = cy + 150; x1, x2 = cx - gap / 2, cx + gap / 2
    d.line([x1, by, x2, by], fill=c(SKY_D), width=8); d.line([x1, by - 24, x1, by + 24], fill=c(SKY_D), width=8); d.line([x2, by - 24, x2, by + 24], fill=c(SKY_D), width=8)
    chip(d, cx, by + 40, "SPREAD", SKY if g < 0.9 else DOWN, 34)
    text_c(d, box[3] + 40, "Hypothetical", font(28, False), MUTED)

def sc_spike(d, sc, lt):
    y = badge(d, sc, lt); a = ease_back((lt - 0.15) / 0.5); cue(("badge", id(sc)), "pop", a > 0)
    box = [90, y + (1 - a) * 80, W - 90, y + 680 + (1 - a) * 80]; card(d, box)
    base = box[1] + 380; cw = 62; n_ = 11; x0 = box[0] + 60
    calm = [(0, 30, -30, 14), (14, 40, -10, -6), (-6, 20, -36, 10), (10, 34, -12, 4), (4, 26, -20, 16), (16, 40, -4, 8), (8, 24, -26, -10)]
    tsp = when(sc.get("say", "jhatke"), 1.4); shown = clamp(lt / 1.2) * len(calm)
    for i, (o, h, l, cl) in enumerate(calm):
        if i >= shown: break
        x = x0 + i * (cw + 14); col = UP if cl >= o else DOWN
        d.line([x + cw / 2, base - h * 2, x + cw / 2, base - l * 2], fill=c(col), width=5)
        t1, b1 = sorted([base - o * 2, base - cl * 2]); rrect(d, [x, t1, x + cw, max(b1, t1 + 6)], 6, fill=c(col))
    p = ease((lt - tsp) / 0.35)
    if p > 0:
        x = x0 + len(calm) * (cw + 14); top = base - 260 * p; bot = base + 40
        d.line([x + cw / 2, top - 40 * p, x + cw / 2, bot + 10], fill=c(DOWN), width=6)
        rrect(d, [x, top, x + cw, bot], 6, fill=c(DOWN))
        x2 = x + cw + 14; d.line([x2 + cw / 2, base - 60, x2 + cw / 2, base + 220 * p], fill=c(UP), width=6)
        rrect(d, [x2, base - 20, x2 + cw, base + 180 * p], 6, fill=c(UP))
        cue(("spike", id(sc)), "hit", True)
        chip(d, (box[0] + box[2]) / 2, box[1] + 40, sc.get("chip", "JHATKA!"), SUN, 36)
    text_c(d, box[3] + 40, "Hypothetical chart", font(28, False), MUTED)

def sc_stamp(d, sc, lt):
    y = STAGE + 60
    for ln in sc["lines"]:
        a = ease(lt / 0.35); f = font(fit(d, ln, 76, W - 120)); text_c(d, y + (1 - a) * 30, ln, f, NAVY); y += 104
    ts = when(sc.get("say", sc["stamp"]), 1.2); p = ease_back((lt - ts) / 0.35); cue(("stamp", id(sc)), "stamp", p > 0)
    if p > 0:
        s = sc["stamp"]; f = font(150); w = int(d.textlength(s, font=f)) + 100; h = 230
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
        dd.rounded_rectangle([6, 6, w - 6, h - 6], 30, outline=DOWN + (255,), width=12)
        dd.text((50, 18), s, font=f, fill=DOWN + (255,))
        sc_ = 2.2 - 1.2 * clamp(p); im = im.resize((max(1, int(w * sc_)), max(1, int(h * sc_)))).rotate(-10, expand=True, resample=Image.BICUBIC)
        d._image.paste(im, (int(W / 2 - im.width / 2), int(y + 200 - im.height / 2)), im)
    if sc.get("sub") and lt > ts + 0.6:
        text_c(d, y + 400, sc["sub"], font(46, italic=True), SKY)

def sc_checklist(d, sc, lt):
    y = STAGE + 20
    if sc.get("title"):
        a = ease(lt / 0.35); text_c(d, y + (1 - a) * 30, sc["title"], font(fit(d, sc["title"], 70, W - 120)), NAVY); y += 140
    for i, it in enumerate(sc["items"]):
        t0 = when(it.get("say", it["head"].split()[0]), 0.4 + i * 1.0); a = ease_back((lt - t0) / 0.4)
        if a <= 0: continue
        box = [90 + (1 - a) * 80, y, W - 90, y + 170]; on = lt > t0 + 0.35; cue(("chk", id(sc), i), "tick", on)
        card(d, box, 32, fill=SKY if on else WHITE)
        bx = box[0] + 40; d.rounded_rectangle([bx, y + 45, bx + 80, y + 125], 18, fill=c(WHITE), outline=c(SKY_L), width=5)
        if on:
            k = ease((lt - t0 - 0.35) / 0.25)
            d.line([bx + 16, y + 86, bx + 34, y + 104], fill=c(UP), width=12)
            d.line([bx + 34, y + 104, bx + 34 + 34 * k, y + 104 - 44 * k], fill=c(UP), width=12)
        d.text((bx + 120, y + 46), it["head"], font=font(52), fill=c(WHITE if on else NAVY))
        y += 205

def sc_comment(d, sc, lt):
    y = STAGE + 20; a = ease_back(lt / 0.5)
    box = [90, y + (1 - a) * 80, W - 90, y + 470 + (1 - a) * 80]; card(d, box, 40)
    text_c(d, box[1] + 34, "Comments", font(40), NAVY)
    d.line([box[0] + 40, box[1] + 110, box[2] - 40, box[1] + 110], fill=c(GRID), width=3)
    tq = when(sc.get("say", "comment"), 1.0); word = sc.get("type_text", "OBSERVE")
    k = int(clamp((lt - tq) / 0.9) * len(word)); shown = word[:k]
    for j in range(k): cue(("type", id(sc), j), "key", True)
    iy = box[1] + 300; rrect(d, [box[0] + 40, iy, box[2] - 40, iy + 110], 55, fill=c(GRID))
    d.ellipse([box[0] + 60, iy + 20, box[0] + 130, iy + 90], fill=c(SKY_L))
    posted = k >= len(word) and lt > tq + 1.1
    if posted: shown = ""
    txt = shown if shown else "Add a comment..."
    d.text((box[0] + 160, iy + 28), txt + ("|" if shown and int(lt * 3) % 2 == 0 and k < len(word) else ""), font=font(46 if shown else 36, bold=bool(shown)), fill=c(NAVY if shown else MUTED))
    d.ellipse([box[2] - 140, iy + 15, box[2] - 60, iy + 95], fill=c(SKY))
    d.polygon([(box[2] - 118, iy + 35), (box[2] - 78, iy + 55), (box[2] - 118, iy + 75)], fill=c(WHITE))
    if posted:
        p = ease_back((lt - tq - 1.1) / 0.4); cue(("posted", id(sc)), "ding", True)
        rrect(d, [box[0] + 40, box[1] + 140 + (1 - p) * 30, box[2] - 40, box[1] + 260 + (1 - p) * 30], 30, fill=c(WHITE), outline=c(SKY_L), width=3)
        d.ellipse([box[0] + 60, box[1] + 165, box[0] + 130, box[1] + 235], fill=c(SKY))
        d.text((box[0] + 160, box[1] + 158), "you", font=font(26, False), fill=c(MUTED))
        d.text((box[0] + 160, box[1] + 190), word, font=font(40), fill=c(NAVY))
        hx, hy = box[2] - 100, box[1] + 200; r = 16 * p
        d.ellipse([hx - 2 * r, hy - r, hx, hy + r * 0.2], fill=c(DOWN)); d.ellipse([hx, hy - r, hx + 2 * r, hy + r * 0.2], fill=c(DOWN))
        d.polygon([(hx - 2 * r, hy - r * 0.1), (hx + 2 * r, hy - r * 0.1), (hx, hy + 2 * r)], fill=c(DOWN))
    ts = when(sc.get("save_say", "follow"), 99)
    if lt > ts:
        p = ease_back((lt - ts) / 0.4); yy = box[3] + 60 + (1 - p) * 40; cue(("save", id(sc)), "pop", True)
        chip(d, W / 2 - 170, yy, "SAVE", SUN, 40); chip(d, W / 2 + 140, yy, "FOLLOW", SKY, 40)
    text_c(d, box[3] + 220, "Yeh sirf education hai, trading advice nahi.", font(32, False), MUTED)

COLS = {"sky": SKY, "red": DOWN, "green": UP, "navy": NAVY, "deep": SKY_D}
def sc_candles(d, sc, lt):
    """Hypothetical candle chart: `bars` [[o,h,l,c],...] draw in on `say`; optional `level`
    {y, label, say, col} (dashed horizontal line), `line` {pts: [[i,v],[j,v]], say, col},
    `marks` [{i, text, say, pos: up|down, col}] (ring + chip), `chip` / `chip_say`."""
    y = badge(d, sc, lt); a = ease_back((lt - 0.15) / 0.5); cue(("badge", id(sc)), "pop", a > 0)
    box = [90, y + (1 - a) * 80, W - 90, y + 700 + (1 - a) * 80]; card(d, box)
    bars = sc["bars"]; n_ = len(bars)
    lo = min(b[2] for b in bars); hi = max(b[1] for b in bars)
    if sc.get("level"): lo = min(lo, sc["level"]["y"]); hi = max(hi, sc["level"]["y"])
    pad = (hi - lo) * 0.12 or 1; lo -= pad; hi += pad
    top, bot = box[1] + 110, box[3] - 90; left, right = box[0] + 50, box[2] - 50
    slot = (right - left) / n_; cw = max(10, slot * 0.62)
    def Y(v): return bot - (v - lo) / (hi - lo) * (bot - top)
    def X(i): return left + slot * i + slot / 2
    t0 = when(sc.get("say"), 0.4); dt = float(sc.get("draw_time", 1.6))
    shown = clamp((lt - t0) / dt) * n_
    for i, (o, h, l, cl) in enumerate(bars):
        if i >= shown: break
        g = ease_back(clamp(shown - i)); col = UP if cl >= o else DOWN; x = X(i)
        mid = (o + cl) / 2
        def S(v): return Y(mid + (v - mid) * g)
        d.line([x, S(h), x, S(l)], fill=c(col), width=5)
        t1, b1 = sorted([S(o), S(cl)]); rrect(d, [x - cw / 2, t1, x + cw / 2, max(b1, t1 + 6)], 5, fill=c(col))
        if i % 3 == 0: cue(("cdl", id(sc), i), "tick", True)
    lv = sc.get("level")
    if lv:
        p = ease((lt - when(lv.get("say"), 0.6)) / 0.5); cue(("lvl", id(sc)), "pop", p > 0)
        if p > 0:
            yy = Y(lv["y"]); col = COLS.get(lv.get("col", "deep"), SKY_D); xe = left + (right - left) * p
            for xs in range(int(left), int(xe), 34): d.line([xs, yy, min(xs + 20, xe), yy], fill=c(col), width=6)
            if lv.get("label") and p > 0.6:
                f = font(30); w = d.textlength(lv["label"], font=f) + 30
                rrect(d, [right - w, yy - 50, right, yy - 8], 14, fill=c(col)); d.text((right - w + 15, yy - 46), lv["label"], font=f, fill=c(WHITE))
    ln = sc.get("line")
    if ln:
        p = ease((lt - when(ln.get("say"), 1.0)) / 0.6); cue(("tl", id(sc)), "pop", p > 0)
        if p > 0:
            (i1, v1), (i2, v2) = ln["pts"]; x1, y1, x2, y2 = X(i1), Y(v1), X(i2), Y(v2)
            d.line([x1, y1, x1 + (x2 - x1) * p, y1 + (y2 - y1) * p], fill=c(COLS.get(ln.get("col", "sky"), SKY)), width=8)
    for k, m in enumerate(sc.get("marks", [])):
        p = ease_back((lt - when(m.get("say"), 1.0 + 0.5 * k)) / 0.35); cue(("mk", id(sc), k), "pop", p > 0)
        if p <= 0: continue
        o, h, l, cl = bars[m["i"]]; x = X(m["i"]); up = m.get("pos", "up") == "up"
        vy = Y(h) if up else Y(l); col = COLS.get(m.get("col", "sky"), SKY); r = 34 * p
        d.ellipse([x - r, vy - r, x + r, vy + r], outline=c(col), width=6)
        f = font(32); s = m["text"]; w = d.textlength(s, font=f) + 28; cy = vy - 90 if up else vy + 46
        cx = min(max(x, left + w / 2), right - w / 2)
        rrect(d, [cx - w / 2, cy, cx + w / 2, cy + 46], 16, fill=c(col)); d.text((cx - w / 2 + 14, cy + 4), s, font=f, fill=c(WHITE))
    if sc.get("chip"):
        p = ease_back((lt - when(sc.get("chip_say"), 2.0)) / 0.4); cue(("cchip", id(sc)), "pop", p > 0)
        if p > 0: chip(d, (box[0] + box[2]) / 2, box[1] + 26 + (1 - p) * 20, sc["chip"], SUN, 34)
    text_c(d, box[3] + 40, sc.get("foot", "Hypothetical chart"), font(28, False), MUTED)

R = {"big": sc_big, "road": sc_road, "promise": sc_promise, "meter": sc_meter, "spread": sc_spread,
     "spike": sc_spike, "stamp": sc_stamp, "checklist": sc_checklist, "comment": sc_comment, "candles": sc_candles}

def frame(t):
    im = BG.copy(); d = ImageDraw.Draw(im); header(d, t); CUR["t"] = t
    for k, sc in enumerate(scenes):
        if sc["_t0"] <= t < sc["_t1"] or (k == len(scenes) - 1 and t >= sc["_t0"]):
            lt = t - sc["_t0"]
            if k and lt < 0.22:            # previous beat drifts out (one continuous canvas)
                pv = scenes[k - 1]; CUR["sc"] = pv; ALPHA[0] = 1 - ease(lt / 0.22)
                R[pv["type"]](d, pv, t - pv["_t0"])
            CUR["sc"] = sc; ALPHA[0] = 1.0 if k == 0 else ease(lt / 0.22)
            if k: ALPHA[0], _a = 1.0, ALPHA[0]; cue(("scene", k), "whoosh", True); ALPHA[0] = _a
            R[sc["type"]](d, sc, lt); ALPHA[0] = 1.0
            break
    karaoke(d, t)
    d.text((64, H - 470), spec.get("disclaimer", "Educational only. Not investment advice."), font=font(24, False), fill=MUTED)
    return im

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    out = os.path.join(OUTDIR, os.environ.get("OUTNAME", "reel.mp4")); tmpv = os.path.join(os.environ.get("TMP", "/tmp"), "viral_silent.mp4")
    snaps = [float(s) for s in os.environ.get("SNAPS", "").split(",") if s]
    if snaps and os.environ.get("SNAPS_ONLY"):
        for k, s in enumerate(snaps): frame(s).save(os.path.join(os.environ.get("SNAPDIR", OUTDIR), f"snap_{k:02d}.png"))
        return
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-profile:v", "high", "-level", "4.1",
           "-maxrate", "12M", "-bufsize", "24M", "-g", str(FPS * 2), "-pix_fmt", "yuv420p", tmpv]
    pr = subprocess.Popen(enc, stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): pr.stdin.write(frame(i / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    if voice and os.path.exists(voice):
        mixed = voice
        if spec.get("sound", True):
            import sfx_mix
            mixed = os.path.join(os.environ.get("TMP", "/tmp"), "viral_mix.wav")
            sfx_mix.build(voice, sorted(CUES.values(), key=lambda x: x[1]), DUR, mixed, music=spec.get("music", True))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-i", mixed, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", "-ac", "2", "-af", "apad", "-shortest", "-movflags", "+faststart", out], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-c:v", "copy",
                        "-c:a", "aac", "-shortest", "-movflags", "+faststart", out], check=True)
    for k, s in enumerate(snaps): frame(s).save(os.path.join(os.environ.get("SNAPDIR", OUTDIR), f"snap_{k:02d}.png"))

if __name__ == "__main__":
    main()
