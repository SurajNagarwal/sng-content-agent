#!/usr/bin/env python3
"""Subset Plus Jakarta Sans and print it as base64 for an ElevenLabs text node.

The sandbox has no internet and no Plus Jakarta Sans, so the font travels as a
text input (font_bold / font_regular, optionally font_italic). Subsetting to
ASCII plus a few symbols keeps each one about 12-14 KB of base64.

Usage:
  python3 encode_fonts.py ../assets/fonts/PlusJakartaSans-ExtraBold.ttf > bold.b64
  python3 encode_fonts.py ../assets/fonts/PlusJakartaSans-Medium.ttf    > regular.b64
Needs fontTools (pip install fonttools).
"""
import base64, io, sys
from fontTools import subset
from fontTools.ttLib import TTFont

CHARS = "".join(chr(c) for c in range(32, 127)) + "·–—−≠→←₹•‘’“”…×"
opts = subset.Options()
opts.drop_tables += ["GPOS", "GSUB", "GDEF", "STAT"]
opts.layout_features = []
f = TTFont(sys.argv[1])
s = subset.Subsetter(opts); s.populate(text=CHARS); s.subset(f)
buf = io.BytesIO(); f.save(buf)
sys.stdout.write(base64.b64encode(buf.getvalue()).decode())
