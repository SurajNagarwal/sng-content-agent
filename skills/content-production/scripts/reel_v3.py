#!/usr/bin/env python3
"""SNG Chart Labs Format v2, look 3 (owner's 9 reference Reels, 20 Dec 2026): "Missed Move" chart study.

No emoji, no characters (owner, 20 Dec 2026). Faceless version of the reference layout:
  * dark frame; title bar at the top (condensed bold, one coloured key word) + "WATCH TILL THE END"
  * the chart is the hero: full-width light chart panel (like the references), candles revealed step by step,
    a punch-zoom on every new step
  * setup "no_fill": true = price never returned to the entry: faded position box + "NO ENTRY" label
  * hand-drawn marks: red circles on the liquidity touches and the sweep, blue liquidity zone, black MSS line,
    grey FVG box, red arrow at the entry, green/red position box with 1:1..1:N lines and ticks
  * big glowing captions under the chart (white, key word yellow / green / red)
  * "15 MIN TF" + @sngchartlab inside the chart panel; "Hypothetical study, not a signal" label at the bottom
  * last scene: Move Finder card + "LINK IN BIO"

Spec, bars and env are the same as reel_v2.py (SPEC_FILE, BARS_FILE, VOICE, WORDS_FILE, OUT, OUTNAME, FONT_DIR, TEMPO).
Caption markup: *word* yellow, +word+ green, !word! red.
"""
import csv, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sfx_mix

W, H, FPS = 1080, 1920, 30
BG = (11, 11, 13); PANEL = (247, 247, 249); GRIDC = (229, 231, 236); INK = (20, 22, 28); GREY = (118, 124, 136)
UPC = (8, 153, 129); DNC = (242, 54, 69); BLUE = (98, 120, 235); YEL = (255, 214, 0); GRN = (40, 220, 120)
RED = (255, 60, 60); WHITE = (255, 255, 255); SKY = (14, 165, 233); FVGC = (150, 150, 160)

FD = os.environ.get("FONT_DIR", "")
FB = os.path.join(FD, "PlusJakartaSans-ExtraBold.ttf"); FR = os.path.join(FD, "PlusJakartaSans-Medium.ttf")
FA = os.path.join(FD, "Anton-Regular.ttf")
for p in (FB, FR, FA):
    if not os.path.exists(p): raise SystemExit(f"reel_v3: font missing: {p}")
_fc = {}
def font(sz, kind="b"):
    k = (int(sz), kind)
    if k not in _fc: _fc[k] = ImageFont.truetype({"b": FB, "r": FR, "a": FA}[kind], k[0])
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
if voice and abs(TEMPO - 1.0) > 0.01:
    fast = os.path.join(os.environ.get("OUT", "."), "_voice_fast.wav")
    os.makedirs(os.path.dirname(fast) or ".", exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-filter:a", f"atempo={TEMPO}", "-ar", "48000", fast], check=True)
    voice = fast
def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())
VD = dur_of(voice); DUR = VD + float(spec.get("tail", 1.2))

# ---------- scene timing from transcript anchors (same as reel_v2) ----------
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
def norm(s): return re.sub(r"[^\w\u0900-\u097F]", "", s.lower())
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
    if t is None:
        tot = sum(len(x.get("say", "")) for x in scenes) or 1
        t = VD * sum(len(x.get("say", "")) for x in scenes[:k]) / tot
        near = [p for p in PAUSES if abs(p - t) <= 1.6 and p > starts[-1] + 1.0]
        if near: t = min(near, key=lambda p: abs(p - t)) - 0.05
    t = max(t, starts[-1] + 1.0)
    starts.append(t)
for k, sc in enumerate(scenes):
    sc["t0"] = starts[k]; sc["t1"] = starts[k + 1] if k + 1 < len(scenes) else DUR
print("scene starts:", [round(s, 2) for s in starts], "dur", round(DUR, 2), flush=True)

# ---------- chart geometry (panel-local coordinates) ----------
PY0, PY1 = 236, 1476                     # panel on the frame
PW, PH = W, PY1 - PY0
CX0, CX1, CY0, CY1 = 28, 950, 96, 1060    # candle area inside the panel
S = spec["setup"]
BULL = S["side"] == "bull"; DIRN = 1 if BULL else -1
VIEW = {}
def view_target(nvis, marks):
    ps = [b["l"] for b in bars[:nvis]] + [b["h"] for b in bars[:nvis]]
    if "liq" in marks: ps.append(S["liq_price"])
    if "fvg" in marks: ps += [S["fvg_lo"], S["fvg_hi"]]   # keep the FVG box inside the panel while its candles build up
    if "rr" in marks:
        risk = abs(S["stop"] - S["entry"])
        ps += [S["stop"], S["entry"] + DIRN * risk * S["rr_max"]]
    if nvis > bi[S["sweep_t"]]:   # the sweep wick is on screen: keep room for its circle, arrow and SWEEP label
        sb = bars[bi[S["sweep_t"]]]; ps.append(sb["l"] if BULL else sb["h"])
    lo, hi = min(ps), max(ps); rng = max(hi - lo, abs(hi) * 0.004)
    pad_lo = 0.30 if BULL else 0.10; pad_hi = 0.10 if BULL else 0.30
    return lo - rng * pad_lo, hi + rng * pad_hi, (CX1 - CX0 - 150) / max(nvis + 4, 18)
def set_view(nvis, marks, t):
    lo, hi, st = view_target(nvis, marks)
    if not VIEW or abs(t - VIEW.get("t", -9) - 1 / FPS) > 1e-3:
        VIEW.update(lo=lo, hi=hi, step=st)
    else:
        k = 0.12; VIEW["lo"] += (lo - VIEW["lo"]) * k; VIEW["hi"] += (hi - VIEW["hi"]) * k; VIEW["step"] += (st - VIEW["step"]) * k
    VIEW["t"] = t
def py(p): return CY1 - (p - VIEW["lo"]) / (VIEW["hi"] - VIEW["lo"]) * (CY1 - CY0)
def bx(i): return CX0 + 10 + VIEW["step"] * (i + 0.5)

CUES = []; _cued = set(); HIT_AT = {}
def cue(key, name, t):
    if key not in _cued: _cued.add(key); CUES.append((name, round(t, 3)))

# ---------- hand-drawn helpers ----------
def hand_ellipse(d, cx, cy, rx, ry, prog, col=DNC, w=6, seed=0):
    if prog <= 0: return
    n = 48; tot = 2 * math.pi * 1.08 * prog; a0 = -math.pi * 0.6 + seed
    pts = []
    for j in range(n + 1):
        a = a0 + tot * j / n
        wob = 1 + 0.06 * math.sin(3 * a + seed * 2) + 0.03 * math.sin(7 * a + seed)
        grow = 1 + 0.08 * (j / n)   # the pen drifts outwards, like a real hand circle
        pts.append((cx + math.cos(a) * rx * wob * grow, cy + math.sin(a) * ry * wob * grow))
    d.line(pts, fill=col, width=w, joint="curve")

def hand_arrow(d, x0, y0, x1, y1, prog, col=DNC, w=6):
    if prog <= 0: return
    xe, ye = x0 + (x1 - x0) * ease(prog), y0 + (y1 - y0) * ease(prog)
    mx, my = (x0 + xe) / 2 + (ye - y0) * 0.12, (y0 + ye) / 2 - (xe - x0) * 0.12
    pts = [((1 - s) ** 2 * x0 + 2 * s * (1 - s) * mx + s * s * xe, (1 - s) ** 2 * y0 + 2 * s * (1 - s) * my + s * s * ye) for s in [j / 16 for j in range(17)]]
    d.line(pts, fill=col, width=w, joint="curve")
    if prog > 0.85:
        ang = math.atan2(ye - pts[-3][1], xe - pts[-3][0]); L = 30
        for da in (2.6, -2.6):
            d.line([xe, ye, xe + L * math.cos(ang + da), ye + L * math.sin(ang + da)], fill=col, width=w)

def dashed(d, x0, y, x1, col, w=3, on=10, off=8):
    x = x0
    while x < x1:
        d.line([x, y, min(x + on, x1), y], fill=col, width=w); x += on + off

def tag(d, x, y, text, bg, fg=WHITE, sz=30, anchor="l"):
    f = font(sz); tw = d.textlength(text, font=f)
    if anchor == "r": x -= tw + 24
    d.rounded_rectangle([x, y, x + tw + 24, y + sz + 18], radius=8, fill=bg)
    d.text((x + 12, y + 6), text, font=f, fill=fg)

def label(d, x, y, text, f, col, pad=6):
    tw = d.textlength(text, font=f); bb = d.textbbox((x, y), text, font=f)
    d.rounded_rectangle([bb[0] - pad, bb[1] - pad, bb[2] + pad, bb[3] + pad], radius=6, fill=PANEL + (225,))
    d.text((x, y), text, font=f, fill=col)

def tick(d, x, y, sz, ok, a):
    if a <= 0: return
    s = back(a) * sz; col = UPC if ok else DNC
    d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    if ok: d.line([x - s * 0.45, y, x - s * 0.1, y + s * 0.4, x + s * 0.5, y - s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)), joint="curve")
    else:
        d.line([x - s * 0.4, y - s * 0.4, x + s * 0.4, y + s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)))
        d.line([x - s * 0.4, y + s * 0.4, x + s * 0.4, y - s * 0.4], fill=WHITE, width=max(2, int(s * 0.25)))

# ---------- chart ----------
def reveal_count(t):
    n = bi[S["sweep_t"]]; n_prev = 0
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

def liq_touches():
    """Bars before the sweep whose low (bull) / high (bear) sits on the liquidity level: the equal lows/highs."""
    lv = S["liq_price"]; tol = abs(lv) * float(S.get("liq_tol", 0.00025)); out = []
    for i in range(bi[S["liq_t"]] - 12 if bi[S["liq_t"]] > 12 else 0, bi[S["sweep_t"]]):
        v = bars[i]["l"] if BULL else bars[i]["h"]
        if abs(v - lv) <= tol: out.append(i)
    return out or [bi[S["liq_t"]]]

class _SafeDraw:
    """ImageDraw wrapper: rectangles with swapped corners (a mark scrolled off one side) are drawn sorted."""
    def __init__(self, d): self._d = d
    def __getattr__(self, k): return getattr(self._d, k)
    def rectangle(self, xy, **kw):
        x0, y0, x1, y1 = xy; return self._d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)
    def rounded_rectangle(self, xy, **kw):
        x0, y0, x1, y1 = xy; return self._d.rounded_rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)

def draw_chart(t, sc_idx):
    im = Image.new("RGB", (PW, PH), PANEL); d = _SafeDraw(ImageDraw.Draw(im, "RGBA"))
    nvis = reveal_count(t)
    marks = set()
    for sc in scenes[: sc_idx + 1]: marks.update(sc.get("marks", []))
    set_view(nvis, marks, t); step = VIEW["step"]
    # header like a chart app's symbol line (our own, no platform branding)
    d.text((28, 26), spec["chart"].get("symbol", ""), font=font(30), fill=INK)
    for k in range(7):
        yy = CY0 + (CY1 - CY0) * k / 6; d.line([0, yy, PW, yy], fill=GRIDC, width=2)
        p = VIEW["hi"] - (VIEW["hi"] - VIEW["lo"]) * k / 6
        d.text((CX1 + 20, yy - 16), f"{p:,.1f}" if p < 10000 else f"{p:,.0f}", font=font(24, "r"), fill=GREY)
    for k in range(1, 6):
        xx = CX0 + (CX1 - CX0) * k / 6; d.line([xx, 70, xx, CY1 + 20], fill=GRIDC, width=2)
    def since(m):
        for sc in scenes:
            if m in sc.get("marks", []): return t - sc["t0"]
        return 0
    # zones go under the candles
    if "liq" in marks:
        a = ease(since("liq") / 0.6); lv = py(S["liq_price"]); x0 = bx(liq_touches()[0]) - 20
        x1 = x0 + (CX1 - 40 - x0) * a
        d.rectangle([x0, lv - 12, x1, lv + 12], fill=BLUE + (95,))
        cue("liq", "whoosh", t - since("liq"))
    if "fvg" in marks:
        a = ease(since("fvg") / 0.5); fi = bi[S["fvg_t"]]
        y0, y1 = py(S["fvg_hi"]), py(S["fvg_lo"])
        if y1 - y0 < 18: m = (y0 + y1) / 2; y0, y1 = m - 9, m + 9
        x0 = bx(fi - 1); x1 = x0 + (CX1 - 40 - x0) * a
        d.rectangle([x0, y0, x1, y1], fill=FVGC + (110,), outline=FVGC + (255,), width=2)
        cue("fvg", "pop", t - since("fvg"))
    if "rr" in marks:
        a = ease(since("rr") / 0.5); e = S["entry"]; st = S["stop"]; risk = abs(st - e)
        x0 = bx(bi[S["entry_t"]]) - step * 0.5; x1 = x0 + (CX1 - 20 - x0) * a
        tg = e + DIRN * risk * S["rr_max"]
        nf = bool(S.get("no_fill"))   # the price never came back to the entry: a faded "what-if" box
        d.rectangle([x0, min(py(e), py(tg)), x1, max(py(e), py(tg))], fill=UPC + (28 if nf else 60,))
        d.rectangle([x0, min(py(e), py(st)), x1, max(py(e), py(st))], fill=DNC + (32 if nf else 70,))
    for i in range(nvis):
        b = bars[i]; x = bx(i); col = UPC if b["c"] >= b["o"] else DNC
        d.line([x, py(b["h"]), x, py(b["l"])], fill=col, width=max(2, int(step * 0.12)))
        y0, y1 = sorted((py(b["o"]), py(b["c"])))
        d.rectangle([x - step * 0.36, y0, x + step * 0.36, max(y1, y0 + 2)], fill=col)
    sw = bi[S["sweep_t"]]
    if "liq" in marks:
        a = since("liq"); lv = py(S["liq_price"])
        for j, i in enumerate(liq_touches()):
            x = bx(i); yv = py(bars[i]["l"] if BULL else bars[i]["h"])
            hand_ellipse(d, x, yv, max(16, min(30, step * 0.9)), max(14, min(24, step * 0.9)), (a - 0.25 * j) / 0.45, DNC, 4, seed=j * 0.7)
        if a > 0.5:
            lab = spec["chart"].get("liq_label", "LIQUIDITY"); f = font(44, "a")
            tx = max(CX0 + 10, bx(liq_touches()[0]) - 10); ty = lv + (22 if BULL else -76)
            label(d, tx, ty, lab, f, BLUE)
    if "sweep" in marks and nvis > sw:   # mark the sweep only once its candle is on screen
        if "sweep_vis" not in HIT_AT: HIT_AT["sweep_vis"] = t
        a = t - HIT_AT["sweep_vis"]; x = bx(sw); y = py(bars[sw]["l"] if BULL else bars[sw]["h"])
        hand_ellipse(d, x, y, max(22, min(40, step * 1.2)), max(26, min(46, step * 1.5)), a / 0.6, DNC, 6, seed=1.3)
        hand_arrow(d, x + 150, y + (110 if BULL else -110), x + 46, y + (24 if BULL else -24), (a - 0.3) / 0.4)
        if a > 0.6:
            label(d, min(x + 120, PW - 190), y + (112 if BULL else -168), "SWEEP", font(56, "a"), DNC)
        cue("sweep", "pop", t - a)
    if "mss" in marks:
        a = ease(since("mss") / 0.6); lv = py(S["mss_price"]); x0 = bx(bi[S["mss_from_t"]]) - 6
        x1 = x0 + (bx(bi[S["mss_t"]]) + 40 - x0) * a
        d.line([x0, lv, x1, lv], fill=INK, width=4)
        if a > 0.6:
            f = font(30); tw = d.textlength("MSS", font=f)
            label(d, (x0 + x1) / 2 - tw / 2, lv - 44 if BULL else lv + 10, "MSS", f, INK)
        cue("mss", "hit", t - since("mss"))
    if "fvg" in marks and since("fvg") > 0.4:
        fi = bi[S["fvg_t"]]; y0, y1 = sorted((py(S["fvg_hi"]), py(S["fvg_lo"])))
        label(d, bx(fi - 1) + 8, y1 + 10 if BULL else y0 - 44, "FVG = ENTRY ZONE", font(28), INK)
        ei = bi[S["entry_t"]]; ex, ey = bx(ei), py(S["entry"])
        hand_arrow(d, ex + 170, ey + (120 if BULL else -120), ex + 18, ey + (14 if BULL else -14), (since("fvg") - 0.4) / 0.4)
    if "rr" in marks:
        a = since("rr"); e = S["entry"]; st = S["stop"]; risk = abs(st - e); nR = S["rr_max"]
        x0 = bx(bi[S["entry_t"]]) - step * 0.5; x1 = CX1 - 20
        if a > 0.3:
            tag(d, x1, py(st) + (6 if BULL else -52), "STOP", DNC, sz=26, anchor="r")
        for k in range(1, nR + 1):
            p = e + DIRN * risk * k; yk = py(p)
            hit_i = next((i for i in range(bi[S["entry_t"]], NB) if (bars[i]["h"] >= p if BULL else bars[i]["l"] <= p)), None)
            visible = hit_i is not None and hit_i < reveal_count(t)
            appear = clamp((a - 0.25 * k) / 0.3)
            if appear <= 0: continue
            dashed(d, x0, yk, x0 + (x1 - x0) * ease(appear), UPC if visible else GREY)
            d.text((x1 - 96, yk - 34), f"1:{k}", font=font(28), fill=UPC if visible else GREY)
            if visible:
                key = f"r{k}"
                if key not in HIT_AT: HIT_AT[key] = t; cue(key, "ding" if k < nR else "boom", t)
                tick(d, x1 - 22, yk - 18, 17, True, clamp((t - HIT_AT[key]) / 0.25))
        if S.get("no_fill") and a > 0.3:   # setup with no fill: say it on the chart, at the entry line
            label(d, x0 + 10, py(e) + (14 if BULL else -64), S.get("no_fill_label", "NO ENTRY"), font(44, "a"), DNC)
        sh = S.get("stop_hit_t")
        if sh and sh in bi and bi[sh] < reveal_count(t):
            if "stop" not in HIT_AT: HIT_AT["stop"] = t; cue("stop", "boom", t)
            ka = clamp((t - HIT_AT["stop"]) / 0.25)
            if ka > 0.5: d.text((x0 + 10, py(st) + (8 if BULL else -64)), "STOP HIT", font=font(56, "a"), fill=DNC)
        if a < 0.05: cue("rr", "whoosh", t)
    # bottom of the panel: timeframe tag + handle (as in the references)
    d.text((28, PH - 120), spec["chart"].get("tf_tag", "15 MIN TF"), font=font(72, "a"), fill=INK)
    f = font(38); hw = d.textlength("@sngchartlab", font=f); d.text((PW - 28 - hw, PH - 92), "@sngchartlab", font=f, fill=INK)
    return im

def product_panel(a):
    im = Image.new("RGB", (PW, PH), PANEL); d = ImageDraw.Draw(im)
    y = 90 + (1 - ease(a)) * 120
    d.text((70, y), "MOVE FINDER", font=font(150, "a"), fill=INK)
    d.text((74, y + 210), "1 saal ki Gold research", font=font(52), fill=GREY)
    d.text((70, y + 330), "1,979", font=font(230, "a"), fill=SKY)
    d.text((74, y + 620), "bade moves, chart pe marked", font=font(50), fill=INK)
    pf = font(64, "a"); pt = "₹199"; d.rounded_rectangle([70, y + 740, 70 + d.textlength(pt, font=pf) + 80, y + 850], radius=18, fill=UPC)
    d.text((110, y + 748), pt, font=pf, fill=WHITE)
    d.text((74, y + 890), "Research, not a signal", font=font(40, "r"), fill=GREY)
    return im

# ---------- text with glow ----------
TOK = re.compile(r"(\*[^*]+\*|\+[^+]+\+|![^!]+!|\S+)")
def parse(text):
    parts = []
    for tk in TOK.findall(text):
        col = WHITE
        if tk.startswith("*") and len(tk) > 2: col = YEL; tk = tk[1:-1]
        elif tk.startswith("+") and len(tk) > 2: col = GRN; tk = tk[1:-1]
        elif tk.startswith("!") and len(tk) > 2: col = RED; tk = tk[1:-1]
        parts.append((tk.upper(), col))
    return parts

def glow_text(im, lines, y_mid, size, a, maxw=1000, gap=18):
    """lines: list of [(word, colour)], centred at y_mid, with a soft coloured glow."""
    if a <= 0: return
    s = 0.88 + 0.12 * back(a); f = font(size * s, "a"); lh = size * s * 1.18
    lay = Image.new("RGBA", (W, int(lh * len(lines) + 80)), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    glow = Image.new("RGBA", lay.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for j, ln in enumerate(lines):
        tw = sum(ld.textlength(p[0], font=f) for p in ln) + gap * s * (len(ln) - 1); x = (W - tw) / 2; yy = 40 + j * lh
        for wd, col in ln:
            gc = col if col != WHITE else (255, 255, 255)
            gd.text((x, yy), wd, font=f, fill=gc + (int(200 * clamp(a * 3)),))
            ld.text((x, yy), wd, font=f, fill=col + (int(255 * clamp(a * 3)),), stroke_width=2, stroke_fill=(0, 0, 0, int(255 * clamp(a * 3))))
            x += ld.textlength(wd, font=f) + gap * s
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    top = int(y_mid - lay.size[1] / 2)
    im.paste(glow, (0, top), glow); im.paste(glow, (0, top), glow); im.paste(lay, (0, top), lay)

def wrap(d, parts, size, maxw=1000, gap=18):
    f = font(size, "a"); lines, cur, cw = [], [], 0
    for p in parts:
        wdt = d.textlength(p[0], font=f) + gap
        if cur and cw + wdt > maxw: lines.append(cur); cur, cw = [], 0
        cur.append(p); cw += wdt
    if cur: lines.append(cur)
    return lines

# ---------- frame ----------
def frame(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    k = max(i for i, sc in enumerate(scenes) if sc["t0"] <= t); sc = scenes[k]; lt = t - sc["t0"]
    if lt < 0.05: cue(f"s{k}", sc.get("sfx", "whoosh"), t)
    # title bar
    tparts = parse(spec["title"]); tl = wrap(d, tparts, 84, 1010, 16)
    for j, ln in enumerate(tl[:2]):
        f = font(84, "a"); tw = sum(d.textlength(p[0], font=f) for p in ln) + 16 * (len(ln) - 1); x = (W - tw) / 2
        for wd, col in ln:
            d.text((x, 22 + j * 92), wd, font=f, fill=col); x += d.textlength(wd, font=f) + 16
    sub = spec.get("subtitle", "WATCH TILL THE END"); f = font(30, "a"); sw_ = d.textlength(sub, font=f)
    d.text(((W - sw_) / 2, 22 + 92 * min(2, len(tl)) + 4), sub, font=f, fill=(190, 190, 196))
    # chart panel (punch zoom on every new scene)
    panel = product_panel(lt / 0.5) if sc.get("product") else draw_chart(t, k)
    if sc.get("product"): cue("prod", "boom", sc["t0"])
    z = 1 + 0.06 * (1 - ease(lt / 0.35)) if k > 0 else 1.0
    if z > 1.002:
        zw, zh = int(PW * z), int(PH * z); big = panel.resize((zw, zh), Image.BILINEAR)
        ox, oy = (zw - PW) // 2, (zh - PH) // 2; panel = big.crop((ox, oy, ox + PW, oy + PH))
    im.paste(panel, (0, PY0))
    # captions
    if sc.get("product"):
        glow_text(im, [[("LINK", WHITE), ("IN", WHITE), ("BIO", RED)]], 1610, 150, lt / 0.3)
        chunks = sc.get("caption", [])
        if chunks:
            span = (sc["t1"] - sc["t0"]) / len(chunks); j = min(len(chunks) - 1, int(lt / span))
            glow_text(im, wrap(d, parse(chunks[j]), 62, 1000), 1742, 62, (lt - j * span) / 0.25)
    else:
        chunks = sc.get("caption", [])
        if chunks:
            span = (sc["t1"] - sc["t0"]) / len(chunks); j = min(len(chunks) - 1, int(lt / span))
            glow_text(im, wrap(d, parse(chunks[j]), 104, 1000)[:2], 1660, 104, (lt - j * span) / 0.25)
    # bottom label (compliance)
    lab = spec["chart"]["label"]; f = font(27, "r"); tw = d.textlength(lab, font=f)
    d.text(((W - tw) / 2, H - 58), lab, font=f, fill=(150, 152, 160))
    return im

def main():
    out = os.environ.get("OUT", "."); name = os.environ.get("OUTNAME", "v3.mp4")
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
