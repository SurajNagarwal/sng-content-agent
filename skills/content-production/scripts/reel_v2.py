#!/usr/bin/env python3
"""SNG Chart Labs Format v2 renderer: "Missed Move" chart study (business/format-v2.md).

Layout (1080x1920, dark):
  * title bar at the top for the whole video
  * top zone: two drawn emoji characters (BEGINNER + MENTOR) reacting, with speech bubbles
  * big bold caption, one coloured key word (*word*: yellow key term, +word+ green, !word! red)
  * bottom zone: the real chart (our own renderer, no platform screenshot), candles revealed
    step by step, marks animate in: liquidity line, sweep circle, MSS dashed line, FVG box,
    risk/reward box, 1:1..1:N lines with ticks
  * bottom label: "<date> · <pair> · <tf> · Hypothetical study, not a signal"
  * last scene: Move Finder product card (business/products.md wording)

Inputs (env): SPEC_FILE (spec.json), BARS_FILE (csv utc,open,high,low,close), VOICE (mp3),
WORDS_FILE (Scribe/ElevenLabs words json, optional), OUT, OUTNAME, FONT_DIR, NO_MUSIC=1 to drop the bed.
Scenes start at their "anchor" word in the transcript (n-th match), else proportionally.
"""
import csv, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import sfx_mix

W, H, FPS = 1080, 1920, 30
BG = (10, 16, 30); PANEL = (17, 26, 46); GRIDC = (30, 42, 66); TXT = (236, 242, 250); MUTE = (140, 155, 180)
SKY = (14, 165, 233); YEL = (255, 204, 0); UPC = (16, 200, 140); DNC = (240, 70, 80)
PURP = (168, 110, 255); ORNG = (255, 150, 40); WHITE = (255, 255, 255)

FD = os.environ.get("FONT_DIR", "")
FB = os.path.join(FD, "PlusJakartaSans-ExtraBold.ttf"); FR = os.path.join(FD, "PlusJakartaSans-Medium.ttf")
for p in (FB, FR):
    if not os.path.exists(p): raise SystemExit(f"reel_v2: brand font missing: {p}")
_fc = {}
def font(sz, bold=True):
    k = (int(sz), bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FB if bold else FR, k[0])
    return _fc[k]

def clamp(t): return max(0.0, min(1.0, t))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t):
    if t <= 0: return 0.0
    t = min(1.0, t); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def mix(a, b, t): t = clamp(t); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

spec = json.load(open(os.environ["SPEC_FILE"], encoding="utf-8"))
scenes = spec["scenes"]
bars = []
for r in csv.DictReader(open(os.environ["BARS_FILE"])):
    bars.append({"t": r["utc"], "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])})
win = spec["chart"]["window"]
idx = {b["t"]: i for i, b in enumerate(bars)}
bars = bars[idx[win[0]]: idx[win[1]] + 1]
bi = {b["t"]: i for i, b in enumerate(bars)}
NB = len(bars)

voice = os.environ.get("VOICE", "")
TEMPO = float(os.environ.get("TEMPO", spec.get("tempo", 1.0)))
if voice and abs(TEMPO - 1.0) > 0.01:   # speed the voice up (pitch kept) to hit the 30-45 s target
    fast = os.path.join(os.environ.get("OUT", "."), "_voice_fast.wav")
    os.makedirs(os.path.dirname(fast) or ".", exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-filter:a", f"atempo={TEMPO}", "-ar", "48000", fast], check=True)
    voice = fast
def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())
VD = dur_of(voice); DUR = VD + float(spec.get("tail", 1.2))

# ---------- scene timing from transcript anchors ----------
words = []
wf = os.environ.get("WORDS_FILE")
if wf and os.path.exists(wf):
    data = json.load(open(wf, encoding="utf-8"))
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("words"), list):
                for w in o["words"]:
                    if isinstance(w, dict) and w.get("type", "word") == "word" and w.get("start") is not None:
                        words.append((str(w.get("text") or w.get("word")).strip(), float(w["start"]) / TEMPO))
                return
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(data)
def norm(s): return re.sub(r"[^\w\u0900-\u097F]", "", s.lower())   # keep Devanagari vowel signs: else स्टॉप (stop) == स्टेप (step)
def pauses(p):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", p, "-af", "silencedetect=n=-35dB:d=0.18", "-f", "null", "-"], capture_output=True, text=True)
    return [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", r.stderr)]
PAUSES = pauses(voice) if not words else []
starts = []
for k, sc in enumerate(scenes):
    if k == 0: starts.append(0.0); continue
    t = None; anc = sc.get("anchor")
    if anc and words:
        alts = [norm(a) for a in anc["any"]]; need = anc.get("nth", 1); seen = 0
        for w, st in words:
            nw = norm(w)
            if any(nw.startswith(a) for a in alts if a):
                seen += 1
                if seen == need and st > (starts[-1] + 0.3): t = st - 0.12; break
    if t is None:   # no transcript: place scenes by the length of their spoken text, snapped to a real pause
        tot = sum(len(x.get("say", "")) for x in scenes) or 1
        t = VD * sum(len(x.get("say", "")) for x in scenes[:k]) / tot
        near = [p for p in PAUSES if abs(p - t) <= 1.6 and p > starts[-1] + 1.0]
        if near: t = min(near, key=lambda p: abs(p - t)) - 0.05
    t = max(t, starts[-1] + 1.0)   # scenes always move forward
    starts.append(t)
for k, sc in enumerate(scenes):
    sc["t0"] = starts[k]; sc["t1"] = starts[k + 1] if k + 1 < len(scenes) else DUR
print("scene starts:", [round(s, 2) for s in starts], "dur", round(DUR, 2), flush=True)

# ---------- chart geometry ----------
CX0, CX1, CY0, CY1 = 70, 1010, 1010, 1730
S = spec["setup"]
VIEW = {}   # eased camera: lo/hi price and candle step; zooms out as candles are revealed
def view_target(nvis, marks):
    ps = [b["l"] for b in bars[:nvis]] + [b["h"] for b in bars[:nvis]]
    if "liq" in marks: ps.append(S["liq_price"])
    if "rr" in marks:
        risk = abs(S["stop"] - S["entry"]); dirn = -1 if S["side"] == "bear" else 1
        ps += [S["stop"], S["entry"] + dirn * risk * S["rr_max"]]
    lo, hi = min(ps), max(ps); rng = max(hi - lo, abs(hi) * 0.004)
    return lo - rng * 0.12, hi + rng * 0.12, (CX1 - CX0 - 120) / max(nvis + 6, 18)
def set_view(nvis, marks, t):
    lo, hi, st = view_target(nvis, marks)
    if not VIEW or abs(t - VIEW.get("t", -9) - 1 / FPS) > 1e-3:   # first frame or preview jump: snap
        VIEW.update(lo=lo, hi=hi, step=st)
    else:
        k = 0.12; VIEW["lo"] += (lo - VIEW["lo"]) * k; VIEW["hi"] += (hi - VIEW["hi"]) * k; VIEW["step"] += (st - VIEW["step"]) * k
    VIEW["t"] = t
def py(p): return CY1 - (p - VIEW["lo"]) / (VIEW["hi"] - VIEW["lo"]) * (CY1 - CY0)
def bx(i): return CX0 + 10 + VIEW["step"] * (i + 0.5)

CUES = []
_cued = set()
HIT_AT = {}
def cue(key, name, t):
    if key not in _cued: _cued.add(key); CUES.append((name, round(t, 3)))

# ---------- characters ----------
def face(d, cx, cy, r, col, mood, t, glasses=False, cap=None):
    bob = math.sin(t * 6) * 6 if mood in ("excited", "celebrate") else math.sin(t * 2) * 3
    cy += bob
    if mood == "shocked": r *= 1 + 0.05 * math.sin(t * 25) * clamp(1 - (t % 1))
    d.ellipse([cx - r, cy - r + 10, cx + r, cy + r + 10], fill=(0, 0, 0))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    d.ellipse([cx - r * 0.75, cy - r * 0.85, cx + r * 0.1, cy - r * 0.35], fill=mix(col, WHITE, 0.35))
    ex = r * 0.36; ey = cy - r * 0.12; er = r * 0.13
    blink = (t % 3.1) < 0.12
    if mood == "sleep":
        for s in (-1, 1): d.arc([cx + s * ex - er, ey - er * 0.4, cx + s * ex + er, ey + er], 200, 340, fill=(40, 30, 10), width=7)
        d.ellipse([cx - r * 0.12, cy + r * 0.38, cx + r * 0.12, cy + r * 0.52], fill=(40, 30, 10))
        for j in range(3):
            ph = (t * 0.8 + j / 3) % 1
            zf = font(40 + 24 * j); d.text((cx + r * 0.8 + 30 * j, cy - r * 0.6 - 90 * ph - 40 * j), "z", font=zf, fill=mix(BG, TXT, 1 - ph))
        return
    if mood == "shocked":
        for s in (-1, 1):
            d.ellipse([cx + s * ex - er * 1.5, ey - er * 1.5, cx + s * ex + er * 1.5, ey + er * 1.5], fill=WHITE)
            d.ellipse([cx + s * ex - er * 0.6, ey - er * 0.6, cx + s * ex + er * 0.6, ey + er * 0.6], fill=(20, 20, 20))
        d.ellipse([cx - r * 0.18, cy + r * 0.3, cx + r * 0.18, cy + r * 0.72], fill=(60, 20, 20))
    elif mood == "facepalm":
        for s in (-1, 1): d.line([cx + s * ex - er, ey, cx + s * ex + er, ey], fill=(40, 30, 10), width=8)
        d.arc([cx - r * 0.35, cy + r * 0.35, cx + r * 0.35, cy + r * 0.65], 200, 340, fill=(60, 20, 20), width=8)
        d.rounded_rectangle([cx - r * 0.9, cy - r * 0.55, cx + r * 0.2, cy - r * 0.05], radius=30, fill=mix(col, (180, 120, 0), 0.3))
    elif mood == "thinking":
        for s in (-1, 1):
            d.ellipse([cx + s * ex - er, ey - er, cx + s * ex + er, ey + er], fill=(30, 25, 10))
        d.line([cx - r * 0.25, cy + r * 0.5, cx + r * 0.3, cy + r * 0.42], fill=(60, 20, 20), width=8)
        d.ellipse([cx + r * 0.55, cy + r * 0.45, cx + r * 0.95, cy + r * 0.85], fill=mix(col, (180, 120, 0), 0.3))
    else:  # neutral, excited, celebrate, stop
        for s in (-1, 1):
            if blink: d.line([cx + s * ex - er, ey, cx + s * ex + er, ey], fill=(30, 25, 10), width=7)
            else: d.ellipse([cx + s * ex - er, ey - er * 1.1, cx + s * ex + er, ey + er * 1.1], fill=(30, 25, 10))
        if mood in ("excited", "celebrate"):
            d.chord([cx - r * 0.5, cy + r * 0.1, cx + r * 0.5, cy + r * 0.75], 0, 180, fill=(70, 20, 30))
            d.chord([cx - r * 0.3, cy + r * 0.45, cx + r * 0.3, cy + r * 0.75], 0, 180, fill=(240, 90, 100))
        elif mood == "stop":
            d.line([cx - r * 0.3, cy + r * 0.5, cx + r * 0.3, cy + r * 0.5], fill=(60, 20, 20), width=9)
        else:
            d.arc([cx - r * 0.4, cy + r * 0.15, cx + r * 0.4, cy + r * 0.6], 20, 160, fill=(60, 20, 20), width=8)
    if glasses:
        for s in (-1, 1):
            d.rounded_rectangle([cx + s * ex - er * 2, ey - er * 1.6, cx + s * ex + er * 2, ey + er * 1.6], radius=14, outline=(20, 20, 30), width=7)
        d.line([cx - ex + er * 2, ey, cx + ex - er * 2, ey], fill=(20, 20, 30), width=7)
    if mood == "stop":   # raised hand
        hx, hy = cx + r * 1.15, cy - r * 0.2
        d.rounded_rectangle([hx - 38, hy - 60, hx + 38, hy + 50], radius=22, fill=col, outline=(0, 0, 0), width=3)
    if mood == "celebrate":
        for j in range(10):
            a = j * 0.63 + t * 2; rr = r * 1.3 + 25 * math.sin(t * 4 + j)
            px, pyy = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.7 - r * 0.3
            d.rectangle([px - 7, pyy - 7, px + 7, pyy + 7], fill=[YEL, UPC, SKY, PURP, ORNG][j % 5])
    if cap:
        d.chord([cx - r * 0.95, cy - r * 1.05, cx + r * 0.95, cy - r * 0.15], 180, 360, fill=cap)
        d.rectangle([cx - r * 0.2, cy - r * 0.62, cx + r * 1.15, cy - r * 0.5], fill=cap)

def bubble(d, x, y, w, text, side, a):
    if a <= 0 or not text: return
    f = font(40); lines = text.split("\n"); h = 30 + 52 * len(lines)
    s = back(a); w2 = w * s; h2 = h * s
    bx0 = x - w2 / 2; by0 = y - h2
    col = mix(BG, WHITE, clamp(a * 3))
    d.rounded_rectangle([bx0, by0, bx0 + w2, by0 + h2], radius=28, fill=col)
    tx = x + (-60 if side == "l" else 60)
    d.polygon([(tx - 20, by0 + h2 - 2), (tx + 20, by0 + h2 - 2), (tx + (-40 if side == "l" else 40), by0 + h2 + 34)], fill=col)
    if s > 0.8:
        for j, ln in enumerate(lines):
            tw = d.textlength(ln, font=f); d.text((x - tw / 2, by0 + 16 + 52 * j), ln, font=f, fill=(15, 20, 35))

# ---------- caption ----------
TOK = re.compile(r"(\*[^*]+\*|\+[^+]+\+|![^!]+!|\S+)")
def caption(d, text, a, y=850):
    if not text: return
    toks = TOK.findall(text); f = font(62)
    parts = []
    for tk in toks:
        col = TXT
        if tk.startswith("*"): col = YEL; tk = tk[1:-1]
        elif tk.startswith("+"): col = UPC; tk = tk[1:-1]
        elif tk.startswith("!") and len(tk) > 2: col = DNC; tk = tk[1:-1]
        parts.append((tk.upper() if col != TXT else tk.upper(), col))
    lines, cur, cw = [], [], 0
    for p in parts:
        wdt = d.textlength(p[0], font=f) + 24
        if cur and cw + wdt > 960: lines.append(cur); cur, cw = [], 0
        cur.append(p); cw += wdt
    if cur: lines.append(cur)
    s = 0.85 + 0.15 * back(a)
    for j, ln in enumerate(lines):
        f2 = font(62 * s); tw = sum(d.textlength(p[0], font=f2) + 24 * s for p in ln) - 24 * s; x = (W - tw) / 2
        yy = y + j * 78 - (len(lines) - 1) * 39
        for p in ln:
            d.text((x + 4, yy + 5), p[0], font=f2, fill=(0, 0, 0))
            d.text((x, yy), p[0], font=f2, fill=mix(BG, p[1], clamp(a * 4)), stroke_width=3, stroke_fill=(0, 0, 0))
            x += d.textlength(p[0], font=f2) + 24 * s

def tick(d, x, y, sz, ok, a):
    if a <= 0: return
    s = back(a) * sz
    col = UPC if ok else DNC
    d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    if ok: d.line([x - s * 0.45, y, x - s * 0.1, y + s * 0.4, x + s * 0.5, y - s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)), joint="curve")
    else:
        d.line([x - s * 0.4, y - s * 0.4, x + s * 0.4, y + s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)))
        d.line([x - s * 0.4, y + s * 0.4, x + s * 0.4, y - s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)))

def dashed(d, x0, y, x1, col, w=5, on=18, off=12):
    x = x0
    while x < x1:
        d.line([x, y, min(x + on, x1), y], fill=col, width=w); x += on + off

# ---------- chart ----------
def reveal_count(t):
    """How many candles are visible at time t (scene 'reveal' targets, linear inside the scene)."""
    n = bi[S["sweep_t"]]  # until step 2, show up to the candle before the sweep
    n_prev = 0
    for sc in scenes:
        tgt = sc.get("reveal_to")
        if tgt is None: continue
        tgt_i = bi[tgt] + 1
        if t < sc["t0"]: break
        span = max(0.4, (sc["t1"] - sc["t0"]) * float(sc.get("reveal_frac", 0.4)))
        p = clamp((t - sc["t0"]) / span)
        n = int(n_prev + (tgt_i - n_prev) * p) if tgt_i > n_prev else tgt_i
        n_prev = tgt_i
    return max(1, n)

def draw_chart(d, t, sc_idx):
    d.rounded_rectangle([40, CY0 - 40, W - 40, CY1 + 40], radius=34, fill=PANEL)
    nvis = reveal_count(t)
    marks = set()
    for sc in scenes[: sc_idx + 1]: marks.update(sc.get("marks", []))
    set_view(nvis, marks, t); step = VIEW["step"]
    for k in range(6):
        yy = CY0 + (CY1 - CY0) * k / 5; d.line([CX0, yy, CX1, yy], fill=GRIDC, width=2)
        p = VIEW["hi"] - (VIEW["hi"] - VIEW["lo"]) * k / 5
        if "rr" not in marks: d.text((CX1 - 100, yy - 30), f"{p:,.0f}", font=font(24, False), fill=MUTE)
    for i in range(nvis):
        b = bars[i]; x = bx(i); col = UPC if b["c"] >= b["o"] else DNC
        d.line([x, py(b["h"]), x, py(b["l"])], fill=col, width=max(2, int(step * 0.12)))
        y0, y1 = sorted((py(b["o"]), py(b["c"])))
        d.rectangle([x - step * 0.36, y0, x + step * 0.36, max(y1, y0 + 2)], fill=col)
    def since(m):
        for sc in scenes:
            if m in sc.get("marks", []): return t - sc["t0"]
        return 0
    sw = bi[S["sweep_t"]]
    if "liq" in marks:
        a = ease(since("liq") / 0.6); lv = py(S["liq_price"]); x0 = bx(bi[S["liq_t"]]) - 10
        d.line([x0, lv, x0 + (CX1 - 110 - x0) * a, lv], fill=PURP, width=6)
        if a > 0.5:
            lab = "LIQUIDITY"; f = font(30); lx = max(x0 + 260, CX1 - 330); d.rounded_rectangle([lx, lv - 58, lx + 20 + d.textlength(lab, font=f), lv - 12], radius=12, fill=PURP)
            d.text((lx + 10, lv - 55), lab, font=f, fill=WHITE)
        cue("liq", "whoosh", t - since("liq"))
    if "sweep" in marks:
        a = since("sweep"); x = bx(sw); y = py(bars[sw]["h"])
        r = 46; ang = 360 * ease(a / 0.7)
        if ang > 2: d.arc([x - r, y - r, x + r, y + r], -90, -90 + ang, fill=YEL, width=7)
        if a > 0.6:
            f = font(32); d.text((x - 30, y - r - 48), "SWEEP", font=f, fill=YEL, stroke_width=3, stroke_fill=(0, 0, 0))
        cue("sweep", "pop", t - a)
    if "mss" in marks:
        a = ease(since("mss") / 0.6); lv = py(S["mss_price"]); x0 = bx(bi[S["mss_from_t"]]) - 10; x1 = x0 + (bx(bi[S["mss_t"]]) + 120 - x0) * a
        dashed(d, x0, lv, x1, SKY)
        if a > 0.6:
            f = font(30); d.text((x1 + 10, lv - 18), "MSS", font=f, fill=SKY, stroke_width=3, stroke_fill=(0, 0, 0))
        cue("mss", "hit", t - since("mss"))
    if "fvg" in marks:
        a = ease(since("fvg") / 0.5); fi = bi[S["fvg_t"]]
        y0, y1 = py(S["fvg_hi"]), py(S["fvg_lo"])
        if y1 - y0 < 16: m = (y0 + y1) / 2; y0, y1 = m - 8, m + 8
        x0 = bx(fi - 1); x1 = x0 + (CX1 - 110 - x0) * a
        d.rectangle([x0, y0, x1, y1], fill=mix(PANEL, ORNG, 0.55), outline=ORNG, width=3)
        if a > 0.5:
            f = font(30); d.text((x0 + 14, y1 + 6), "FVG = ENTRY ZONE", font=f, fill=ORNG, stroke_width=3, stroke_fill=(0, 0, 0))
        cue("fvg", "pop", t - since("fvg"))
    if "rr" in marks:
        a = since("rr"); e = S["entry"]; st = S["stop"]; risk = abs(st - e); dirn = -1 if S["side"] == "bear" else 1
        x0 = bx(bi[S["entry_t"]]); x1 = CX1 - 110
        ye, ys = py(e), py(st)
        d.rectangle([x0, min(ye, ys), x1, max(ye, ys)], fill=mix(PANEL, DNC, 0.35 * ease(a / 0.4)))
        f = font(28); d.text((x1 - 90, min(ye, ys) + 6), "STOP", font=f, fill=DNC)
        nR = S["rr_max"]
        for k in range(1, nR + 1):
            p = e + dirn * risk * k; yk = py(p)
            # reached when a revealed candle touches it
            hit_i = next((i for i in range(bi[S["entry_t"]], NB) if (bars[i]["l"] <= p if dirn < 0 else bars[i]["h"] >= p)), None)
            visible = hit_i is not None and hit_i < reveal_count(t)
            appear = clamp((a - 0.3 * k) / 0.3)
            if appear <= 0: continue
            dashed(d, x0, yk, x0 + (x1 - x0) * ease(appear), mix(PANEL, UPC if visible else MUTE, 0.9), w=3, on=8, off=8)
            d.text((x1 + 6, yk - 16), f"1:{k}", font=font(28), fill=UPC if visible else MUTE)
            if visible:
                key = f"r{k}"
                if key not in HIT_AT: HIT_AT[key] = t; cue(key, "ding" if k < nR else "boom", t)
                tick(d, x1 - 24, yk, 20, True, clamp((t - HIT_AT[key]) / 0.25))
        sh = S.get("stop_hit_t")   # honest "miss" days: the stop is hit after the targets shown
        if sh and sh in bi and bi[sh] < reveal_count(t):
            if "stop" not in HIT_AT: HIT_AT["stop"] = t; cue("stop", "boom", t)
            ka = clamp((t - HIT_AT["stop"]) / 0.25)
            tick(d, x1 - 24, ys, 24, False, ka)
            if ka > 0.5:
                f = font(34); lab = "STOP HIT"; lx = x0 + 12
                d.text((lx, ys - 48 if dirn < 0 else ys + 8), lab, font=f, fill=DNC, stroke_width=3, stroke_fill=(0, 0, 0))
        if a < 0.05: cue("rr", "whoosh", t)

def product_card(d, a):
    if a <= 0: return
    y0 = CY0 - 40 + (1 - ease(a)) * 300
    d.rounded_rectangle([40, y0, W - 40, y0 + 760], radius=40, fill=mix(PANEL, (22, 36, 66), 1), outline=SKY, width=5)
    # book icon
    bx0, by0 = 120, y0 + 70
    d.rounded_rectangle([bx0, by0, bx0 + 150, by0 + 190], radius=16, fill=SKY)
    d.rectangle([bx0 + 18, by0 + 14, bx0 + 30, by0 + 176], fill=(8, 80, 130))
    d.line([bx0 + 50, by0 + 60, bx0 + 130, by0 + 60], fill=WHITE, width=8); d.line([bx0 + 50, by0 + 90, bx0 + 120, by0 + 90], fill=WHITE, width=8)
    d.text((310, y0 + 70), "MOVE FINDER", font=font(72), fill=WHITE)
    d.text((310, y0 + 160), "1 saal ki Gold research", font=font(44, False), fill=TXT)
    d.text((120, y0 + 320), "1,979", font=font(120), fill=YEL)
    d.text((120, y0 + 460), "bade moves, chart pe marked", font=font(46, False), fill=TXT)
    pf = font(46); pt = "₹199 · Link in bio"; pw = d.textlength(pt, font=pf)
    d.rounded_rectangle([120, y0 + 550, 120 + pw + 90, y0 + 650], radius=50, fill=UPC)
    d.text((165, y0 + 566), pt, font=pf, fill=(5, 30, 20))
    d.text((120, y0 + 675), "Research, not a signal", font=font(36, False), fill=MUTE)

# ---------- frame ----------
def frame(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    k = max(i for i, sc in enumerate(scenes) if sc["t0"] <= t); sc = scenes[k]; lt = t - sc["t0"]
    if lt < 0.05: cue(f"s{k}", sc.get("sfx", "whoosh"), t)
    # title bar
    d.rectangle([0, 0, W, 150], fill=(5, 9, 18))
    tf = font(54); title = spec["title"]; tw = d.textlength(title, font=tf)
    d.text(((W - tw) / 2, 44), title, font=tf, fill=YEL)
    # characters
    moods = sc.get("moods", ["neutral", "neutral"])
    face(d, 300, 450, 150, (255, 205, 60), moods[0], t)
    face(d, 780, 450, 150, (120, 200, 255), moods[1], t + 1.3, glasses=True, cap=(20, 60, 120))
    d.text((300 - d.textlength("BEGINNER", font=font(32)) / 2, 640), "BEGINNER", font=font(32), fill=MUTE)
    d.text((780 - d.textlength("MENTOR", font=font(32)) / 2, 640), "MENTOR", font=font(32), fill=MUTE)
    for bb in sc.get("bubbles", []):
        a = clamp((lt - bb.get("at", 0)) / 0.3)
        bubble(d, 300 if bb["who"] == "b" else 780, 285, 470, bb["text"], "l" if bb["who"] == "b" else "r", a)
    # caption chunks
    chunks = sc.get("caption", [])
    if chunks:
        span = (sc["t1"] - sc["t0"]) / len(chunks); j = min(len(chunks) - 1, int(lt / span))
        caption(d, chunks[j], (lt - j * span) / 0.25)
    # chart or product card
    if sc.get("product"):
        product_card(d, lt / 0.5)
        cue("prod", "boom", sc["t0"])
    else:
        draw_chart(d, t, k)
    # bottom label
    lab = spec["chart"]["label"]; f = font(28, False); tw = d.textlength(lab, font=f)
    d.text(((W - tw) / 2, 1800), lab, font=f, fill=MUTE)
    d.text(((W - d.textlength("@sngchartlab", font=font(30))) / 2, 1846), "@sngchartlab", font=font(30), fill=SKY)
    return im

def main():
    out = os.environ.get("OUT", "."); name = os.environ.get("OUTNAME", "v2.mp4")
    os.makedirs(out, exist_ok=True)
    silent = os.path.join(out, "_silent.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-profile:v", "high", silent], stdin=subprocess.PIPE)
    nf = int(DUR * FPS)
    for i in range(nf):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    wav = os.path.join(out, "_mix.wav")
    sfx_mix.build(voice, sorted(CUES, key=lambda c: c[1]), DUR, wav, music=os.environ.get("NO_MUSIC") != "1")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", os.path.join(out, name)], check=True)
    os.remove(silent); os.remove(wav)
    if voice.endswith("_voice_fast.wav"): os.remove(voice)
    print("wrote", os.path.join(out, name), "cues", len(CUES))

if __name__ == "__main__":
    if os.environ.get("PREVIEW"):
        for tt in [float(x) for x in os.environ["PREVIEW"].split(",")]:
            frame(tt).save(os.path.join(os.environ.get("OUT", "."), f"preview_{tt:05.1f}.png"))
    else:
        main()
