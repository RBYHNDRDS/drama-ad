#!/usr/bin/env python3
"""Measure how far the generated mouth movement is off from the approved voice line.

Usage:
  uv run --python 3.11 --with "numpy<2" python lag.py <dir> <audio_dir> [--window 0.42]
  (use --window 1.6 for the wide search)

Needs <dir>/plan.json, <dir>/mouth.json (from mouth.py) and <audio_dir>/l<id>.wav.
Per speech cue prints the correlation at lag 0 and the top 3 lags within +-window
seconds between the mouth-opening curve and the loudness envelope of the line.
POSITIVE lag = mouth later than voice = move the audio LATER (edit.json shift +).
NEGATIVE lag = mouth earlier than voice = move the audio EARLIER (or trim the
head of the clip). A correlation r above ~0.5 means the match is trustworthy.
Clips without mouth data are skipped. Needs numpy.
"""
import argparse
import json
import os
import sys
import wave


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('dir')
ap.add_argument('audio_dir')
ap.add_argument('--window', type=float, default=0.42, help='search window in seconds, both directions (default 0.42)')
a = ap.parse_args()
import numpy as np  # noqa: E402  (imported after -h handling)
d = a.dir.rstrip('/')
P = json.load(open(d + '/plan.json'))
M = json.load(open(d + '/mouth.json')) if os.path.exists(d + '/mouth.json') else {}


def mouth_for(n):
    k = f'{d}/{n}.mp4'
    if k in M:
        return M[k]
    for kk, v in M.items():
        if os.path.basename(kk) == f'{n}.mp4':
            return v
    return None


def smooth(x):
    return np.convolve(x, np.ones(3) / 3, 'same')


def env(f, fps):
    w = wave.open(f)
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
    if w.getnchannels() > 1:
        x = x[::w.getnchannels()]
    h = int(round(w.getframerate() / fps))
    e = np.array([np.sqrt(np.mean(x[i:i + h] ** 2) + 1) for i in range(0, len(x) - h, h)])
    e = np.clip(20 * np.log10(e / e.max() + 1e-4) + 35, 0, None)
    return smooth(e)


for n in P:
    m = mouth_for(n)
    if m is None or not m.get('open'):
        print(n, 'no mouth data, skipped')
        continue
    fps = m.get('fps') or 24
    o = smooth(np.array([v or 0 for v in m['open']], dtype=float))
    maxlag = int(round(a.window * fps))
    for ln, s, e in P[n].get('cues') or []:
        wav = f'{a.audio_dir}/l{ln}.wav'
        if not os.path.exists(wav):
            print(n, ln, 'missing', wav)
            continue
        ev = env(wav, fps)
        res = []
        for lag in range(-maxlag, maxlag + 1):
            f0 = int(round(s * fps)) + lag
            lo, hi = max(f0, 0), min(f0 + len(ev), len(o))
            if hi - lo < len(ev) * 0.75:
                continue
            mm, ee = o[lo:hi], ev[lo - f0:hi - f0]
            if mm.std() > 1e-4:
                res.append((round(float(np.corrcoef(mm, ee)[0, 1]), 2), round(lag / fps, 2)))
        r0 = [r for r, l in res if l == 0]
        top = sorted(res, reverse=True)[:3]
        print(n, ln, 'r0 %.2f' % (r0[0] if r0 else 0), 'top lags', ' '.join('%+.2f (r %.2f)' % (l, r) for r, l in top))
