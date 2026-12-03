#!/usr/bin/env python3
"""Show shot boundaries and mouth-active runs per shot next to the speech cues.

Usage:
  python3 runs.py <dir>

Needs in <dir>: plan.json (from make_clips.py), mouth.json (from mouth.py) and the
generated clips <dir>/<name>.mp4. For every clip prints each shot (scene cut
detection, threshold 0.3) with the time ranges where the mouth is open (ratio
> 0.035, gaps up to 4 frames merged, runs of at least 3 frames) and the number
of frames without a face, then the speech cues as (line, start+0.07, end-0.2).
Compare: mouth runs should start at the cue start and stop at the cue end, and
shots without a speaker should show no runs. Clips without mouth data print
"no mouth data"; clips with empty cues print an empty speech list.

Needs: Python 3 standard library, ffmpeg on PATH.
"""
import json
import os
import re
import subprocess
import sys

if len(sys.argv) != 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 else 1)
d = sys.argv[1].rstrip('/')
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


for n in P:
    print(n)
    cues = P[n].get('cues') or []
    m = mouth_for(n)
    clip = f'{d}/{n}.mp4'
    if m is None or not m.get('open'):
        print('  no mouth data')
    elif not os.path.exists(clip):
        print('  no mouth data (clip file missing)')
    else:
        fps = m.get('fps') or 24
        r = subprocess.run(['ffmpeg', '-hide_banner', '-an', '-i', clip, '-vf', "select='gt(scene,0.3)',showinfo",
                            '-f', 'null', '-'], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=300).stderr
        cuts = [float(x) for x in re.findall(r'pts_time:([0-9.]+)', r)]
        o = [x if x is not None else -1 for x in m['open']]
        T = len(o) / fps
        b = [0] + cuts + [T]
        for a, c in zip(b[:-1], b[1:]):
            seg = o[int(a * fps):int(c * fps)]
            runs = []
            for i, v in enumerate(seg):
                if v > 0.035:
                    if runs and i - runs[-1][1] <= 4:
                        runs[-1][1] = i
                    else:
                        runs.append([i, i])
            print(f'  shot {a:.2f}-{c:.2f} mouth', [(round(a + q[0] / fps, 2), round(a + q[1] / fps, 2)) for q in runs if q[1] - q[0] >= 3],
                  'noface', sum(v < 0 for v in seg))
    print('  speech', [(c[0], round(c[1] + 0.07, 2), round(c[2] - 0.2, 2)) for c in cues])
