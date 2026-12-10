#!/usr/bin/env python3
"""Wrap a renderer as an ElevenLabs sandbox script (bash, <= 27 KB).

Usage:
  python3 build_sandbox.py reel_render.py     > sandbox_reel.sh
  python3 build_sandbox.py carousel_render.py > sandbox_carousel.sh

Strips the module docstring, comment lines and blank lines, checks the Python
still parses, and wraps it in a heredoc that the sandbox runs with python3.
The sandbox node passes each input port as an env var (KEY and KEY_FILE),
so the ports must be named: voice, scenes, words, font_bold, font_regular
(reel) or spec, font_bold, font_regular, slide (carousel).
"""
import ast, re, sys

src = open(sys.argv[1], encoding="utf-8").read()
src = src.split("\n", 1)[1] if src.startswith("#!") else src
src = re.sub(r'^\s*"""[\s\S]*?"""\n', "", src, count=1)
lines = [l for l in src.split("\n")
         if l.strip() and not l.strip().startswith("#") and not re.match(r'\s*"""[^"]*"""\s*$', l)]
body = "\n".join(lines)
ast.parse(body)
out = "set -euo pipefail\ncat > \"$TMP/r.py\" <<'SNGEOF'\n" + body + "\nSNGEOF\npython3 \"$TMP/r.py\"\n"
if len(out.encode()) > 27 * 1024:
    sys.exit(f"sandbox script is {len(out.encode())} bytes; the limit is 27 KB")
sys.stdout.write(out)
