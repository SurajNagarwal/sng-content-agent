#!/usr/bin/env python3
"""SNG Chart Labs motion-design Reel renderer (brand: white + sky blue).

Runs in the ElevenLabs sandbox (or locally). Inputs as env vars:
  VOICE        voiceover audio file (Neeraj, Hinglish)
  SCENES_FILE  scene spec JSON (or SCENES = JSON text)
  WORDS_FILE   word timings JSON {"words":[{"text","start","end"}]} from the TTS result
  OUT          output folder -> $OUT/reel.mp4
Export: 1080x1920, 30 fps, H.264 High 4.1 (<=12 Mbps), AAC 48 kHz stereo, faststart.
Works for Instagram Reels, Facebook Reels and YouTube Shorts.
Scene types: hook, compare, stat, chart, chips, bullets, rule, end.
Style: editorial (Reference 1). *word* = sky-blue + underline; a line starting with ~ = sky-blue italic accent line.
"""
import json, os, re, base64, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = int(os.environ.get("W", 1080)); H = int(os.environ.get("H", 1920))
FPS = int(os.environ.get("FPS", 30)); S = W / 1080.0
OUTDIR = os.environ.get("OUT", ".")

# ---- SNG brand ----
WHITE = (255, 255, 255); WASH = (232, 245, 255)
SKY = (14, 165, 233); SKY_D = (3, 105, 161); SKY_L = (186, 230, 253)
NAVY = (11, 31, 58); SUN = (255, 196, 0)
UP = (16, 185, 129); DOWN = (239, 68, 68)
MUTED = (100, 116, 139); GRID = (236, 244, 252); SHADOW = (222, 234, 246); RULE = (203, 213, 225)
COL = {"sky": SKY, "teal": SKY, "navy": NAVY, "sun": SUN, "amber": SUN, "up": UP, "green": UP, "down": DOWN, "red": DOWN}

def load_brand_fonts():
    """Plus Jakarta Sans (brand font). FONTS / FONTS_FILE = JSON {"bold": b64, "regular": b64}; or FONT_DIR with the TTFs."""
    import base64
    tmp = os.environ.get("TMP", "/tmp"); got = {}
    raw = ""
    p = os.environ.get("FONTS_FILE")
    if p and os.path.exists(p): raw = open(p).read()
    else: raw = os.environ.get("FONTS", "")
    if raw.strip():
        for k, b in json.loads(raw).items():
            fp = os.path.join(tmp, f"pjs_{k}.ttf"); open(fp, "wb").write(base64.b64decode(b)); got[k] = fp
    for k, env in (("bold", "FONT_BOLD"), ("regular", "FONT_REGULAR"), ("italic", "FONT_ITALIC")):
        p = os.environ.get(env + "_FILE"); v = open(p).read() if p and os.path.exists(p) else os.environ.get(env, "")
        if v.strip():
            fp = os.path.join(tmp, f"pjs_{k}.ttf"); open(fp, "wb").write(base64.b64decode("".join(v.split()))); got[k] = fp
            ImageFont.truetype(fp, 20)
    fd = os.environ.get("FONT_DIR")
    if fd and os.path.isdir(fd):
        for k, n in [("italic", "PlusJakartaSans-ExtraBoldItalic.ttf"), ("bold", "PlusJakartaSans-ExtraBold.ttf"), ("bold", "PlusJakartaSans-Bold.ttf"), ("regular", "PlusJakartaSans-Medium.ttf"), ("regular", "PlusJakartaSans-Regular.ttf")]:
            if k not in got and os.path.exists(os.path.join(fd, n)): got[k] = os.path.join(fd, n)
    def fallback(bold):
        for n in (["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["NotoSans-Regular.ttf", "DejaVuSans.ttf"]):
            for root in ["/usr/share/fonts", "/usr/local/share/fonts"]:
                for dp, _, fs in os.walk(root):
                    if n in fs: return os.path.join(dp, n)
    b = got.get("bold") or fallback(True)
    return b, got.get("regular") or fallback(False), got.get("italic") or b
FB, FR, FI = load_brand_fonts()
_fc = {}
def font(sz, bold=True, italic=False):
    k = (max(1, int(sz * S)), bold, italic)
    if k not in _fc: _fc[k] = ImageFont.truetype(FI if italic else (FB if bold else FR), k[0])
    return _fc[k]

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def ease_back(t):
    if t <= 0: return 0.0
    t = min(1.0, t); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def mix(a, b, t): t = max(0.0, min(1.0, t)); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def read_text(env, envfile):
    p = os.environ.get(envfile)
    if p and os.path.exists(p): return open(p, encoding="utf-8").read()
    return os.environ.get(env, "")

spec = json.loads(read_text("SCENES", "SCENES_FILE"))
voice = os.environ.get("VOICE", "")
def audio_duration(p):
    if not p or not os.path.exists(p): return float(spec.get("duration", 45))
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())
DUR = audio_duration(voice) + float(spec.get("tail", 0.8))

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

scenes = spec["scenes"]
TTS = parse_words(read_text("WORDS", "WORDS_FILE"))
# Subtitles use the Roman Hinglish "vo" text; timings come from the TTS word list by position.
ROMAN = [(w, k) for k, sc in enumerate(scenes) for w in (sc.get("vo") or " ".join(sc.get("lines", []))).replace("*", "").split()]
n = len(ROMAN); WORDS = []
if TTS and n:
    m = len(TTS)
    for i, (w, k) in enumerate(ROMAN):
        j0 = min(m - 1, round(i * m / n)); j1 = min(m - 1, max(j0, round((i + 1) * m / n) - 1))
        WORDS.append((w, TTS[j0][1], TTS[j1][2], k))
elif n:
    span = max(1.0, DUR - float(spec.get("tail", 0.8)) - 0.15); lens = [len(w) + 2 for w, _ in ROMAN]; acc = 0.15
    for (w, k), L in zip(ROMAN, lens):
        d0 = span * L / sum(lens); WORDS.append((w, acc, acc + d0, k)); acc += d0
first = {}
for w in WORDS: first.setdefault(w[3], w[1])
for k, sc in enumerate(scenes):
    t = 0.0 if k == 0 else first.get(k, scenes[k - 1]["_t0"] + 2.0)
    sc["_t0"] = max(0.0, t - (0.12 if k else 0))
for k, sc in enumerate(scenes):
    sc["_t1"] = scenes[k + 1]["_t0"] if k + 1 < len(scenes) else DUR

def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())
for k, sc in enumerate(scenes):
    sc["_words"] = [(norm(w[0]), w[1] - sc["_t0"], w[2] - sc["_t0"]) for w in WORDS if w[3] == k]
CUR = {"sc": None, "t": 0.0}
def when(text, default):
    """Local time (s) when the first meaningful word of `text` is spoken in the current scene."""
    sc = CUR["sc"]
    if not sc or not text: return default
    keys = [norm(x) for x in re.sub(r"[*~]", "", str(text)).split()]
    keys = [x for x in keys if len(x) >= 2] or [x for x in keys if x]
    for key in keys:
        for nw, a, b in sc["_words"]:
            if nw and (nw == key or (len(key) >= 4 and (nw.startswith(key[:5]) or key.startswith(nw[:5]) and len(nw) >= 4))):
                return max(0.0, a - 0.12)
    return default
def spoken(word):
    """True while `word` is being said (plus a short tail) in the current scene."""
    sc = CUR["sc"]; key = norm(word)
    if not sc or not key: return 0.0
    lt = CUR["t"] - sc["_t0"]
    for nw, a, b in sc["_words"]:
        if nw == key or (len(key) >= 4 and nw.startswith(key[:5])):
            if a - 0.05 <= lt <= b + 0.45: return 1.0 - max(0.0, lt - b) / 0.5
    return 0.0
CHUNKS, cur = [], []
for i, w in enumerate(WORDS):
    cur.append(w)
    nxt = WORDS[i + 1] if i + 1 < len(WORDS) else None
    if (not nxt or nxt[3] != w[3] or len(cur) >= 4 or re.search(r"[.?!,:]$", w[0]) or nxt[1] - w[2] > 0.35
            or (len(cur) >= 3 and len(" ".join(x[0] for x in cur)) > 18)):
        CHUNKS.append(cur); cur = []

# ---- drawing helpers ----
def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=int(width))
def card(d, box, r, fill=WHITE, outline=None, width=0, lift=1.0):
    rrect(d, [box[0] + 2 * S, box[1] + 12 * S * lift, box[2] - 2 * S, box[3] + 12 * S * lift], r, fill=SHADOW)
    rrect(d, box, r, fill=fill, outline=outline, width=width)
def text_c(d, y, text, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)
def wrap(d, text, f, maxw):
    out, line = [], ""
    for word in text.split():
        t = (line + " " + word).strip()
        if d.textlength(t, font=f) <= maxw or not line: line = t
        else: out.append(line); line = word
    if line: out.append(line)
    return out
def rich_len(d, text, f): return d.textlength(text.replace("*", ""), font=f)
def rich_wrap(d, text, f, maxw):
    toks = []
    for part in re.split(r"(\*[^*]+\*)", text):
        if not part: continue
        hi = part.startswith("*"); ws = part.strip("*").split()
        if not hi and toks and part[0] in ",.?!:;)" and ws: toks[-1] += ws.pop(0)
        toks += [("*" + w + "*") if hi else w for w in ws]
    lines, cur = [], []
    for t in toks:
        if cur and rich_len(d, " ".join(cur + [t]), f) > maxw: lines.append(" ".join(cur)); cur = [t]
        else: cur.append(t)
    if cur: lines.append(" ".join(cur))
    return [re.sub(r"\* \*", " ", l) for l in lines]
def rich(d, x, y, text, f, base=NAVY, a=1.0, marker=SUN, on_marker=NAVY):
    """Draw text; *words* get a sunshine marker behind them."""
    for part in re.split(r"(\*[^*]+\*)", text):
        if not part: continue
        p = part.strip("*"); w = d.textlength(p, font=f)
        if part.startswith("*"):
            sz = f.size; hc = NAVY; pz = max(spoken(w_) for w_ in p.split()) if a >= 1 else 0
            if pz > 0 and base != WHITE:
                g = 10 * S * pz; rrect(d, [x - g, y + sz * 0.08 - g * 0.5, x + w + g, y + sz * 1.26 + g * 0.5], 12 * S, fill=mix(WHITE, SKY_L, pz))
                for k_ in range(3):
                    ang = -2.3 + k_ * 0.75; r0 = sz * 0.55; r1 = r0 + 26 * S * pz
                    cx_, cy_ = x + w + 6 * S, y + sz * 0.1
                    import math as _m
                    d.line([cx_ + _m.cos(ang) * r0 * 0.3, cy_ + _m.sin(ang) * r0 * 0.3, cx_ + _m.cos(ang) * r1 * 0.6, cy_ + _m.sin(ang) * r1 * 0.6], fill=mix(WHITE, SUN, pz), width=int(5 * S))
            d.text((x, y), p, font=f, fill=hc if base == WHITE else mix(WHITE, SKY_D if pz > 0 else SKY, a))
            ul = max(4, int(sz * 0.07)); uy = y + sz * 1.16
            d.rectangle([x, uy, x + w * a, uy + ul], fill=WHITE if base == WHITE else SKY); x += w
        else:
            d.text((x, y), p, font=f, fill=base if base == WHITE else mix(WHITE, base, a)); x += w
def itext(d, xy, text, f, fill):
    if FI != FB: d.text(xy, text, font=f, fill=fill); return
    k = 0.2; w = int(d.textlength(text, font=f)); h = int(f.size * 1.4); pad = int(h * k) + 4
    m = Image.new("L", (w + pad, h)); ImageDraw.Draw(m).text((pad, 0), text, font=f, fill=255)
    m = m.transform(m.size, Image.AFFINE, (1, k, 0, 0, 1, 0), resample=Image.BICUBIC)
    d._image.paste(Image.new("RGB", m.size, fill), (int(xy[0]) - pad // 2, int(xy[1])), m)
def draw_lines(d, lines, y, size, lt, stagger=0.18, maxw=None, base=NAVY):
    maxw = maxw or W - 150 * S; f = font(size)
    fi = font(size, italic=True)
    prev = -1.0
    for i, ln in enumerate(lines):
        ti = 0.0 if i == 0 else max(prev + stagger, when(ln, prev + stagger))
        prev = ti
        a = ease((lt - ti) / 0.35); acc = ln.startswith("~"); ln = ln.lstrip("~"); ff = fi if acc else f
        for sub in rich_wrap(d, ln, ff, maxw):
            if a > 0:
                if acc: itext(d, ((W - d.textlength(sub.replace("*", ""), font=ff)) / 2, y + (1 - a) * 40 * S), sub.replace("*", ""), ff, mix(WHITE, SKY, a))
                else: rich(d, (W - rich_len(d, sub, f)) / 2, y + (1 - a) * 40 * S, sub, f, base, a)
            y += size * S * 1.24
        y += 14 * S
    return y
def chip(d, x, y, text, col, a=1.0, size=30):
    f = font(size); w = d.textlength(text, font=f) + 44 * S
    rrect(d, [x, y, x + w, y + size * S * 1.9], size * S * 0.95, fill=mix(WHITE, col, a))
    d.text((x + 22 * S, y + size * S * 0.33), text, font=f, fill=mix(WHITE, NAVY if col == SUN else WHITE, a) if col == SUN else WHITE)
    return w

def make_bg():
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    step = int(72 * S)
    for x in range(0, W, step): d.line([(x, 0), (x, H)], fill=GRID)
    for y in range(0, H, step): d.line([(0, y), (W, y)], fill=GRID)
    fade = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(fade)
    fd.rectangle([0, 0, W, int(250 * S)], fill=255); fd.rectangle([0, H - int(700 * S), W, H], fill=255)
    fade = fade.filter(ImageFilter.GaussianBlur(int(60 * S)))
    im = Image.composite(Image.new("RGB", (W, H), WHITE), im, fade)
    ImageDraw.Draw(im).rectangle([0, H - 10 * S, W, H], fill=SKY)
    return im
BGIMG = make_bg()

SECTION = {"hook": "THE QUESTION", "compare": "SAMJHO", "stat": "THE NUMBER", "chart": "ON THE CHART", "chips": "WHAT TO WATCH",
           "bullets": "KEY POINTS", "rule": "THE RULE", "end": "TAKEAWAY"}
def header(d, t, sc=None, k=0):
    if sc is not None:
        lab = f"{k + 1:02d}   {sc.get('section', SECTION.get(sc['type'], ''))}"
        d.text((64 * S, 74 * S), lab, font=font(26), fill=SKY_D)
    f2 = font(22); bm = spec.get("brand", os.environ.get("BRAND_NAME", "SNG Chart Labs")); bx = W - 64 * S - d.textlength(bm, font=f2)
    d.ellipse([bx - 22 * S, 84 * S, bx - 10 * S, 96 * S], fill=SKY); d.text((bx, 77 * S), bm, font=f2, fill=MUTED)
    d.rectangle([64 * S, 124 * S, W - 64 * S, 126 * S], fill=RULE)
    d.rectangle([64 * S, 123 * S, 64 * S + (W - 128 * S) * min(1, t / DUR), 127 * S], fill=SKY)
    fm = font(22, False); d.text((64 * S, 144 * S), spec.get("disclaimer", "Educational content only. Not investment advice."), font=fm, fill=MUTED)
    ep = f"{spec.get('episode', '')} · {spec.get('series', 'LEARNING JOURNAL').title()}"
    d.text((W - 64 * S - d.textlength(ep, font=fm), 144 * S), ep, font=fm, fill=MUTED)

def subtitles(d, t):
    for ch in CHUNKS:
        if ch[0][1] - 0.05 <= t <= ch[-1][2] + 0.25:
            f = font(56); total = d.textlength(" ".join(w[0] for w in ch), font=f) + 6 * S * (len(ch) - 1)
            y = H - 560 * S; x = (W - total) / 2
            for w in ch:
                on = w[1] - 0.05 <= t <= w[2] + 0.05; ww = d.textlength(w[0], font=f)
                if on:
                    pp = ease((t - w[1] + 0.05) / 0.12); fb = font(56 + 4 * pp); wb = d.textlength(w[0], font=fb)
                    d.text((x + (ww - wb) / 2, y - 8 * S * pp), w[0], font=fb, fill=SKY)
                    d.rectangle([x, y + 74 * S, x + ww * pp, y + 80 * S], fill=SKY)
                else: d.text((x, y), w[0], font=f, fill=NAVY if t > w[2] else MUTED)
                x += d.textlength(w[0] + " ", font=f) + 6 * S
            return

TOP = 260 * S
def kicker(d, y, text, lt):
    a = ease(lt / 0.3); f = font(30); w = d.textlength(text, font=f); c = mix(WHITE, SKY_D, a)
    text_c(d, y + 8 * S, text, f, c); L = 70 * S * a
    d.rectangle([(W - w) / 2 - 24 * S - L, y + 26 * S, (W - w) / 2 - 24 * S, y + 29 * S], fill=mix(WHITE, SKY, a))
    d.rectangle([(W + w) / 2 + 24 * S, y + 26 * S, (W + w) / 2 + 24 * S + L, y + 29 * S], fill=mix(WHITE, SKY, a))
    return y + 100 * S

def sc_hook(d, sc, lt):
    y = TOP + 150 * S
    if sc.get("kicker"): y = kicker(d, y, sc["kicker"], lt)
    draw_lines(d, sc.get("lines", []), y, sc.get("size", 86), lt)

def sc_compare(d, sc, lt):
    y0 = TOP + 60 * S
    if sc.get("title"): y0 = draw_lines(d, [sc["title"]], y0, 56, lt) + 30 * S
    cw = (W - 180 * S) / 2; cards = sc["cards"][:2]
    for i, c in enumerate(cards):
        a = ease_back((lt - (when(c["say"], 0.15 + i * 0.25) if c.get("say") else 0.15 + i * 0.25)) / 0.5)
        if a <= 0: continue
        x = 60 * S + i * (cw + 60 * S); yy = y0 + (1 - a) * 120 * S
        win = c.get("win")
        card(d, [x, yy, x + cw, yy + 540 * S], 36 * S, fill=SKY if win else WHITE, outline=None if win else SKY_L, width=4 * S)
        tc = WHITE if win else NAVY
        f1 = font(40); f2 = font(124); f3 = font(30, False)
        d.text((x + (cw - d.textlength(c["name"], font=f1)) / 2, yy + 50 * S), c["name"], font=f1, fill=tc)
        d.text((x + (cw - d.textlength(c["value"], font=f2)) / 2, yy + 160 * S), c["value"], font=f2, fill=WHITE if win else MUTED)
        for k, ln in enumerate(wrap(d, c.get("sub", ""), f3, cw - 50 * S)):
            d.text((x + (cw - d.textlength(ln, font=f3)) / 2, yy + 360 * S + k * 42 * S), ln, font=f3, fill=SKY_L if win else MUTED)
        if win and lt > 1.2:
            chip(d, x + cw / 2 - 90 * S, yy - 32 * S, "BETTER", SUN, ease((lt - 1.2) / 0.3))
    a = ease((lt - 1.0) / 0.6)
    if a > 0 and sc.get("arrow"):
        win = 0 if cards[0].get("win") else 1; yA = y0 + 640 * S; cx = W / 2; dirn = -1 if win == 0 else 1
        tx = cx + dirn * 260 * S * a
        d.line([cx - dirn * 40 * S, yA, tx, yA], fill=SKY_D, width=int(12 * S))
        d.polygon([(tx + dirn * 40 * S, yA), (tx, yA - 32 * S), (tx, yA + 32 * S)], fill=SKY_D)
        draw_lines(d, ["*" + sc["arrow"] + "*"], yA + 60 * S, 44, lt - 1.0)
    if sc.get("note"): text_c(d, y0 + 860 * S, sc["note"], font(30, False), MUTED)

def sc_stat(d, sc, lt):
    y = TOP + 140 * S
    if sc.get("kicker"): y = kicker(d, y, sc["kicker"], lt)
    a = ease_back((lt - 0.2) / 0.6)
    col = {"up": SKY, "down": DOWN}.get(sc.get("dir"), SKY_D)
    if a > 0:
        fs = 160
        while fs > 60 and d.textlength(sc["value"], font=font(fs)) > W - 160 * S: fs -= 6
        f = font(fs * max(0.05, a)); text_c(d, y + 30 * S + (1 - a) * 40 * S, sc["value"], f, col)
    y += 280 * S
    if sc.get("dir") in ("up", "down") and a > 0:
        cx, s = W / 2, 64 * S * a
        pts = [(cx, y - s), (cx - s, y + s * 0.5), (cx + s, y + s * 0.5)] if sc["dir"] == "up" else [(cx, y + s), (cx - s, y - s * 0.5), (cx + s, y - s * 0.5)]
        d.polygon(pts, fill=col); y += 130 * S
    draw_lines(d, sc.get("lines", []), y, sc.get("size", 56), lt - 0.6)

def sc_chart(d, sc, lt):
    y0 = TOP + 40 * S
    if sc.get("title"): y0 = draw_lines(d, [sc["title"]], y0, 52, lt) + 20 * S
    cs = sc["candles"]; lo = min(c[2] for c in cs); hi = max(c[1] for c in cs)
    for lv in sc.get("levels", []): lo, hi = min(lo, lv["y"]), max(hi, lv["y"])
    pad = (hi - lo) * 0.14; lo -= pad; hi += pad
    box = [70 * S, y0, W - 70 * S, y0 + 760 * S]
    card(d, box, 32 * S, outline=SKY_L, width=3 * S)
    yv = lambda v: box[3] - 50 * S - (v - lo) / (hi - lo) * (box[3] - box[1] - 100 * S)
    cw = (box[2] - box[0] - 80 * S) / len(cs); shown = lt / max(0.5, sc.get("build", 2.5)) * len(cs)
    for lv in sc.get("levels", []):
        a = ease((lt - lv.get("at", 1.0)) / 0.4)
        if a <= 0: continue
        col = COL.get(lv.get("color", "sky"), SKY); yy = yv(lv["y"]); x1 = box[0] + 30 * S + (box[2] - box[0] - 60 * S) * a
        for xx in range(int(box[0] + 30 * S), int(x1), int(28 * S)): d.line([xx, yy, min(x1, xx + 16 * S), yy], fill=col, width=int(4 * S))
        d.text((box[0] + 40 * S, yy - 46 * S), lv["label"], font=font(28), fill=col)
    for i, (o, h, l, c) in enumerate(cs):
        a = max(0.0, min(1.0, shown - i))
        if a <= 0: break
        x = box[0] + 40 * S + i * cw + cw * 0.2; col = UP if c >= o else DOWN; mid = (o + c) / 2
        d.line([x + cw * 0.3, yv(mid + (h - mid) * a), x + cw * 0.3, yv(mid + (l - mid) * a)], fill=col, width=int(5 * S))
        t1, b1 = sorted([yv(mid + (o - mid) * a), yv(mid + (c - mid) * a)])
        rrect(d, [x, t1, x + cw * 0.6, max(b1, t1 + 4 * S)], 4 * S, fill=col)
    for mk in sc.get("marks", []):
        a = ease((lt - (when(mk["word"], mk.get("at", 2.5)) if mk.get("word") else mk.get("at", 2.5))) / 0.4)
        if a <= 0: continue
        o, h, l, c = cs[mk["i"]]; col = COL.get(mk.get("color", "sky"), SKY)
        x = box[0] + 40 * S + mk["i"] * cw + cw * 0.5; fw = d.textlength(mk["label"], font=font(30)) + 44 * S
        yy = yv(h) - 110 * S if mk.get("pos", "top") == "top" else yv(l) + 50 * S
        chip(d, min(max(box[0] + 10 * S, x - fw / 2), box[2] - fw - 10 * S), yy, mk["label"], col, a)
    if sc.get("note"): text_c(d, box[3] + 34 * S, sc["note"], font(28, False), MUTED)

def starts(items, keyf, base, per):
    out, prev = [], -9.0
    for i, it in enumerate(items):
        t = when(keyf(it), base + i * per) if i else min(base, when(keyf(it), base))
        t = max(t, prev + 0.35); out.append(t); prev = t
    return out
def sc_chips(d, sc, lt):
    y = TOP + 80 * S
    if sc.get("title"): y = draw_lines(d, [sc["title"]], y, 60, lt) + 30 * S
    items = sc["items"]; per = max(0.6, (sc["_t1"] - sc["_t0"] - 0.6) / len(items))
    st = starts(items, lambda it: it.get("say") or it["head"], 0.3, per)
    for i, it in enumerate(items):
        a = ease_back((lt - st[i]) / 0.45)
        if a <= 0: continue
        active = i == len(items) - 1 or lt < st[i + 1]
        x0 = 90 * S - (1 - a) * 80 * S
        card(d, [x0, y, W - 90 * S, y + 190 * S], 32 * S, fill=SKY if active else WHITE, outline=None if active else SKY_L, width=4 * S)
        d.ellipse([x0 + 34 * S, y + 50 * S, x0 + 124 * S, y + 140 * S], fill=SUN if active else SKY_L)
        f = font(48); num = str(i + 1)
        d.text((x0 + 79 * S - d.textlength(num, font=f) / 2, y + 62 * S), num, font=f, fill=NAVY)
        d.text((x0 + 160 * S, y + 38 * S), it["head"], font=font(46), fill=WHITE if active else NAVY)
        if it.get("sub"): d.text((x0 + 160 * S, y + 108 * S), it["sub"], font=font(30, False), fill=SKY_L if active else MUTED)
        y += 230 * S

def sc_bullets(d, sc, lt):
    y = TOP + 100 * S
    if sc.get("title"): y = draw_lines(d, [sc["title"]], y, 64, lt) + 40 * S
    per = max(0.5, (sc["_t1"] - sc["_t0"] - 0.5) / max(1, len(sc["items"])))
    st = starts(sc["items"], lambda it: it, 0.3, per)
    for i, it in enumerate(sc["items"]):
        a = ease((lt - st[i]) / 0.4)
        if a <= 0: continue
        d.ellipse([90 * S, y + 18 * S, 116 * S, y + 44 * S], fill=mix(WHITE, SKY, a)); f = font(46)
        for ln in rich_wrap(d, it, f, W - 260 * S):
            rich(d, 140 * S + (1 - a) * 40 * S, y, ln, f, NAVY, a); y += 62 * S
        y += 40 * S

def sc_rule(d, sc, lt):
    a = ease_back(lt / 0.55); size = sc.get("size", 64); f = font(size); lines = []
    for ln in sc.get("lines", []): lines += rich_wrap(d, ln, f, W - 260 * S) + [""]
    lines = lines[:-1]
    hgt = 210 * S + sum(size * S * 1.3 if l else 24 * S for l in lines)
    y = TOP + 300 * S + (1 - a) * 150 * S; bx = [70 * S, y, W - 70 * S, y + hgt]
    card(d, bx, 44 * S, fill=SKY)
    chip(d, W / 2 - 115 * S, bx[1] - 32 * S, "THE RULE", SUN, min(1, max(0, a)), 32)
    yy = bx[1] + 115 * S
    for sub in lines:
        if not sub: yy += 24 * S; continue
        rich(d, (W - rich_len(d, sub, f)) / 2, yy, sub, f, WHITE); yy += size * S * 1.3

def sc_end(d, sc, lt):
    y = TOP + 220 * S
    if sc.get("takeaway"): y = kicker(d, y, sc.get("kicker", "AAJ KA TAKEAWAY"), lt)
    y = draw_lines(d, [sc["takeaway"]] if sc.get("takeaway") else [], y, 66, lt)
    y = draw_lines(d, sc.get("lines", []), y + 20 * S, 44, lt - 0.3)
    if sc.get("next"):
        aa = ease((lt - 0.8) / 0.4); t = "NEXT: " + sc["next"]; f = font(40); w = d.textlength(t, font=f) + 70 * S
        if aa > 0:
            card(d, [(W - w) / 2, y + 80 * S, (W + w) / 2, y + 176 * S], 48 * S, fill=mix(WHITE, SKY, aa))
            text_c(d, y + 104 * S, t, f, WHITE)
    if lt > 1.2:
        chip(d, W / 2 - 150 * S, y + 240 * S, "FOLLOW + SAVE", SUN, ease((lt - 1.2) / 0.3), 34)

R = {"hook": sc_hook, "compare": sc_compare, "stat": sc_stat, "chart": sc_chart, "chips": sc_chips,
     "bullets": sc_bullets, "rule": sc_rule, "end": sc_end}

import random as _rnd
_rnd.seed(7)
DOTS = [(_rnd.uniform(0, W), _rnd.uniform(220 * S, H - 640 * S), _rnd.uniform(4, 9) * S, _rnd.uniform(8, 22) * S, _rnd.uniform(0, 6.28)) for _ in range(16)]
def particles(d, t):
    import math
    for x, y, r, sp, ph in DOTS:
        yy = (y - t * sp) % (H - 860 * S) + 220 * S; xx = x + math.sin(t * 0.6 + ph) * 14 * S
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=SKY_L if r > 6 * S else GRID)
def wipe(d, lt):
    if lt > 0.42: return
    p = ease(lt / 0.42); x = -260 * S + (W + 520 * S) * p
    d.polygon([(x - 120 * S, 200 * S), (x + 60 * S, 200 * S), (x - 40 * S, H - 600 * S), (x - 220 * S, H - 600 * S)], fill=SKY_L)
    d.polygon([(x + 70 * S, 200 * S), (x + 110 * S, 200 * S), (x + 10 * S, H - 600 * S), (x - 30 * S, H - 600 * S)], fill=SKY)
def frame(t):
    im = BGIMG.copy(); d = ImageDraw.Draw(im); CUR["t"] = t
    particles(d, t)
    for k, sc in enumerate(scenes):
        if sc["_t0"] <= t < sc["_t1"] or (sc is scenes[-1] and t >= sc["_t0"]):
            CUR["sc"] = sc; header(d, t, sc, k); R[sc["type"]](d, sc, t - sc["_t0"])
            if k: wipe(d, t - sc["_t0"])
            break
    if spec.get("subtitles", True): subtitles(d, t)
    return im

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    out = os.path.join(OUTDIR, os.environ.get("OUTNAME", "reel.mp4"))
    tmpv = os.path.join(os.environ.get("TMP", "/tmp"), "silent.mp4")
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-profile:v", "high", "-level", "4.1",
           "-maxrate", "12M", "-bufsize", "24M", "-g", str(FPS * 2), "-pix_fmt", "yuv420p", tmpv]
    pr = subprocess.Popen(enc, stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): pr.stdin.write(frame(i / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    if voice and os.path.exists(voice):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-i", voice, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", "-ac", "2", "-af", "apad", "-shortest", "-movflags", "+faststart", out], check=True)
    else:
        shutil.move(tmpv, out)
    for k, s in enumerate(filter(None, os.environ.get("SNAPS", "").split(","))):
        frame(float(s)).save(os.path.join(os.environ.get("SNAPDIR", OUTDIR), f"snap_{k}.png"))

if __name__ == "__main__":
    main()
