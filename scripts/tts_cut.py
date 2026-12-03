#!/usr/bin/env python3
"""Trim, level and check TTS dialogue lines, and build a preview of all lines.

Usage:
  tts_cut.py <audio_dir> <first_line_no> <preview_out.mp3> <src> [<src> ...]
             [--lang nl] [--no-whisper]

Each <src> is one of:
  - a local audio file (copied to <audio_dir>/raw<n>.mp3)
  - an http(s) URL (downloaded to <audio_dir>/raw<n>.mp3)
  - "-"  reuse the existing <audio_dir>/raw<n>.mp3

Line numbers count up from <first_line_no> (first src = first_line_no, ...).

For every line the script
  1. detects leading/trailing silence and trims it (keeps a small lead-in,
     0.07 s before the first sound, and 0.18 s of tail),
  2. levels the line to a mean volume of -18 dB (limiter at 0.8, 20 ms fade in,
     100 ms fade out),
  3. writes <audio_dir>/l<n>.wav (44.1 kHz, mono),
  4. prints: line number, duration in seconds, and the Whisper transcript
     (if a `whisper` executable is on PATH or at /opt/homebrew/bin/whisper;
     otherwise "whisper not found, transcript skipped"; --no-whisper skips it).
Finally a preview mp3 with all lines in order, 0.35 s apart, is written.

Needs: Python 3 standard library, ffmpeg + ffprobe on PATH (whisper optional).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import urllib.request

D = subprocess.DEVNULL


def ff(args, timeout=120):
    return subprocess.run(args, capture_output=True, text=True, stdin=D, timeout=timeout)


def duration(path):
    r = ff(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], 30)
    return float(r.stdout.strip())


def find_whisper():
    w = shutil.which('whisper')
    if w:
        return w
    if os.path.exists('/opt/homebrew/bin/whisper'):
        return '/opt/homebrew/bin/whisper'
    return None


def fetch(src, dest):
    if re.match(r'^https?://', src):
        req = urllib.request.Request(src, headers={'User-Agent': 'drama-ad-skill'})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, 'wb') as f:
            shutil.copyfileobj(r, f)
    else:
        if not os.path.exists(src):
            sys.exit(f'source not found: {src}')
        if os.path.abspath(src) != os.path.abspath(dest):
            shutil.copyfile(src, dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio_dir')
    ap.add_argument('first_line_no', type=int)
    ap.add_argument('preview_out')
    ap.add_argument('src', nargs='+')
    ap.add_argument('--lang', default='nl', help='Whisper language code (default nl)')
    ap.add_argument('--no-whisper', action='store_true', help='skip the transcript check')
    a = ap.parse_args()

    d = a.audio_dir
    os.makedirs(d + '/tr', exist_ok=True)
    whisper = None if a.no_whisper else find_whisper()
    if not a.no_whisper and not whisper:
        print('whisper not found, transcript skipped')

    t = 0.5
    parts, ins = [], []
    for k, src in enumerate(a.src):
        n = a.first_line_no + k
        raw = f'{d}/raw{n}.mp3'
        if src != '-':
            fetch(src, raw)
        elif not os.path.exists(raw):
            sys.exit(f'{raw} does not exist, cannot reuse "-"')
        ev = re.findall(r'silence_(start|end): ([0-9.]+)',
                        ff(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'silencedetect=n=-45dB:d=0.03', '-f', 'null', '-']).stderr)
        full = duration(raw)
        s = max(0, float(ev[1][1]) - 0.07) if ev and ev[0] == ('start', '0') else 0
        e = min(full, float(ev[-2][1]) + 0.18) if len(ev) >= 2 and ev[-2][0] == 'start' and float(ev[-1][1]) > full - 0.05 else full
        m = float(re.findall(r'mean_volume: ([-0-9.]+)',
                             ff(['ffmpeg', '-hide_banner', '-ss', str(s), '-to', str(e), '-i', raw, '-af',
                                 'silenceremove=stop_periods=-1:stop_threshold=-40dB:stop_duration=0.1,volumedetect',
                                 '-f', 'null', '-']).stderr)[0])
        g = -18 - m
        L = e - s
        out = f'{d}/l{n}.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s), '-to', str(e), '-i', raw, '-af',
                        f'volume={g:.1f}dB,alimiter=limit=0.8,afade=t=in:d=0.02,afade=t=out:st={L - 0.1:.3f}:d=0.1',
                        '-ar', '44100', '-ac', '1', out], check=True, stdin=D, timeout=60)
        text = ''
        if whisper:
            w = subprocess.run([whisper, out, '--language', a.lang, '--model', 'medium', '--fp16', 'False',
                                '--output_format', 'txt', '--output_dir', d + '/tr'],
                               capture_output=True, text=True, stdin=D, timeout=900).stdout
            text = ' '.join(x.split(']', 1)[-1].strip() for x in w.strip().splitlines())
        print(n, round(L, 2), text, flush=True)
        ins += ['-i', out]
        parts.append(f'[{k}:a]adelay={int(t * 1000)}:all=1[x{k}]')
        t += L + 0.35

    N = len(a.src)
    fc = ';'.join(parts) + ';' + ''.join(f'[x{k}]' for k in range(N)) + f'amix=inputs={N}:normalize=0[o]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[o]', '-t', str(t + 0.5),
                    '-b:a', '192k', a.preview_out], check=True, stdin=D, timeout=120)
    print('total', round(t, 2), '->', a.preview_out)


if __name__ == '__main__':
    main()
