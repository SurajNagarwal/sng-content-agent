#!/usr/bin/env python3
"""SNG Chart Labs look v4, "Trading Class" (owner's reference Reel, 26 Dec 2026): mentor + student dialogue
on a cream editorial page, a real chart inside a card, and a checklist that ticks step by step.

Layout (1080x1920, one continuous canvas, no hard cuts):
  * header: double rule, "TRADING CLASS" / "<kicker>" small caps, serif title with a red accent part,
    N step tabs (bar + checkbox) that fill as each check passes (green tick) or fails (red cross)
  * card: numbered step badge + italic serif step title, the REAL chart (hollow up / filled down candles on
    paper), editorial marks: dashed liquidity line, red sweep wick + italic "sweep", blue MSS line,
    green hatched FVG, entry / stop / 1:N box, rubber stamps ("ABHI NAHI"), sticky notes ("Abhi sell?"),
    red italic margin notes ("ye kya?"); footnote = the compliance label
  * below the card: MENTOR (navy M) left, STUDENT (maroon S) right; the active speaker is filled and has a
    live voice meter; the caption between them is karaoke: spoken words dark, upcoming grey, *key* underlined
  * "Sirf education ke liye · investment advice nahi" under the speakers
  * summary scene: "Aapki checklist" rows tick one by one (SAVE ribbon); product scene adds the Move Finder
    coupon box ("LINK IN BIO") at the bottom of the card
No emoji anywhere (owner, 20 Dec 2026).

Env (same as reel_v3): SPEC_FILE, BARS_FILE, VOICE, WORDS_FILE, OUT, OUTNAME, FONT_DIR, TEMPO, PREVIEW, NO_MUSIC.
Spec additions over v3: title_accent, kicker, checks[{name, sub, icon}], per scene: who ("M"/"S"), step, card,
check [i, "ok"|"fail"|"skip"], stamp, note, ask, summary, product. Caption markup: *word* = key word (underlined).
"""
import csv, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sfx_mix

W, H, FPS = 1080, 1920, 30
PAPER = (240, 234, 223); CARD = (251, 248, 241); INK = (30, 28, 26); GREY = (165, 160, 152); LINE = (226, 220, 208)
RED = (176, 38, 46); GRN = (28, 120, 88); NAVY = (32, 52, 92); BLUE = (44, 76, 160); MAROON = (140, 32, 64)
GOLD = (186, 146, 40); SOFT = (120, 114, 106); NOTE = (250, 226, 120); WHITE = (255, 255, 255)

FD = os.environ.get("FONT_DIR", "")
FONTS = {"b": "PlusJakartaSans-ExtraBold.ttf", "r": "PlusJakartaSans-Medium.ttf", "s": "PlayfairDisplay-ExtraBold.ttf",
         "ss": "PlayfairDisplay-SemiBold.ttf", "i": "PlayfairDisplay-Italic.ttf", "bi": "PlayfairDisplay-BoldItalic.ttf"}
for v in FONTS.values():
    if not os.path.exists(os.path.join(FD, v)): raise SystemExit(f"reel_v4: font missing: {v}")
_fc = {}
def font(sz, kind="b"):
    k = (max(6, int(sz)), kind)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FD, FONTS[kind]), k[0])
    return _fc[k]

def clamp(t): return max(0.0, min(1.0, t))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t):
    if t <= 0: return 0.0
    t = min(1.0, t); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
def mix(a, b, t): t = clamp(t); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

spec = json.load(open(os.environ["SPEC_FILE"], encoding="utf-8"))
scenes = spec["scenes"]; CHECKS = spec.get("checks", [])
bars = []
for r in csv.DictReader(open(os.environ["BARS_FILE"])):
    bars.append({"t": r["utc"], "o": float(r["open"]), "h": float(r["high"]), "l": float(r["low"]), "c": float(r["close"])})
win = spec["chart"]["window"]; idx = {b["t"]: i for i, b in enumerate(bars)}
bars = bars[idx[win[0]]: idx[win[1]] + 1]; bi = {b["t"]: i for i, b in enumerate(bars)}; NB = len(bars)

# ---------- voice, tempo, timing ----------
voice = os.environ.get("VOICE", "")
TEMPO = float(os.environ.get("TEMPO", spec.get("tempo", 1.0)))
OUTD = os.environ.get("OUT", "."); os.makedirs(OUTD, exist_ok=True)
if voice and abs(TEMPO - 1.0) > 0.01:
    fast = os.path.join(OUTD, "_voice_fast.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-filter:a", f"atempo={TEMPO}", "-ar", "48000", fast], check=True)
    voice = fast
def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())
VD = dur_of(voice); DUR = VD + float(spec.get("tail", 1.5))

# voice level per frame (drives the speaker meter)
_pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", voice, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
_x = np.frombuffer(_pcm, np.int16).astype(np.float32) / 32768.0
_hop = 16000 // FPS
LEVEL = np.array([np.sqrt(np.mean(_x[i:i + _hop] ** 2)) if i < len(_x) else 0 for i in range(0, int(DUR * 16000) + _hop, _hop)])
LEVEL = np.clip(LEVEL / (np.percentile(LEVEL[LEVEL > 0], 95) if (LEVEL > 0).any() else 1), 0, 1)
def level(t): i = int(t * FPS); return float(LEVEL[i]) if 0 <= i < len(LEVEL) else 0.0

words = []
wf = os.environ.get("WORDS_FILE")
if wf and os.path.exists(wf):
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("words"), list):
                for w in o["words"]:
                    if isinstance(w, dict) and w.get("type", "word") == "word" and w.get("start") is not None:
                        words.append((str(w.get("text") or w.get("word")).strip(), float(w["start"]) / TEMPO, float(w.get("end", w["start"])) / TEMPO))
                return
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(json.load(open(wf, encoding="utf-8")))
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
        for w, st, _ in words:
            if any(norm(w).startswith(a) for a in alts if a):
                seen += 1
                if seen == need and st > starts[-1] + 0.3: t = st - 0.12; break
    if t is None:
        tot = sum(len(x.get("say", "")) for x in scenes) or 1
        t = VD * sum(len(x.get("say", "")) for x in scenes[:k]) / tot
        near = [p for p in PAUSES if abs(p - t) <= 1.6 and p > starts[-1] + 0.8]
        if near: t = min(near, key=lambda p: abs(p - t)) - 0.05
    starts.append(max(t, starts[-1] + 0.8))
for k, sc in enumerate(scenes):
    sc["t0"] = starts[k]; sc["t1"] = starts[k + 1] if k + 1 < len(scenes) else DUR
    # end of speech inside the scene (karaoke runs over the spoken part only)
    sp = [e for _, s_, e in words if sc["t0"] <= s_ < sc["t1"]]
    sc["te"] = min(sc["t1"], max(sp) + 0.05) if sp else sc["t0"] + (sc["t1"] - sc["t0"]) * 0.92
print("scene starts:", [round(s, 2) for s in starts], "dur", round(DUR, 2), flush=True)

CUES = []; _cued = set(); HIT_AT = {}
def cue(key, name, t):
    if key not in _cued: _cued.add(key); CUES.append((name, round(max(0, t), 3)))

class SafeDraw:
    def __init__(self, d): self._d = d
    def __getattr__(self, k): return getattr(self._d, k)
    def rectangle(self, xy, **kw):
        x0, y0, x1, y1 = xy; return self._d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)
    def rounded_rectangle(self, xy, **kw):
        x0, y0, x1, y1 = xy; return self._d.rounded_rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)

# ---------- state over time ----------
def scene_at(t): return max(i for i, sc in enumerate(scenes) if sc["t0"] <= t)
def check_state(t):
    """Per check: None (open), ("ok"|"fail"|"skip", since_seconds)."""
    st = [None] * len(CHECKS)
    for sc in scenes:
        if sc["t0"] > t: break
        for c in ([sc["check"]] if sc.get("check") and not isinstance(sc["check"][0], list) else sc.get("check") or []):
            delay = float(c[2]) if len(c) > 2 else 0.6
            if t >= sc["t0"] + delay: st[c[0]] = (c[1], t - sc["t0"] - delay)
    return st
def current_step(t):
    s = 0
    for sc in scenes:
        if sc["t0"] > t: break
        if "step" in sc: s = sc["step"]
    return s
def current_card(t):
    c = spec.get("first_card", "Chart dekho"); n = None
    for sc in scenes:
        if sc["t0"] > t: break
        if "card" in sc: c = sc["card"]; n = sc.get("step")
    return c, n

# ---------- header ----------
MX0, MX1 = 72, 1008
def tick_box(d, x, y, s, state, a=1.0, outline=INK):
    """Checkbox with its top-left at (x, y), size s."""
    if state in ("ok", "fail") and a > 0:
        col = GRN if state == "ok" else RED
        d.rounded_rectangle([x, y, x + s, y + s], radius=int(s * 0.18), fill=col)
        k = back(a)
        if state == "ok":
            pts = [(x + s * 0.22, y + s * 0.52), (x + s * 0.42, y + s * 0.72), (x + s * 0.8, y + s * 0.3)]
            seg = pts[:2] if k < 0.5 else pts
            if k < 0.5: seg = [pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * k * 2, pts[0][1] + (pts[1][1] - pts[0][1]) * k * 2)]
            elif k < 1: seg = [pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * (k - 0.5) * 2, pts[1][1] + (pts[2][1] - pts[1][1]) * (k - 0.5) * 2)]
            d.line(seg, fill=WHITE, width=max(3, int(s * 0.14)), joint="curve")
        else:
            m = s * 0.26 * min(1, k * 1.2)
            cx, cy = x + s / 2, y + s / 2
            d.line([cx - m, cy - m, cx + m, cy + m], fill=WHITE, width=max(3, int(s * 0.14)))
            d.line([cx - m, cy + m, cx + m, cy - m], fill=WHITE, width=max(3, int(s * 0.14)))
    else:
        d.rounded_rectangle([x, y, x + s, y + s], radius=int(s * 0.18), outline=outline, width=3, fill=None)

def header(d, t):
    d.line([MX0, 214, MX1, 214], fill=INK, width=3); d.line([MX0, 222, MX1, 222], fill=INK, width=1)
    f = font(25); ls = 6
    def spaced(x, y, s, anchor="l"):
        tw = sum(d.textlength(ch, font=f) + ls for ch in s) - ls
        if anchor == "r": x -= tw
        for ch in s: d.text((x, y), ch, font=f, fill=SOFT); x += d.textlength(ch, font=f) + ls
    spaced(MX0, 234, "TRADING CLASS"); spaced(MX1, 234, spec.get("kicker", "SMC SETUP").upper(), "r")
    # title: plain part + red accent part
    tf = font(64, "s"); a_txt = spec.get("title_accent", ""); p_txt = spec["title"]
    tw = d.textlength(p_txt, font=tf) + (d.textlength(" " + a_txt, font=tf) if a_txt else 0)
    if tw > MX1 - MX0: tf = font(64 * (MX1 - MX0) / tw, "s"); tw = d.textlength(p_txt, font=tf) + (d.textlength(" " + a_txt, font=tf) if a_txt else 0)
    x = (W - tw) / 2; d.text((x, 262), p_txt, font=tf, fill=INK)
    if a_txt: d.text((x + d.textlength(p_txt + " ", font=tf), 262), a_txt, font=tf, fill=RED)
    # step tabs
    n = max(1, len(CHECKS)); gap = 14; bw = (MX1 - MX0 - gap * (n - 1)) / n
    st = check_state(t); cur = current_step(t)
    for i, c in enumerate(CHECKS):
        x0 = MX0 + i * (bw + gap)
        s_ = st[i]
        col = {"ok": GRN, "fail": RED, "skip": GREY}.get(s_[0] if s_ else None, INK if i == cur else LINE)
        fill_a = ease(s_[1] / 0.4) if s_ else 1.0
        d.rectangle([x0, 352, x0 + bw, 358], fill=LINE)
        d.rectangle([x0, 352, x0 + bw * fill_a, 358], fill=col if (s_ or i == cur) else LINE)
        lf = font(28, "b" if (s_ or i == cur) else "r"); name = c["name"]
        lw = 34 + 10 + d.textlength(name, font=lf); lx = x0 + (bw - lw) / 2
        tick_box(d, lx, 376, 32, s_[0] if s_ else None, clamp(s_[1] / 0.35) if s_ else 0, INK if i == cur or s_ else GREY)
        d.text((lx + 44, 375), name, font=lf, fill=INK if (s_ or i == cur) else GREY)

# ---------- card + chart ----------
CX0, CY0, CX1, CY1 = 48, 430, 1032, 1258           # card on the frame
GX0, GX1, GY0, GY1 = 92, 866, 560, 1150             # candle area
S = spec.get("setup", {}); BULL = S.get("side", "bull") == "bull"; DIRN = 1 if BULL else -1
VIEW = {}
def view_target(nvis, marks):
    ps = [b["l"] for b in bars[:nvis]] + [b["h"] for b in bars[:nvis]]
    if "liq" in marks: ps.append(S["liq_price"])
    if "mss" in marks: ps.append(S["mss_price"])
    if "fvg" in marks: ps += [S["fvg_lo"], S["fvg_hi"]]
    if "rr" in marks:
        risk = abs(S["stop"] - S["entry"]); ps += [S["stop"], S["entry"] + DIRN * risk * S["rr_max"]]
    lo, hi = min(ps), max(ps); rng = max(hi - lo, abs(hi) * 0.004)
    return lo - rng * 0.14, hi + rng * 0.14, (GX1 - GX0) / max(nvis + 3, 22)
def set_view(nvis, marks, t):
    lo, hi, st = view_target(nvis, marks)
    if not VIEW or abs(t - VIEW.get("t", -9) - 1 / FPS) > 1e-3: VIEW.update(lo=lo, hi=hi, step=st)
    else:
        k = 0.10; VIEW["lo"] += (lo - VIEW["lo"]) * k; VIEW["hi"] += (hi - VIEW["hi"]) * k; VIEW["step"] += (st - VIEW["step"]) * k
    VIEW["t"] = t
def py(p): return GY1 - (p - VIEW["lo"]) / (VIEW["hi"] - VIEW["lo"]) * (GY1 - GY0)
def bx(i): return GX0 + VIEW["step"] * (i + 0.5)

def reveal_count(t):
    n = bi[S["sweep_t"]] if "sweep_t" in S else NB; n_prev = n
    for sc in scenes:
        tgt = sc.get("reveal_to")
        if tgt is None: continue
        if t < sc["t0"]: break
        tgt_i = bi[tgt] + 1; span = max(0.4, (sc["t1"] - sc["t0"]) * float(sc.get("reveal_frac", 0.5)))
        p = clamp((t - sc["t0"]) / span)
        n = int(n_prev + (tgt_i - n_prev) * p) if tgt_i > n_prev else tgt_i
        n_prev = tgt_i
    return max(1, min(NB, n))

def since(m, t):
    for sc in scenes:
        if m in sc.get("marks", []): return t - sc["t0"]
    return -1

def dashed(d, x0, y, x1, col, w=3, on=12, off=9):
    x = x0
    while x < x1: d.line([x, y, min(x + on, x1), y], fill=col, width=w); x += on + off
def vdashed(d, x, y0, y1, col, w=2, on=10, off=8):
    y = y0
    while y < y1: d.line([x, y, x, min(y + on, y1)], fill=col, width=w); y += on + off
def tag(d, x, y, text, bg, fg=WHITE, sz=24, anchor="l"):
    f = font(sz); tw = d.textlength(text, font=f)
    if anchor == "r": x -= tw + 22
    if anchor == "c": x -= (tw + 22) / 2
    d.rounded_rectangle([x, y, x + tw + 22, y + sz + 14], radius=5, fill=bg); d.text((x + 11, y + 5), text, font=f, fill=fg)
def hatch(d, x0, y0, x1, y1, col, a=1.0):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    d.rectangle([x0, y0, x1, y1], fill=col + (int(46 * a),), outline=col + (int(200 * a),), width=2)
    k = x0 - (y1 - y0)
    while k < x1:
        a0x, a0y = max(x0, k), y1 - (max(x0, k) - k); b0x = min(x1, k + (y1 - y0)); b0y = y1 - (b0x - k)
        if a0y >= y0 - 1: d.line([a0x, a0y, b0x, b0y], fill=col + (int(110 * a),), width=2)
        k += 16
def italic_note(d, x, y, text, col=RED, sz=40, a=1.0):
    if a <= 0: return
    d.text((x, y), text, font=font(sz, "i"), fill=col)

def stamp(im, cx, cy, text, a, col=RED, ang=-8):
    if a <= 0: return
    f = font(54, "b"); tmp = Image.new("RGBA", (1, 1)); td = ImageDraw.Draw(tmp)
    tw = td.textlength(text, font=f); pw, ph = int(tw + 70), 104
    lay = Image.new("RGBA", (pw + 20, ph + 20), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([10, 10, pw + 10, ph + 10], radius=10, outline=col + (235,), width=6, fill=(255, 255, 255, 150))
    ld.rounded_rectangle([20, 20, pw, ph], radius=6, outline=col + (160,), width=2)
    ld.text((10 + 35, 10 + 20), text, font=f, fill=col + (240,))
    s = 1.6 - 0.6 * ease(a / 0.25)
    lay = lay.resize((max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.BILINEAR).rotate(ang, expand=True, resample=Image.BICUBIC)
    if a < 0.25: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a / 0.25)))
    im.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)

def sticky(im, cx, cy, text, a, ang=6):
    if a <= 0: return
    f = font(40, "i"); tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1))); tw = tmp.textlength(text, font=f)
    pw, ph = int(tw + 60), 96
    lay = Image.new("RGBA", (pw + 24, ph + 24), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rectangle([16, 16, pw + 16, ph + 16], fill=(0, 0, 0, 40))
    ld.rectangle([8, 8, pw + 8, ph + 8], fill=NOTE + (255,))
    ld.rectangle([pw / 2 - 30 + 8, 0, pw / 2 + 30 + 8, 18], fill=(255, 255, 255, 170))
    ld.text((38, 30), text, font=f, fill=INK)
    lay = lay.rotate(ang + 4 * (1 - ease(a / 0.3)), expand=True, resample=Image.BICUBIC)
    oy = (1 - ease(a / 0.3)) * -40
    im.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2 + oy)), lay)

def draw_chart(im, d, t):
    nvis = reveal_count(t); marks = set()
    for sc in scenes:
        if sc["t0"] <= t: marks.update(sc.get("marks", []))
    set_view(nvis, marks, t); step = VIEW["step"]
    for k in range(1, 6):
        yy = GY0 - 20 + (GY1 - GY0 + 40) * k / 6; d.line([CX0 + 28, yy, CX1 - 28, yy], fill=(236, 231, 220), width=2)
    # zones under the candles
    if "mss" in marks and S.get("mss_window"):     # the N-candle window the MSS must happen in
        a = ease(since("mss", t) / 0.6); fi = bi[S["sweep_t"]]; li = min(NB - 1, fi + int(S["mss_window"]))
        if a > 0:
            x0 = bx(fi) + step * 0.5; x1 = min(GX1 + 40, x0 + (bx(li) - bx(fi)) * a)
            d.rectangle([x0, GY0 - 10, x1, GY1 + 10], fill=(44, 76, 160, 16))
            vdashed(d, x1, GY0 - 10, GY1 + 10, BLUE + (150,))
            if a > 0.8: d.text((x0 + 10, GY1 - 24), f"{S['mss_window']} candles", font=font(26, "i"), fill=BLUE)
    if "fvg" in marks:
        a = ease(since("fvg", t) / 0.5); fi = bi[S["fvg_t"]]; x0 = bx(fi - 1); x1 = x0 + (GX1 - x0) * a
        y0, y1 = py(S["fvg_hi"]), py(S["fvg_lo"])
        if abs(y1 - y0) < 16: m = (y0 + y1) / 2; y0, y1 = m - 8, m + 8
        hatch(d, x0, y0, x1, y1, GRN, a); cue("fvg", "pop", t - since("fvg", t))
    if "rr" in marks:
        a = ease(since("rr", t) / 0.5); e, st_ = S["entry"], S["stop"]; risk = abs(st_ - e); tg = e + DIRN * risk * S["rr_max"]
        x0 = bx(bi[S["entry_t"]]) - step * 0.5; x1 = x0 + (GX1 + 40 - x0) * a
        d.rectangle([x0, py(e), x1, py(tg)], fill=GRN + (34,)); d.rectangle([x0, py(e), x1, py(st_)], fill=RED + (34,))
        d.line([x0, py(e), x1, py(e)], fill=INK, width=3)
        if a < 0.05: cue("rr", "whoosh", t)
    # candles: hollow up, filled down (classic print style)
    sw = bi.get(S.get("sweep_t"), -1)
    for i in range(nvis):
        b = bars[i]; x = bx(i); up = b["c"] >= b["o"]; wcol = INK
        hw = max(2, step * 0.3)
        y0, y1 = sorted((py(b["o"]), py(b["c"]))); y1 = max(y1, y0 + 2)
        if i == sw and "sweep" in marks:
            wick_y = py(b["l"]) if BULL else py(b["h"]); body_y = y1 if BULL else y0
            d.line([x, py(b["h"]), x, py(b["l"])], fill=INK, width=2)
            d.line([x, body_y, x, wick_y], fill=RED, width=max(5, int(step * 0.18)))
        else:
            d.line([x, py(b["h"]), x, py(b["l"])], fill=wcol, width=2)
        if up: d.rectangle([x - hw, y0, x + hw, y1], fill=CARD, outline=INK, width=2)
        else: d.rectangle([x - hw, y0, x + hw, y1], fill=INK)
    # marks over the candles
    if "liq" in marks:
        a = ease(since("liq", t) / 0.6); lv = py(S["liq_price"]); x0 = max(GX0 - 20, bx(bi.get(S["liq_t"], 0)) - step)
        dashed(d, x0, lv, x0 + (GX1 - x0) * a, INK, 3); cue("liq", "tick", t - since("liq", t))
        if a > 0.6:
            f = font(22); lab = spec["chart"].get("liq_label", "LIQUIDITY").upper()
            d.text((x0 + 4, lv + (10 if BULL else -36)), lab, font=f, fill=INK)
            pl = f"{S['liq_price']:,.0f}" if S["liq_price"] > 1000 else f"{S['liq_price']:,.4g}"
            d.text((GX1 + 14, lv - 15), pl, font=font(24, "r"), fill=SOFT)
    if "sweep" in marks and nvis > sw >= 0:
        if "sweep_vis" not in HIT_AT: HIT_AT["sweep_vis"] = t; cue("sweep", "pop", t)
        a = t - HIT_AT["sweep_vis"]; b = bars[sw]; x = bx(sw); y = py(b["l"] if BULL else b["h"])
        if a > 0.2:
            ty = y + (40 if BULL else -78); tx = x + 30
            d.line([x + 6, y + (8 if BULL else -8), tx + 4, ty + (20 if BULL else 44)], fill=RED, width=3)
            italic_note(d, tx, ty, "sweep", RED, 44)
    if "mss" in marks:
        a = ease(since("mss", t) / 0.6); lv = py(S["mss_price"]); x0 = bx(bi[S["mss_from_t"]])
        x1 = x0 + (min(GX1 + 40, bx(bi.get(S.get("mss_t"), NB - 1)) + 30) - x0) * a
        ok = S.get("mss_ok", True)
        if ok: d.line([x0, lv, x1, lv], fill=BLUE, width=4)
        else: dashed(d, x0, lv, x1, BLUE, 4, 14, 10)
        d.ellipse([x0 - 7, lv - 7, x0 + 7, lv + 7], fill=BLUE)
        if a > 0.6:
            tag(d, x0 + 18, (lv - 44) if BULL else (lv + 12), "MSS" if ok else "MSS?", BLUE)
            d.text((GX1 + 14, lv - 15), f"{S['mss_price']:,.0f}" if S["mss_price"] > 1000 else f"{S['mss_price']:,.4g}", font=font(24, "r"), fill=BLUE)
        cue("mss", "hit", t - since("mss", t))
    if "mss_fail" in marks:
        a = since("mss_fail", t)
        if a > 0.3:
            lv = py(S["mss_price"]); italic_note(d, bx(bi[S["mss_from_t"]]) + 120, lv + (14 if not BULL else -64), "nahi toota", RED, 40)
    if "fvg" in marks and since("fvg", t) > 0.4:
        fi = bi[S["fvg_t"]]; y0, y1 = sorted((py(S["fvg_hi"]), py(S["fvg_lo"])))
        tag(d, GX1 - 10, (y1 + 8) if BULL else (y0 - 46), "FVG", GRN, anchor="r")
    if "rr" in marks:
        a = since("rr", t); e, st_ = S["entry"], S["stop"]; risk = abs(st_ - e); nR = S["rr_max"]
        x1 = GX1 + 40
        if a > 0.3:
            tag(d, x1, py(e) - 18, "ENTRY", INK, sz=22, anchor="r")
            tag(d, x1, py(st_) + (4 if BULL else -40), "STOP", RED, sz=22, anchor="r")
        for k in range(1, nR + 1):
            p = e + DIRN * risk * k; yk = py(p)
            hit_i = next((i for i in range(bi[S["entry_t"]], NB) if (bars[i]["h"] >= p if BULL else bars[i]["l"] <= p)), None)
            stop_i = bi.get(S.get("stop_hit_t"), 10 ** 9)
            vis = hit_i is not None and hit_i < nvis and hit_i < stop_i
            if clamp((a - 0.25 * k) / 0.3) <= 0: continue
            dashed(d, bx(bi[S["entry_t"]]) - step * 0.5, yk, x1, GRN if vis else GREY, 2)
            d.text((x1 - 70, yk - 32), f"1:{k}", font=font(24), fill=GRN if vis else GREY)
            if vis and f"r{k}" not in HIT_AT: HIT_AT[f"r{k}"] = t; cue(f"r{k}", "ding", t)
        sh = S.get("stop_hit_t")
        if sh and sh in bi and bi[sh] < nvis:
            if "stop" not in HIT_AT: HIT_AT["stop"] = t; cue("stop", "stamp", t)
            if t - HIT_AT["stop"] > 0.15:
                italic_note(d, bx(bi[S["entry_t"]]) - 250, py(st_) - 30, "stop hit", RED, 46)
        if S.get("show_ratio") and a > 0.5:
            d.text((CX0 + 40, 545), f"1 : {nR}", font=font(84, "s"), fill=INK)
            d.text((CX0 + 44, 640), "RISK : TARGET", font=font(22), fill=SOFT)
    return nvis

def card(im, d, t):
    k = scene_at(t); sc = scenes[k]
    d.rounded_rectangle([CX0 + 6, CY0 + 8, CX1 + 6, CY1 + 8], radius=16, fill=(226, 219, 205))
    d.rounded_rectangle([CX0, CY0, CX1, CY1], radius=16, fill=CARD, outline=INK, width=3)
    title, num = current_card(t)
    summ = any(s.get("summary") or s.get("product") for s in scenes[: k + 1])
    if summ: title, num = spec.get("summary_title", "Aapki checklist"), None
    # badge + italic title (fades on change)
    tchange = max([s["t0"] for s in scenes[: k + 1] if "card" in s or s.get("summary")] + [0])
    a = ease((t - tchange) / 0.35)
    bxc, byc = CX0 + 50, CY0 + 44
    d.ellipse([bxc - 22, byc - 22, bxc + 22, byc + 22], fill=INK)
    if num is None: d.line([bxc - 9, byc, bxc - 2, byc + 8, bxc + 10, byc - 8], fill=WHITE, width=4, joint="curve")
    else:
        nf = font(28, "s"); s_ = str(num + 1); d.text((bxc - d.textlength(s_, font=nf) / 2, byc - 21), s_, font=nf, fill=WHITE)
    d.text((bxc + 40 - 16 * (1 - a), CY0 + 12), title, font=font(46, "i"), fill=mix(CARD, INK, a))
    d.line([CX0 + 28, CY0 + 92, CX1 - 28, CY0 + 92], fill=LINE, width=2)
    if summ: summary(im, d, t)
    else: draw_chart(im, d, t)
    d.text((CX0 + 26, CY1 - 42), spec["chart"]["label"], font=font(22, "r"), fill=SOFT)
    # stickers on top of the chart
    for j, s in enumerate(scenes[: k + 1]):
        if s is not sc and not s.get("keep"): continue
        la = t - s["t0"] - float(s.get("sticker_delay", 0.25))
        if s.get("stamp"):
            stamp(im, *s.get("stamp_at", (540, 760)), s["stamp"], la, RED if s.get("stamp_col", "red") == "red" else GRN, s.get("stamp_ang", -8))
            if la > 0: cue(f"st{j}", "stamp", s["t0"] + float(s.get("sticker_delay", 0.25)))
        if s.get("note"):
            sticky(im, *s.get("note_at", (800, 700)), s["note"], la)
            if la > 0: cue(f"nt{j}", "pop", s["t0"] + float(s.get("sticker_delay", 0.25)))
        if s.get("ask") and la > 0:
            italic_note(d, *s.get("ask_at", (700, 900)), s["ask"], RED, 48)

ICON = {}
def icon(d, kind, x, y, a=1.0):
    """Small line icons for the checklist rows (x, y = top-left of a 70x44 box)."""
    c = INK
    if kind == "liq":
        dashed(d, x, y + 14, x + 70, c, 2, 6, 5)
        for j, (hh, up) in enumerate([(22, False), (16, True), (20, False)]):
            xx = x + 12 + j * 22; d.line([xx, y + 14, xx, y + 14 + hh + 6], fill=c, width=2)
            d.rectangle([xx - 5, y + 18, xx + 5, y + 14 + hh], fill=CARD if up else c, outline=c, width=2)
    elif kind == "sweep":
        dashed(d, x, y + 18, x + 70, c, 2, 6, 5)
        for j in range(2):
            xx = x + 14 + j * 20; d.rectangle([xx - 5, y + 4, xx + 5, y + 16], fill=c)
        xx = x + 56; d.line([xx, y + 8, xx, y + 42], fill=RED, width=4); d.rectangle([xx - 5, y + 6, xx + 5, y + 16], fill=CARD, outline=c, width=2)
    elif kind == "mss":
        d.line([x, y + 18, x + 70, y + 18], fill=BLUE, width=3)
        for j, (t0, t1, up) in enumerate([(24, 40, False), (14, 30, True), (2, 24, True)]):
            xx = x + 14 + j * 22; d.rectangle([xx - 5, y + t0, xx + 5, y + t1], fill=CARD if up else c, outline=c, width=2)
    elif kind == "fvg":
        hatch(d, x + 4, y + 14, x + 66, y + 28, GRN)
        d.rectangle([x + 8, y + 26, x + 18, y + 40], fill=CARD, outline=c, width=2); d.rectangle([x + 52, y + 2, x + 62, y + 16], fill=CARD, outline=c, width=2)
    elif kind == "rr":
        d.rectangle([x + 6, y + 2, x + 64, y + 22], fill=GRN + (60,)); d.rectangle([x + 6, y + 22, x + 64, y + 40], fill=RED + (60,))
        d.line([x + 6, y + 22, x + 64, y + 22], fill=c, width=2)
    elif kind.startswith("txt:"):     # a short glyph, e.g. "txt:$" or "txt:₹" (search-led explainers)
        g = kind[4:]; gf = font(40, "s"); gw = d.textlength(g, font=gf)
        d.rounded_rectangle([x + 4, y - 2, x + 66, y + 46], radius=10, outline=c, width=2)
        d.text((x + 35 - gw / 2, y - 2), g, font=gf, fill=c)
    elif kind == "fib":
        d.rectangle([x + 2, y + 20, x + 68, y + 32], fill=GOLD + (80,)); d.line([x + 6, y + 40, x + 34, y + 4, x + 64, y + 40], fill=c, width=2)

NUMCOL = [RED, BLUE, GRN, GOLD, MAROON, NAVY]
def summary(im, d, t):
    k0 = next(i for i, s in enumerate(scenes) if s.get("summary") or s.get("product")); t0 = scenes[k0]["t0"]
    prod = next((s for s in scenes if s.get("product")), None); pa = (t - prod["t0"]) if prod and t >= prod["t0"] else -1
    n = len(CHECKS); top = CY0 + 112; rh = min(118, (CY1 - CY0 - 330) / max(1, n)) if pa >= 0 else min(130, (CY1 - CY0 - 180) / max(1, n))
    st = check_state(t)
    for i, c in enumerate(CHECKS):
        a = ease((t - t0 - 0.15 * i) / 0.4)
        if a <= 0: continue
        y = top + i * rh + (1 - a) * 20
        d.text((CX0 + 50, y + 8), str(i + 1), font=font(64, "s"), fill=NUMCOL[i % len(NUMCOL)])
        d.text((CX0 + 128, y + 4), c["name"], font=font(46, "s"), fill=INK)
        if c.get("sub"): d.text((CX0 + 130, y + 60), c["sub"], font=font(30, "i"), fill=SOFT)
        icon(d, c.get("icon", "liq"), CX1 - 230, y + 18)
        # rows tick one after another in the summary (final state from the story)
        fin = st[i][0] if st[i] else None
        ta = t - t0 - 0.6 - 0.5 * i
        tick_box(d, CX1 - 108, y + 18, 50, fin if ta > 0 else None, clamp(ta / 0.35), INK)
        if ta > 0 and ta < 0.1: cue(f"sum{i}", "tick" if fin == "ok" else "hit", t)
        if i < n - 1: d.line([CX0 + 40, y + rh - 6, CX1 - 40, y + rh - 6], fill=LINE, width=2)
    # verdict line under the rows
    vd = spec.get("verdict")
    if vd and t - t0 > 0.6 + 0.5 * n:
        va = ease((t - t0 - 0.6 - 0.5 * n) / 0.3); y = top + n * rh + 6
        if pa < 0:
            col = RED if vd.get("tone", "red") == "red" else GRN
            vf = font(40, "s"); vt = vd["text"]; tw = d.textlength(vt, font=vf)
            d.text(((CX0 + CX1 - tw) / 2, y + (1 - va) * 14), vt, font=vf, fill=mix(CARD, col, va))
    # SAVE ribbon
    ra = ease((t - t0 - 0.4) / 0.4)
    if ra > 0:
        rx = CX1 - 170; rhh = 110 * ra
        d.polygon([(rx, CY0 - 2), (rx + 92, CY0 - 2), (rx + 92, CY0 + rhh), (rx + 46, CY0 + rhh - 22), (rx, CY0 + rhh)], fill=RED)
        if ra > 0.8: d.text((rx + 14, CY0 + 30), "SAVE", font=font(26), fill=WHITE)
    # product coupon (Move Finder, exact wording from business/products.md)
    if pa >= 0:
        a = ease(pa / 0.45); P = spec.get("product", {})
        y0 = CY1 - 236 + (1 - a) * 60; x0, x1 = CX0 + 34, CX1 - 34
        d.rectangle([x0, y0, x1, y0 + 160], fill=(244, 234, 206))
        for xx in range(int(x0), int(x1), 22): d.line([xx, y0, min(xx + 12, x1), y0], fill=INK, width=3); d.line([xx, y0 + 160, min(xx + 12, x1), y0 + 160], fill=INK, width=3)
        for yy in range(int(y0), int(y0 + 160), 22): d.line([x0, yy, x0, min(yy + 12, y0 + 160)], fill=INK, width=3); d.line([x1, yy, x1, min(yy + 12, y0 + 160)], fill=INK, width=3)
        f = font(24); ls = 5; x = x0 + 30
        for ch in P.get("kicker", "LINK IN BIO"): d.text((x, y0 + 20), ch, font=f, fill=SOFT); x += d.textlength(ch, font=f) + ls
        d.text((x0 + 28, y0 + 52), P.get("name", "MOVE FINDER"), font=font(68, "s"), fill=INK)
        r1 = P.get("line1", "1 saal ki Gold research"); r2 = P.get("line2", "Research, not a signal")
        d.text((x1 - 30 - d.textlength(r1, font=font(32, "i")), y0 + 22), r1, font=font(32, "i"), fill=INK)
        d.text((x1 - 30 - d.textlength(r2, font=font(28, "i")), y0 + 112), r2, font=font(28, "i"), fill=SOFT)
        pf = font(42); pt = P.get("price", "₹199"); pw_ = d.textlength(pt, font=pf)
        d.rounded_rectangle([x1 - 30 - pw_ - 28, y0 + 70, x1 - 30, y0 + 118], radius=8, fill=GRN)
        d.text((x1 - 30 - pw_ - 14, y0 + 70), pt, font=pf, fill=WHITE)
        cue("prod", "boom", prod["t0"])

# ---------- speakers + karaoke caption ----------
AY = 1404
def avatar(d, cx, who, active, t):
    col = NAVY if who == "M" else MAROON; r = 58
    lab = "MENTOR" if who == "M" else "STUDENT"
    if active:
        lv = level(t)
        d.ellipse([cx - r - 12, AY - r - 12, cx + r + 12, AY + r + 12], outline=mix(PAPER, col, 0.35), width=6)
        d.ellipse([cx - r - 4, AY - r - 4, cx + r + 4, AY + r + 4], outline=INK, width=3)
        d.ellipse([cx - r, AY - r, cx + r, AY + r], fill=col)
        lf = font(64, "s"); d.text((cx - d.textlength(who, font=lf) / 2, AY - 44), who, font=lf, fill=WHITE)
        for j in range(7):   # voice meter above the active speaker
            hh = 8 + 26 * lv * (0.55 + 0.45 * math.sin(t * 17 + j * 1.7) ** 2)
            xx = cx - 42 + j * 14; d.rounded_rectangle([xx, AY - r - 30 - hh, xx + 7, AY - r - 30], radius=3, fill=INK)
    else:
        d.ellipse([cx - r + 8, AY - r + 8, cx + r - 8, AY + r - 8], fill=CARD, outline=GREY, width=3)
        lf = font(54, "s"); d.text((cx - d.textlength(who, font=lf) / 2, AY - 38), who, font=lf, fill=GREY)
    f = font(24); ls = 5; tw = sum(d.textlength(ch, font=f) + ls for ch in lab) - ls; x = cx - tw / 2
    for ch in lab: d.text((x, AY + r + 26), ch, font=f, fill=INK if active else GREY); x += d.textlength(ch, font=f) + ls

TOK = re.compile(r"(\*[^*]+\*|\S+)")
def caption(d, t):
    k = scene_at(t); sc = scenes[k]; chunks = sc.get("caption", [])
    if not chunks: return
    who = sc.get("who", "M"); acc = NAVY if who == "M" else MAROON
    t0, te = sc["t0"], sc["te"]
    toks_all = [TOK.findall(c) for c in chunks]
    lens = [sum(len(x.strip("*")) for x in tk) for tk in toks_all]; tot = sum(lens) or 1
    # which chunk, and how far through it
    span = te - t0; acc_t = t0; j = len(chunks) - 1; p = 1.0
    for i, L in enumerate(lens):
        d_ = span * L / tot
        if t < acc_t + d_: j = i; p = clamp((t - acc_t) / max(0.05, d_)); break
        acc_t += d_
    toks = toks_all[j]; f = font(50); fk = font(50)
    parts = [(x[1:-1], True) if x.startswith("*") and len(x) > 2 else (x, False) for x in toks]
    sp = d.textlength(" ", font=f)
    # wrap into at most 2 lines within 560 px
    lines, cur, cw = [], [], 0
    for wd, key in parts:
        ww = d.textlength(wd, font=fk if key else f)
        if cur and cw + ww > 560: lines.append(cur); cur, cw = [], 0
        cur.append((wd, key)); cw += ww + sp
    if cur: lines.append(cur)
    lines = lines[:2]
    nchars = sum(len(w) for ln in lines for w, _ in ln) or 1; lit = p * nchars * 1.08 if t < te else nchars + 1; seen = 0
    y = AY - (34 if len(lines) == 1 else 66)
    for ln in lines:
        lw = sum(d.textlength(w, font=fk if k_ else f) for w, k_ in ln) + sp * (len(ln) - 1); x = (W - lw) / 2
        for wd, key in ln:
            on = seen < lit; seen += len(wd)
            ww = d.textlength(wd, font=fk if key else f)
            colr = (acc if key else INK) if on else (178, 172, 163)
            d.text((x, y), wd, font=fk if key else f, fill=colr)
            if key and on: d.line([x, y + 64, x + ww, y + 64], fill=acc, width=5)
            x += ww + sp
        y += 66

# ---------- frame ----------
BGIMG = None
def background():
    global BGIMG
    if BGIMG is None:
        rng = np.random.default_rng(3); n = rng.normal(0, 3.2, (H, W, 1))
        base = np.array(PAPER, np.float32)[None, None, :] + n
        yy = np.linspace(-1, 1, H)[:, None, None]; xx = np.linspace(-1, 1, W)[None, :, None]
        base -= 10 * (xx ** 2 + yy ** 2) / 2
        BGIMG = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    return BGIMG.copy()

def hook(im, d, t):
    """spec["hook"] = {"lines": [big line, small line], "dur": 2.4}: a full-card panel with one giant line."""
    hk = spec.get("hook")
    if not hk or t >= float(hk.get("dur", 2.4)): return
    a = 1.0 - ease((t - float(hk.get("dur", 2.4)) + 0.35) / 0.35)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([CX0, CY0, CX1, CY1], radius=16, fill=PAPER + (int(250 * a),), outline=INK + (int(255 * a),), width=3)
    lines = hk["lines"]; y = (CY0 + CY1) / 2 - 150
    for i, ln in enumerate(lines):
        sz = 118 if i == 0 else 58; f = font(sz, "s")
        while ld.textlength(ln, font=f) > CX1 - CX0 - 80 and sz > 40: sz -= 4; f = font(sz, "s")
        col = RED if i == 0 else INK; pop = 1 + 0.08 * (1 - ease(t / 0.3)) if i == 0 else 1
        tw = ld.textlength(ln, font=f); ld.text(((W - tw) / 2, y), ln, font=f, fill=col + (int(255 * a),))
        y += sz * 1.35 + (30 if i == 0 else 0)
    im.paste(lay, (0, 0), lay)

def frame(t):
    im = background(); d = SafeDraw(ImageDraw.Draw(im, "RGBA"))
    k = scene_at(t); sc = scenes[k]
    if t - sc["t0"] < 0.05 and k > 0: cue(f"s{k}", sc.get("sfx", "tick"), sc["t0"])
    if k == 0: cue("s0", sc.get("sfx", "pop"), 0.05)
    header(d, t); card(im, d, t); hook(im, d, t)
    who = sc.get("who", "M"); speaking = t < sc["te"] + 0.25
    avatar(d, 150, "M", who == "M" and speaking, t); avatar(d, 930, "S", who == "S" and speaking, t)
    caption(d, t)
    f = font(25, "r"); s_ = spec.get("disclaimer", "Sirf education ke liye · investment advice nahi")
    d.text(((W - d.textlength(s_, font=f)) / 2, 1546), s_, font=f, fill=SOFT)
    f = font(26); h = "@sngchartlab"; d.text(((W - d.textlength(h, font=f)) / 2, 1590), h, font=f, fill=INK)
    return im

def main():
    name = os.environ.get("OUTNAME", "v4.mp4"); silent = os.path.join(OUTD, "_silent.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-profile:v", "high", silent], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    wav = os.path.join(OUTD, "_mix.wav")
    sfx_mix.build(voice, sorted(CUES, key=lambda c: c[1]), DUR, wav, music=os.environ.get("NO_MUSIC") != "1")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", os.path.join(OUTD, name)], check=True)
    os.remove(silent); os.remove(wav)
    if voice.endswith("_voice_fast.wav"): os.remove(voice)
    print("wrote", os.path.join(OUTD, name), "cues", len(CUES))

if __name__ == "__main__":
    if os.environ.get("PREVIEW"):
        for tt in [float(x) for x in os.environ["PREVIEW"].split(",")]:
            frame(tt).save(os.path.join(OUTD, f"preview_{tt:05.1f}.png"))
    else:
        main()
