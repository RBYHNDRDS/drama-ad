#!/usr/bin/env python3
"""Check that audio and picture of each scene sit at the expected place in the final video.

Usage:
  uv run --python 3.11 --with "numpy<2" python sync_check.py <final.mp4> <scene1.mp4> [<scene2.mp4> ...]

Give the scenes in the same order as in final.json. For each scene, near its start and near its end,
the script cross-correlates the scene's audio with the final video's audio around the expected
position and prints the audio offset in ms, and compares a scene frame with final frames within
+-12 frames to print the picture offset in ms. Healthy values are within about +-40 ms (one frame
is 42 ms) and do not drift between begin and end. A growing offset means a scene's audio and
video lengths differ. Silent scenes print "silent". Needs numpy, ffmpeg and ffprobe.
"""
import argparse
import subprocess
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('final')
ap.add_argument('scenes', nargs='+')
a = ap.parse_args()
import numpy as np  # noqa: E402

SR = 8000
D = subprocess.DEVNULL


def aud(f, ss=None, t=None):
    c = ['ffmpeg', '-v', 'error'] + (['-ss', f'{ss:.3f}'] if ss is not None else []) + (['-t', f'{t:.3f}'] if t else []) \
        + ['-i', f, '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, stdin=D, timeout=300).stdout, dtype=np.int16).astype(float)


def vdur(f):
    r = subprocess.run(['ffprobe', '-v', '0', '-select_streams', 'v', '-show_entries', 'stream=duration', '-of', 'csv=p=0', f],
                       capture_output=True, text=True, stdin=D, timeout=60)
    return float(r.stdout.strip().splitlines()[0])


def frame(f, t):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(t, 0):.3f}', '-i', f, '-frames:v', '1', '-vf',
                        'scale=90:160,format=gray', '-f', 'rawvideo', '-'], capture_output=True, stdin=D, timeout=60).stdout
    return np.frombuffer(b, dtype=np.uint8).astype(float)


off = 0.0
for s in a.scenes:
    d = vdur(s)
    points = [('begin', min(8, d / 4))]
    if d - 12 > min(8, d / 4) + 6:
        points.append(('end', d - 12))
    else:
        points.append(('end', max(0.0, d - min(7.0, d * 0.6))))
    for part, tt in points:
        seg = min(6.0, d - tt - 0.2)
        label = s.rsplit('/', 1)[-1][:22]
        if seg < 1.5:
            print(f'{label:22s} {part:5s} too short to check')
            continue
        x = aud(s, tt, seg)
        start = max(0.0, off + tt - 1.5)
        y = aud(a.final, start, seg + 3.0)
        if x.std() < 1 or len(y) < len(x):
            aoff = None
        else:
            c = np.correlate(y - y.mean(), x - x.mean(), 'valid')
            aoff = int(np.argmax(c)) / SR + start - (off + tt)
        fr = min(3.0, (d - tt) / 2)
        ref = frame(s, tt + fr)
        best = min((float(np.mean((frame(a.final, off + tt + fr + k / 24) - ref) ** 2)), k / 24) for k in range(-12, 13))
        astr = 'silent     ' if aoff is None else f'{aoff * 1000:+5.0f} ms   '
        print(f'{label:22s} {part:5s} audio {astr} picture {best[1] * 1000:+5.0f} ms', flush=True)
    off += d
