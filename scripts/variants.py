#!/usr/bin/env python3
"""Build ONE comparison video of several voice placements for the same clip.

Usage:
  variants.py <clip.mp4> <line.wav> <out.mp4> --at <s1,s2,s3> [--next <clip.mp4>] [--next-seconds 2]

For each value in --at a segment is made:
  value >= 0   the clip, the voice line starts `value` seconds into the clip
  value <  0   `-value` seconds are trimmed off the head of the clip, the voice starts at 0
The segment is the clip followed by the first --next-seconds (default 2) of --next
(if given, so you can judge the cut into the following shot), with the wav at that
position, a big yellow label ("A", "B", "C" ... plus the value) at the top, and
the clip's own sound ignored. All segments are concatenated into <out.mp4>
(720x1280, 24 fps). Watch it and pick the label that looks synced, then put the
value into edit.json "shift" (a positive --at moves the voice later).

Needs: Python 3 standard library, ffmpeg (drawtext) and ffprobe.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

D = subprocess.DEVNULL


def run(args, timeout=180):
    r = subprocess.run(args, capture_output=True, text=True, stdin=D, timeout=timeout)
    if r.returncode:
        sys.exit('ffmpeg failed:\n' + r.stderr[-600:])
    return r


def dur(f):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], 30).stdout.strip())


def esc(p):
    return p.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")


def default_font():
    for f in ('/System/Library/Fonts/Helvetica.ttc', '/Library/Fonts/Arial.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f):
            return f
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('clip')
    ap.add_argument('wav')
    ap.add_argument('out')
    ap.add_argument('--at', required=True, help='comma separated voice positions in seconds (negative = trim head)')
    ap.add_argument('--next', dest='nxt')
    ap.add_argument('--next-seconds', type=float, default=2.0)
    a = ap.parse_args()
    vals = [float(x) for x in a.at.split(',') if x.strip()]
    if not vals:
        sys.exit('--at needs at least one value')
    for f in [a.clip, a.wav] + ([a.nxt] if a.nxt else []):
        if not os.path.exists(f):
            sys.exit(f'not found: {f}')
    clip_len = dur(a.clip)
    nlen = min(a.next_seconds, dur(a.nxt)) if a.nxt else 0
    font = default_font()
    tmp = tempfile.mkdtemp(prefix='dramavar_')
    segs = []
    norm = 'fps=24,scale=720:1280,setsar=1,format=yuv420p'
    try:
        for k, v in enumerate(vals):
            head = -v if v < 0 else 0.0
            at = 0.0 if v < 0 else v
            seg_len = round(clip_len - head + nlen, 3)
            label = f"{chr(65 + k)}  {'trim ' + format(-v, '.2f') if v < 0 else 'at ' + format(v, '.2f')} s"
            lf = f'{tmp}/label{k}.txt'
            open(lf, 'w').write(label)
            ff = f'fontfile={esc(font)}:' if font else ''
            ins = ['-ss', f'{head:.3f}', '-i', a.clip]
            if a.nxt:
                ins += ['-t', f'{nlen:.3f}', '-i', a.nxt]
            ins += ['-i', a.wav]
            widx = 2 if a.nxt else 1
            n = 2 if a.nxt else 1
            vf = ''.join(f'[{j}:v]{norm}[v{j}];' for j in range(n)) + ''.join(f'[v{j}]' for j in range(n)) + \
                f'concat=n={n}:v=1:a=0[vc];[vc]drawtext={ff}textfile={esc(lf)}:fontsize=96:fontcolor=yellow:' \
                f'borderw=6:bordercolor=black:x=(w-text_w)/2:y=60[v]'
            af = f'[{widx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(round(at * 1000))}:all=1,' \
                 f'apad=whole_dur={seg_len}[a]'
            seg = f'{tmp}/seg{k}.mp4'
            run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]',
                 '-t', str(seg_len), '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '24',
                 '-c:a', 'aac', '-ar', '44100', '-b:a', '192k', seg], 120)
            segs.append(seg)
        lst = f'{tmp}/list.txt'
        with open(lst, 'w') as f:
            for s in segs:
                f.write(f"file '{s}'\n")
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', a.out], 120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(a.out, round(dur(a.out), 2), 's,', len(vals), 'variants')


if __name__ == '__main__':
    main()
