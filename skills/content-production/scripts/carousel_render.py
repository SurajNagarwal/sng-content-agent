#!/usr/bin/env python3
"""SNG Chart Labs carousel renderer (brand: white + sky blue, Plus Jakarta Sans).

Slides are 1080x1350 PNG (4:5, Instagram/Facebook feed). Inputs (env vars):
  SPEC / SPEC_FILE   carousel spec JSON
  FONTS / FONTS_FILE JSON {"bold": b64ttf, "regular": b64ttf} (Plus Jakarta Sans), or FONT_DIR
  SLIDE              1-based slide number to render to $OUT/slide.png (sandbox: one file per node)
                     omit to render every slide to $OUT/slide_01.png ...
Spec: {"episode":"EP02","topic":"...","total":7,"slides":[{"type":"cover",...}, ...]}
Slide types: cover, point, steps, compare, formula, rule, cta.
Text marked *like this* gets the sunshine highlighter.
"""
import json, os, re, base64, base64, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
WHITE = (255, 255, 255); WASH = (232, 245, 255)
SKY = (14, 165, 233); SKY_D = (3, 105, 161); SKY_L = (186, 230, 253)
NAVY = (11, 31, 58); SUN = (255, 196, 0); UP = (16, 185, 129); DOWN = (239, 68, 68)
MUTED = (100, 116, 139); GRID = (236, 244, 252); SHADOW = (222, 234, 246); RULE = (203, 213, 225)

def read_text(env, envfile):
    p = os.environ.get(envfile)
    if p and os.path.exists(p): return open(p, encoding="utf-8").read()
    return os.environ.get(env, "")

def load_fonts():
    tmp = os.environ.get("TMP", "/tmp"); got = {}
    raw = read_text("FONTS", "FONTS_FILE")
    if raw.strip():
        for k, b in json.loads(raw).items():
            fp = os.path.join(tmp, f"pjs_{k}.ttf"); open(fp, "wb").write(base64.b64decode(b)); got[k] = fp
    for k, env in (("bold", "FONT_BOLD"), ("regular", "FONT_REGULAR")):
        p = os.environ.get(env + "_FILE"); v = open(p).read() if p and os.path.exists(p) else os.environ.get(env, "")
        if v.strip():
            fp = os.path.join(tmp, f"pjs_{k}.ttf"); open(fp, "wb").write(base64.b64decode("".join(v.split()))); got[k] = fp
    fd = os.environ.get("FONT_DIR")
    if fd and os.path.isdir(fd):
        for k, n in [("bold", "PlusJakartaSans-ExtraBold.ttf"), ("bold", "PlusJakartaSans-Bold.ttf"), ("regular", "PlusJakartaSans-Medium.ttf"), ("regular", "PlusJakartaSans-Regular.ttf")]:
            if k not in got and os.path.exists(os.path.join(fd, n)): got[k] = os.path.join(fd, n)
    def fb(bold):
        for n in (["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["NotoSans-Regular.ttf", "DejaVuSans.ttf"]):
            for root in ["/usr/share/fonts", "/usr/local/share/fonts"]:
                for dp, _, fs in os.walk(root):
                    if n in fs: return os.path.join(dp, n)
    return got.get("bold") or fb(True), got.get("regular") or fb(False)
FB, FR = load_fonts(); _fc = {}
def font(sz, bold=True):
    k = (int(sz), bold)
    if k not in _fc: _fc[k] = ImageFont.truetype(FB if bold else FR, k[0])
    return _fc[k]

spec = json.loads(read_text("SPEC", "SPEC_FILE"))
slides = spec["slides"]; TOTAL = len(slides)

def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle([int(v) for v in box], radius=int(r), fill=fill, outline=outline, width=int(width))
def card(d, box, r, fill=WHITE, outline=None, width=0):
    rrect(d, [box[0] + 2, box[1] + 12, box[2] - 2, box[3] + 12], r, fill=SHADOW)
    rrect(d, box, r, fill=fill, outline=outline, width=width)
def rich_len(d, t, f): return d.textlength(t.replace("*", ""), font=f) 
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
def rich(d, x, y, text, f, base=NAVY):
    for part in re.split(r"(\*[^*]+\*)", text):
        if not part: continue
        p = part.strip("*"); w = d.textlength(p, font=f)
        if part.startswith("*"):
            d.text((x, y), p, font=f, fill=NAVY if base == WHITE else SKY); uy = y + f.size * 1.16
            d.rectangle([x, uy, x + w, uy + max(4, int(f.size * 0.07))], fill=WHITE if base == WHITE else SKY); x += w
        else: d.text((x, y), p, font=f, fill=base); x += w
def para(d, text, x, y, size, maxw, base=NAVY, bold=True, center=False, lh=1.3):
    f = font(size, bold)
    for ln in rich_wrap(d, text, f, maxw):
        rich(d, (W - rich_len(d, ln, f)) / 2 if center else x, y, ln, f, base); y += size * lh
    return y
def pill(d, x, y, text, fill=SKY, fg=WHITE, size=28, center=False):
    f = font(size); w = d.textlength(text, font=f) + 44
    if center: x = (W - w) / 2
    rrect(d, [x, y, x + w, y + size * 1.9], size * 0.95, fill=fill); d.text((x + 22, y + size * 0.36), text, font=f, fill=fg)
    return w

def background():
    im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
    for x in range(0, W, 72): d.line([(x, 0), (x, H)], fill=GRID)
    for y in range(0, H, 72): d.line([(0, y), (W, y)], fill=GRID)
    fade = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(fade); fd.rectangle([0, 0, W, 170], fill=255); fd.rectangle([0, H - 150, W, H], fill=255)
    im = Image.composite(Image.new("RGB", (W, H), WHITE), im, fade.filter(ImageFilter.GaussianBlur(40)))
    return im

def chrome(d, i):
    t = f"{i:02d} / {TOTAL:02d}"; d.text((64, 58), t, font=font(26), fill=SKY_D)
    f2 = font(22); bm = spec.get("brand", os.environ.get("BRAND_NAME", "SNG Chart Labs")); bx = W - 64 - d.textlength(bm, font=f2)
    d.ellipse([bx - 22, 67, bx - 10, 79], fill=SKY); d.text((bx, 60), bm, font=f2, fill=MUTED)
    d.rectangle([64, 106, W - 64, 108], fill=RULE); d.rectangle([64, 105, 64 + (W - 128) * i / TOTAL, 109], fill=SKY)
    # progress dots
    gap = 26; x0 = (W - gap * (TOTAL - 1)) / 2
    for k in range(TOTAL):
        r = 7 if k + 1 == i else 5
        d.ellipse([x0 + k * gap - r, H - 70 - r, x0 + k * gap + r, H - 70 + r], fill=SKY if k + 1 == i else SKY_L)
    d.rectangle([0, H - 10, W, H], fill=SKY)
    if i < TOTAL: d.text((W - 190, H - 88), "Swipe  →", font=font(26), fill=SKY_D)

def s_cover(d, s):
    y = 250
    if s.get("kicker"): pill(d, 0, y, s["kicker"], center=True, size=30); y += 110
    y = para(d, s["title"], 80, y, s.get("size", 92), W - 160, center=True, lh=1.18)
    if s.get("sub"): y = para(d, s["sub"], 80, y + 30, 40, W - 200, MUTED, False, True)
    if s.get("tag"): pill(d, 0, y + 70, s["tag"], SUN, NAVY, 30, True)

def s_point(d, s):
    y = 170
    num = s.get("num")
    if num:
        d.ellipse([80, y, 170, y + 90], fill=SKY); f = font(48); n = str(num)
        d.text((125 - d.textlength(n, font=f) / 2, y + 12), n, font=f, fill=WHITE); y += 130
    y = para(d, s["title"], 80, y, s.get("size", 70), W - 160, lh=1.15) + 30
    card(d, [70, y, W - 70, y + s.get("card_h", 520)], 36, outline=SKY_L, width=3)
    yy = y + 50
    for b in s.get("bullets", []):
        d.ellipse([110, yy + 16, 134, yy + 40], fill=SKY)
        yy = para(d, b, 160, yy, 40, W - 300, NAVY, False) + 26
    if s.get("example"):
        rrect(d, [100, yy + 10, W - 100, yy + 10 + 46 + 40 * len(rich_wrap(d, s["example"], font(34, False), W - 280))], 24, fill=WASH)
        para(d, s["example"], 130, yy + 30, 34, W - 280, SKY_D, False)
    if s.get("note"): para(d, s["note"], 80, H - 170, 26, W - 160, MUTED, False, True)

def s_steps(d, s):
    y = 170; y = para(d, s["title"], 80, y, s.get("size", 66), W - 160, center=True, lh=1.15) + 40
    items = s["items"][:4]; cw = (W - 200) / 2; ch = 400
    for k, it in enumerate(items):
        x = 70 + (k % 2) * (cw + 60); yy = y + (k // 2) * (ch + 40)
        hot = k == s.get("highlight", -1)
        card(d, [x, yy, x + cw, yy + ch], 32, fill=SKY if hot else WHITE, outline=None if hot else SKY_L, width=3)
        d.ellipse([x + 30, yy + 30, x + 100, yy + 100], fill=SUN); f = font(40)
        n = str(it.get("n", k + 1)); d.text((x + 65 - d.textlength(n, font=f) / 2, yy + 40), n, font=f, fill=NAVY)
        yh = para(d, it["head"], x + 30, yy + 130, 40, cw - 60, WHITE if hot else NAVY, True, lh=1.15)
        para(d, it.get("sub", ""), x + 30, yh + 10, 30, cw - 60, SKY_L if hot else MUTED, False)

def s_compare(d, s):
    y = 170; y = para(d, s["title"], 80, y, s.get("size", 66), W - 160, center=True, lh=1.15) + 40
    cw = (W - 200) / 2
    for k, c in enumerate(s["cards"][:2]):
        x = 70 + k * (cw + 60); win = c.get("win")
        card(d, [x, y, x + cw, y + 640], 36, fill=SKY if win else WHITE, outline=None if win else SKY_L, width=3)
        f = font(40); d.text((x + (cw - d.textlength(c["name"], font=f)) / 2, y + 50), c["name"], font=f, fill=WHITE if win else NAVY)
        f = font(110); d.text((x + (cw - d.textlength(c["value"], font=f)) / 2, y + 140), c["value"], font=f, fill=WHITE if win else MUTED)
        yy = y + 320
        for b in c.get("points", []):
            yy = para(d, b, x + 36, yy, 30, cw - 72, WHITE if win else NAVY, False) + 14
        if win: pill(d, x + cw / 2 - 80, y - 28, s.get("win_label", "BETTER"), SUN, NAVY, 26)
    if s.get("note"): para(d, s["note"], 80, y + 700, 30, W - 160, MUTED, False, True)

def s_formula(d, s):
    y = 170; y = para(d, s["title"], 80, y, s.get("size", 66), W - 160, center=True, lh=1.15) + 50
    card(d, [70, y, W - 70, y + 220], 36, fill=SKY)
    f = font(s.get("fsize", 56)); t = s["formula"]
    d.text(((W - d.textlength(t, font=f)) / 2, y + 110 - f.size * 0.62), t, font=f, fill=WHITE); y += 290
    for row in s.get("rows", []):
        card(d, [70, y, W - 70, y + 120], 28, outline=SKY_L, width=3)
        d.text((110, y + 38), row[0], font=font(36, False), fill=MUTED)
        f = font(40); d.text((W - 110 - d.textlength(row[1], font=f), y + 34), row[1], font=f, fill=SKY_D); y += 150
    if s.get("note"): para(d, s["note"], 80, y + 10, 28, W - 160, MUTED, False, True)

def s_rule(d, s):
    y = 300; f = font(s.get("size", 64)); lines = []
    for ln in s["lines"]: lines += rich_wrap(d, ln, f, W - 260) + [""]
    hgt = 160 + sum(f.size * 1.3 if l else 24 for l in lines[:-1])
    card(d, [70, y, W - 70, y + hgt], 44, fill=SKY)
    pill(d, 0, y - 32, "THE RULE", SUN, NAVY, 32, True); yy = y + 90
    for ln in lines[:-1]:
        if not ln: yy += 24; continue
        rich(d, (W - rich_len(d, ln, f)) / 2, yy, ln, f, WHITE); yy += f.size * 1.3

def s_cta(d, s):
    y = 230; pill(d, 0, y, s.get("kicker", "AAJ KA TAKEAWAY"), center=True, size=30); y += 120
    y = para(d, s["takeaway"], 80, y, 70, W - 160, center=True, lh=1.18) + 60
    for k, (icon, label) in enumerate([("SAVE", "Baad mein revise karne ke liye"), ("SHARE", "Us dost ko jo Forex seekh raha hai"), ("FOLLOW", s.get("next", "Roz ek naya lesson"))]):
        card(d, [120, y, W - 120, y + 120], 30, outline=SKY_L, width=3)
        pill(d, 150, y + 30, icon, SUN if k == 0 else SKY, NAVY if k == 0 else WHITE, 26)
        d.text((360, y + 40), label, font=font(32, False), fill=NAVY); y += 150
    para(d, spec.get("disclaimer", "Educational content only. Not investment advice. Forex trading in India only via RBI-authorised channels."), 80, H - 200, 24, W - 160, MUTED, False, True)

R = {"cover": s_cover, "point": s_point, "steps": s_steps, "compare": s_compare, "formula": s_formula, "rule": s_rule, "cta": s_cta}
BG = background()

def render(i):
    im = BG.copy(); d = ImageDraw.Draw(im)
    R[slides[i - 1]["type"]](d, slides[i - 1]); chrome(d, i)
    return im

def main():
    out = os.environ.get("OUT", "."); os.makedirs(out, exist_ok=True)
    one = os.environ.get("SLIDE")
    if one: render(int(one)).save(os.path.join(out, os.environ.get("OUTNAME", "slide.png")), optimize=True)
    else:
        for i in range(1, TOTAL + 1): render(i).save(os.path.join(out, f"slide_{i:02d}.png"), optimize=True)

if __name__ == "__main__":
    main()
