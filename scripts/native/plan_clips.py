#!/usr/bin/env python3
"""Seconds and credits per clip from a clips file.

clips.json: [{"clip": "01", "scene": "1 Boardwalk", "picture": "...",
              "lines": [["Speaker", "Line text"], ...], "seconds": 17 (optional, for silent clips)}]
"""
import argparse, json, math
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('clips'); ap.add_argument('--rate', type=float, required=True, help='credits per second, from the live quote')
ap.add_argument('--wps', type=float, default=2.6); ap.add_argument('--lead', type=float, default=0.5)
ap.add_argument('--gap', type=float, default=0.45); ap.add_argument('--tail', type=float, default=0.8)
ap.add_argument('--min', type=int, default=4); ap.add_argument('--max', type=int, default=30, help='model clip limit in seconds')
a = ap.parse_args()
tot = 0; per = {}
print('| Clip | Scene | Speakers | Words | Seconds | Credits |\n|---|---|---|---|---|---|')
for c in json.load(open(a.clips)):
    w = sum(len(t.split()) for _, t in c['lines'])
    s = c.get('seconds') or max(a.min, math.ceil(a.lead + w / a.wps + a.gap * max(0, len(c['lines']) - 1) + a.tail))
    flag = '  TOO LONG, split' if s > a.max else ''
    sp = ', '.join(dict.fromkeys(x for x, _ in c['lines'])) or '-'
    print(f"| {c['clip']} | {c['scene']} | {sp} | {w} | {s}{flag} | {s * a.rate:.1f} |")
    tot += s; per[c['scene']] = per.get(c['scene'], 0) + s
print(f"\nTotal {tot} s = {tot // 60} min {tot % 60} s, {tot * a.rate:.1f} credits at list price; plan about {tot * a.rate * 1.4:.0f} with retakes and boards")
for k, v in per.items(): print(f"  {k}: {v} s, {v * a.rate:.1f} credits")
