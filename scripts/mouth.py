#!/usr/bin/env python3
"""Track mouth opening per frame in generated clips (MediaPipe face mesh).

Usage:
  uv run --python 3.11 --with "mediapipe==0.10.14" --with opencv-python-headless --with "numpy<2" \\
      python mouth.py <dir> <clip.mp4> [<clip2.mp4> ...]

Writes/merges <dir>/mouth.json: {"<dir>/<basename>": {"fps": 24.0, "open": [ratio or null per frame]}}.
The ratio is lip gap (landmarks 13-14) divided by face height (landmarks 10-152)
of the largest detected face; null = no face found in that frame. Existing
entries for other clips in mouth.json are kept, entries for the same key are
replaced. Feed the result to runs.py and lag.py (same <dir>, which also holds plan.json).
"""
import json
import os
import sys

if len(sys.argv) < 3 or sys.argv[1] in ('-h', '--help'):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help') else 1)

import cv2
import mediapipe as mp

d = sys.argv[1].rstrip('/')
os.makedirs(d, exist_ok=True)
mj = f'{d}/mouth.json'
out = json.load(open(mj)) if os.path.exists(mj) else {}
fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=False, max_num_faces=2, refine_landmarks=True,
                                     min_detection_confidence=0.3)
new = {}
for path in sys.argv[2:]:
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    rows = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        r = fm.process(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        v = None
        if r.multi_face_landmarks:
            best = max(r.multi_face_landmarks, key=lambda l: abs(l.landmark[152].y - l.landmark[10].y))
            L = best.landmark
            v = round(abs(L[14].y - L[13].y) / max(abs(L[152].y - L[10].y), 1e-6), 4)
        rows.append(v)
    key = f'{d}/{os.path.basename(path)}'
    out[key] = dict(fps=fps, open=rows)
    new[key] = out[key]
json.dump(out, open(mj, 'w'))
print({k: (v['fps'], len(v['open']), sum(x is None for x in v['open'])) for k, v in new.items()})
print('wrote', mj, 'with', len(out), 'clip(s)')
