#!/usr/bin/env python3
"""Generate one reference photo (character, room, wide shot) with the higgsfield CLI.

Usage:
  photo.py <out.png> "<prompt>" [ref_image ...]
           [--model nano_banana_pro] [--aspect 9:16] [--resolution 2k] [--go]

Without --go: prints the credit cost from `higgsfield generate cost` and exits
(this is free). With --go: runs `higgsfield generate create ... --wait` (costs
credits) with up to 3 attempts, downloads the png to <out.png> and writes a
small preview <out>_s.jpg (max 900 px, via `sips` if present, else ffmpeg).
If <out.png> already exists nothing is done.

Reference images (up to 3) are passed as --image and keep a face/room
consistent; mention them in the prompt as "image 1", "image 2", ...

Needs: Python 3 standard library, the higgsfield CLI, ffmpeg (or macOS sips).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

D = subprocess.DEVNULL


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('prompt')
    ap.add_argument('refs', nargs='*')
    ap.add_argument('--model', default='nano_banana_pro')
    ap.add_argument('--aspect', default='9:16')
    ap.add_argument('--resolution', default='2k')
    ap.add_argument('--go', action='store_true', help='actually generate (costs credits)')
    a = ap.parse_args()
    if len(a.refs) > 3:
        sys.exit('at most 3 reference images')
    if os.path.exists(a.out):
        print(f'{a.out} exists, skipped')
        return
    for r in a.refs:
        if not os.path.exists(r):
            sys.exit(f'reference image not found: {r}')
    args = [a.model, '--aspect_ratio', a.aspect, '--resolution', a.resolution]
    for r in a.refs:
        args += ['--image', r]
    args += ['--prompt', a.prompt]

    if not a.go:
        r = subprocess.run(['higgsfield', 'generate', 'cost', *args], capture_output=True, text=True, stdin=D, timeout=120)
        o = r.stdout.strip().splitlines()
        print('cost:', o[-1] if o else 'unknown (' + r.stderr.strip()[-300:] + ')', '(quote only, use --go to generate)')
        return

    url = None
    log = ''
    for attempt in (1, 2, 3):
        r = subprocess.run(['higgsfield', 'generate', 'create', *args, '--wait'], capture_output=True, text=True,
                           stdin=D, timeout=1800)
        log = r.stdout + r.stderr
        urls = re.findall(r'https://[^\s"\']+', log)
        img = [u for u in urls if re.search(r'\.(png|jpe?g|webp)(\?|$)', u)]
        if img:
            url = img[-1]
            break
        time.sleep(5)
    if not url:
        sys.exit('FAIL: no result url after 3 attempts\n' + log[-300:])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'drama-ad-skill'}), timeout=120) as resp, \
            open(a.out, 'wb') as f:
        shutil.copyfileobj(resp, f)
    small = os.path.splitext(a.out)[0] + '_s.jpg'
    if shutil.which('sips'):
        subprocess.run(['sips', '-Z', '900', '-s', 'format', 'jpeg', a.out, '--out', small], stdout=D, stderr=D, stdin=D, timeout=60)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.out, '-vf',
                        "scale='if(gt(iw,ih),min(900,iw),-2)':'if(gt(iw,ih),-2,min(900,ih))'", '-q:v', '3', small],
                       stdin=D, timeout=60)
    print(f'ok {a.out} {small}')


if __name__ == '__main__':
    main()
