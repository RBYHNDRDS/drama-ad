#!/usr/bin/env python3
"""Remove time intervals from a video, with short audio fades at every cut.

example: cut_list.py in.mp4 out.mp4 --cut 147.96-149.24 --cut 237.12-238.04
Cut on frame boundaries (multiples of 1/fps). Transcribe around each cut afterwards to prove no word was clipped.
"""
import argparse, subprocess
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--cut', action='append', required=True, help='start-end in seconds')
ap.add_argument('--crf', default='18')
a = ap.parse_args()
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.src], capture_output=True, text=True).stdout)
cuts = sorted(tuple(float(x) for x in c.split('-')) for c in a.cut)
keep = []; t = 0.0
for s, e in cuts:
    assert t <= s < e <= dur, f'bad or overlapping cut {s}-{e}'
    if s > t: keep.append((t, s))
    t = e
if t < dur: keep.append((t, dur))
fc = ''; cc = ''
for i, (s, e) in enumerate(keep):
    d = e - s
    fc += (f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}];"
           f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={max(0, d - 0.07):.3f}:d=0.07[a{i}];")
    cc += f"[v{i}][a{i}]"
fc += f"{cc}concat=n={len(keep)}:v=1:a=1[v][a]"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.src, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', a.crf, '-preset', 'fast', '-c:a', 'aac', '-b:a', '192k', a.dst], check=True, timeout=3600)
off = 0.0
for s, e in cuts:
    print(f'cut {s}-{e} is now at {s - off:.2f}'); off += e - s
print(f'new length {dur - off:.2f} s')
