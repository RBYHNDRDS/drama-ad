#!/usr/bin/env python3
"""Assemble one scene: silent generated clips + approved voice lines + subtitles + room tone.

Usage:
  edit.py <dir> <out.mp4> [--nosubs] [--amb <file>] [--sub-font <ttf/ttc>]

Needs in <dir>: plan.json (clip order and speech cues, from make_clips.py) and the
clips <dir>/<name>.mp4 (all clips listed in plan.json, in that order), and
<dir>/edit.json (see examples/edit.example.json):
  {"fish": "audio_dir",              folder with the approved lines l<id>.wav
   "shift": {"132": 0.38},           per line: seconds to move the voice later (+) or earlier (-)
   "who":   {"132": "J"},            per line: speaker key
   "gains": {"J": "volume=2dB"},     speaker key -> ffmpeg audio filter; unknown speakers get volume=0dB
   "txt":   {"132": ["chunk 1", "chunk 2"]},   subtitle chunks per line (timed by character count)
   "amb":   "room.wav"}              optional room tone file (looped), overridden by --amb
Cues in plan.json are [id, start, end] inside each clip; ids may be strings or
numbers. A plan entry with empty "cues" is a silent insert clip (picture only).
Line shifts are relative to the clip start, so a clip that is trimmed or shifted
by the picture is not supported here: shift the VOICE, never the clip.

Options:
  --nosubs          draw no subtitles at all
  --amb <file>      room tone file; if neither --amb nor edit.json "amb" is given a
                    soft brown-noise room tone (about -43 dB mean) is generated
  --sub-font <f>    font file for subtitles (default: Helvetica, DejaVu or Arial if found)
Subtitles: white, size 42, black outline, wrapped at 24 characters, y = 0.70*height.
Output: h264 crf 18, aac 192k; length = sum of clip lengths minus 0.05 s.

Needs: Python 3 standard library, ffmpeg (with drawtext unless --nosubs) and ffprobe.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap

D = subprocess.DEVNULL


def dur(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                       capture_output=True, text=True, stdin=D, timeout=60)
    return float(r.stdout.strip())


def esc(p):
    """Escape a path/text for use inside an ffmpeg filter option."""
    return p.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")


def default_font():
    for f in ('/System/Library/Fonts/Helvetica.ttc', '/Library/Fonts/Arial.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf',
              'C:/Windows/Fonts/arial.ttf'):
        if os.path.exists(f):
            return f
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dir')
    ap.add_argument('out')
    ap.add_argument('--nosubs', action='store_true')
    ap.add_argument('--amb')
    ap.add_argument('--sub-font')
    a = ap.parse_args()
    d = a.dir.rstrip('/')
    P = json.load(open(d + '/plan.json'))
    E = json.load(open(d + '/edit.json'))
    gains = E.get('gains', {})
    who = E.get('who', {})
    shifts = E.get('shift', {})
    txts = E.get('txt', {})
    names = list(P)
    off, T = {}, 0
    for n in names:
        if not os.path.exists(f'{d}/{n}.mp4'):
            sys.exit(f'missing clip {d}/{n}.mp4')
        off[n] = T
        T += dur(f'{d}/{n}.mp4')
    T = round(T - 0.05, 2)
    NV = len(names)

    font = a.sub_font or default_font()
    tmp = tempfile.mkdtemp(prefix='dramaedit_')
    dt, ins, parts = [], [], []
    k = i = 0
    try:
        for n in names:
            for (ln, s, e) in P[n].get('cues') or []:
                ln = str(ln)
                wav = f"{E['fish']}/l{ln}.wav"
                if not os.path.exists(wav):
                    sys.exit(f'missing voice line {wav}')
                sh = shifts.get(ln, 0)
                s += off[n] + sh
                e += off[n] + sh
                g = gains.get(who.get(ln), 'volume=0dB')
                ins += ['-i', wav]
                parts.append(f"[{i + NV + 1}:a]{g},adelay={int(s * 1000)}:all=1[x{i}]")
                i += 1
                if a.nosubs or ln not in txts:
                    continue
                chunks = txts[ln]
                tot = sum(len(c) for c in chunks) or 1
                t0 = s
                for c in chunks:
                    t1 = t0 + (e - s) * len(c) / tot
                    for j, l in enumerate(textwrap.wrap(c, 24)):
                        sf = f'{tmp}/sub{k}.txt'
                        open(sf, 'w').write(l)
                        ff = f"fontfile={esc(font)}:" if font else ''
                        dt.append(f"drawtext={ff}textfile={esc(sf)}:fontsize=42:fontcolor=white:borderw=4:bordercolor=black:"
                                  f"x=(w-text_w)/2:y=h*0.70+{j * 54}:enable='between(t,{t0:.2f},{t1 - 0.05:.2f})'")
                        k += 1
                    t0 = t1
        amb_file = a.amb or E.get('amb')
        if amb_file:
            if not os.path.exists(amb_file):
                sys.exit(f'room tone file not found: {amb_file}')
            amb_in = ['-stream_loop', '-1', '-i', amb_file]
        else:
            amb_in = ['-f', 'lavfi', '-i',
                      f'anoisesrc=color=brown:duration={T}:sample_rate=44100:seed=7,lowpass=f=450,highpass=f=45,volume=-27dB']
        amb = (f"[{NV}:a]aresample=44100,atrim=duration={T},afade=t=in:d=0.4,afade=t=out:st={T - 0.6}:d=0.6[amb]")
        concat = ''.join(f'[{j}:v]' for j in range(NV)) + f'concat=n={NV}:v=1:a=0'
        vpart = concat + ('[v0];[v0]' + ','.join(dt) + '[v]' if dt else '[v]')
        mix = (''.join(f'[x{j}]' for j in range(i)) + f'[amb]amix=inputs={i + 1}:normalize=0,apad=whole_dur={T},'
               f'volume=3dB,alimiter=limit=0.89[a]')
        fc = vpart + ';' + ';'.join(parts + [amb]) + ';' + mix
        vin = []
        for n in names:
            vin += ['-i', f'{d}/{n}.mp4']
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *vin, *amb_in, *ins, '-filter_complex', fc, '-map', '[v]',
                        '-map', '[a]', '-t', str(T), '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', a.out], check=True, stdin=D, timeout=900)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(a.out, T)


if __name__ == '__main__':
    main()
