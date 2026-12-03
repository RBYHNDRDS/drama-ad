#!/usr/bin/env python3
"""Join finished scenes into the final ad, with optional hook overlay variants.

Usage:
  final.py <final.json>

final.json (see examples/final.example.json):
  {"scenes": ["scene1.mp4", "scene2.mp4", ...],      in order
   "out_prefix": "ad-v1",                            output files are <out_prefix>-<variant>.mp4
   "overlay_seconds": 3,                             overlay is visible for the first N seconds only
   "variants": {"nohook": null, "yellow": "ov_yellow.png"}}   name -> overlay png (null = none)
Every input is normalised to 24 fps, 720x1280, yuv420p, stereo 44.1 kHz and joined with the
concat FILTER (not the demuxer, so mixed sources stay in sync). Output: h264 crf 20, aac 192k,
faststart. Prints file, duration and size for every variant. Paths are relative to the
current directory. Needs: Python 3 standard library, ffmpeg and ffprobe.
"""
import argparse
import json
import os
import subprocess
import sys

D = subprocess.DEVNULL


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('final_json')
    a = ap.parse_args()
    cfg = json.load(open(a.final_json))
    S = cfg['scenes']
    prefix = cfg['out_prefix']
    secs = cfg.get('overlay_seconds', 3)
    variants = cfg.get('variants') or {'nohook': None}
    for f in S + [v for v in variants.values() if v]:
        if not os.path.exists(f):
            sys.exit(f'not found: {f}')
    n = len(S)
    ins = sum([['-i', s] for s in S], [])
    base = ''.join(f'[{i}:v]fps=24,scale=720:1280,setsar=1,format=yuv420p[v{i}];'
                   f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}];' for i in range(n)) \
        + ''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1'
    for name, ov in variants.items():
        out = f'{prefix}-{name}.mp4'
        if ov:
            cmd = [*ins, '-i', ov, '-filter_complex',
                   base + f"[vc][a];[vc][{n}:v]overlay=0:0:enable='lt(t,{secs})'[v]"]
        else:
            cmd = [*ins, '-filter_complex', base + '[v][a]']
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *cmd, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264',
                        '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                        '-movflags', '+faststart', out], check=True, stdin=D, timeout=3600)
        dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out],
                             capture_output=True, text=True, stdin=D, timeout=60).stdout.strip()
        print(out, dur, 's', round(os.path.getsize(out) / 1e6, 2), 'MB', flush=True)


if __name__ == '__main__':
    main()
