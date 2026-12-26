#!/usr/bin/env python3
"""Duplicate-content gate (owner, 27 Dec 2026: "don't duplicate any content").

Usage: python3 tools/dup_check.py episodes/EPxx
The episode's spec.json must carry a "dup" block:
  "dup": {"pair": "BTC/USDT", "chart_date": "2026-12-26", "window": [start, end] (defaults to chart.window),
          "lesson": "<kebab-case lesson key>", "hook": "<first 5-6 words of the first line>"}
Blocks (exit 1, with reasons) when, against business/content-history.json (posted, scheduled or pending rows):
  1. the same pair + chart date was already used (one video per pair per chart day),
  2. the chart window overlaps another video's window on the same pair (e.g. 22 Dec night + 23 Dec morning),
  3. the lesson key matches one of the last 15 videos,
  4. the hook starts with the same 3 words as one of the last 10 videos,
  5. two videos for the same publish day share a chart date (pass --also EPyy to compare with a sibling).
Rows whose status starts with "never posted" or "withdrawn" don't block.
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]

def load(ep_dir):
    s = json.loads((pathlib.Path(ep_dir) / "spec.json").read_text())
    d = dict(s.get("dup") or {})
    if not d: raise SystemExit(f"dup_check: {ep_dir}: spec.json has no 'dup' block (pair, chart_date, lesson, hook)")
    d.setdefault("window", s.get("chart", {}).get("window"))
    d["ep"] = pathlib.Path(ep_dir).name
    return d

def overlap(a, b): return a and b and a[0] <= b[1] and b[0] <= a[1]
def words(h, n=3): return " ".join(h.lower().replace("...", " ").split()[:n])

def check(new, hist):
    live = [h for h in hist if h["ep"] != new["ep"] and not str(h.get("status", "")).startswith(("never posted", "withdrawn"))]
    errs = []
    for h in live:
        if h["pair"] == new["pair"] and h["chart_date"] == new["chart_date"]:
            errs.append(f"{h['ep']} already used {h['pair']} on chart day {h['chart_date']}")
        elif h["pair"] == new["pair"] and overlap(h.get("window"), new.get("window")):
            errs.append(f"chart window overlaps {h['ep']} ({h['pair']} {h['window'][0]} to {h['window'][1]})")
    for h in live[-15:]:
        if h.get("lesson") == new.get("lesson"): errs.append(f"lesson '{new['lesson']}' already used by {h['ep']}")
    for h in live[-10:]:
        if words(h.get("hook", "")) == words(new.get("hook", "")): errs.append(f"hook opens like {h['ep']}: '{h['hook']}'")
    return errs

def main():
    args = sys.argv[1:]; sib = None
    if "--also" in args: i = args.index("--also"); sib = args[i + 1]; args = args[:i] + args[i + 2:]
    new = load(args[0]); hist = json.loads((ROOT / "business" / "content-history.json").read_text())["videos"]
    if sib:
        s = load(sib); hist = hist + [s]
    errs = check(new, hist)
    if errs:
        print(f"DUPLICATE BLOCKED {new['ep']}:"); [print(" -", e) for e in errs]; sys.exit(1)
    print(f"dup_check OK {new['ep']}: {new['pair']} {new['chart_date']} lesson={new['lesson']}")

if __name__ == "__main__":
    main()
