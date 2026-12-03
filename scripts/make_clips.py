#!/usr/bin/env python3
"""Black-screen method, step 2: build black clips + prompts, quote, then generate.

Usage:
  make_clips.py <scene.json>                     # build files, print cost quote, stop
  make_clips.py <scene.json> --go --cap <credits>  # also generate (spends credits)

scene.json schema (see examples/scene.example.json). All paths are relative to
the current directory:
  {
    "dir": "s8",                  output folder for clips, wavs, plan.json
    "audio_dir": "fish/s8",       folder with the approved lines l<id>.wav
    "model": "seedance_2_5", "aspect": "9:16", "resolution": "720p",   (these are the defaults)
    "language": "",               optional, e.g. "Dutch": prompt says "spoken Dutch dialogue"
    "scene": "English description of place and situation",
    "light": "English lighting sentence",
    "characters": {"ANNA": "image 1: dark hair in a low bun, mustard cardigan", ...},
    "extra_rules": "optional extra English sentences appended to the prompt",
    "eye_line": "optional, replaces the default 'They look at each other, never into the camera.'",
    "lines": {"109": {"who": "ANNA", "text": "...", "act": "picks up the cup and looks at Ben"}, ...},
    "clips": [{"name": "A", "lines": [109, 110], "total": 15, "lead": 0.5,
               "images": ["a.png", "b.png"], "single": false,
               "end": "optional final silent shot description, may use {a} and {b} for its seconds"}]
  }
Line ids may be numbers or strings; the audio file is <audio_dir>/l<id>.wav.
"who" must be a key of "characters" (case-insensitive). The order of "images"
must match the "image N" mentions in the character descriptions.

Per clip it writes <dir>/<name>.wav and <dir>/<name>_black.mp4 (black 720x1280,
30 fps, lines placed at "lead" seconds with 0.45 s gaps), computes the speech
cues and the prompt, and writes <dir>/plan.json:
  {clip: {"ns": [...], "cues": [[id, start, end], ...], "total": N, "prompt": "..."}}
Rules: 4 <= total <= 15, and the lines must fit: with t = end of the last line
+ 0.45 s gap, t - 0.45 < total - 0.45 (so total must exceed t). Otherwise the
script fails before writing anything and names the clip and the minimum total.
A clip with one line (or "single": true) gets ONE continuous shot of one person;
other clips get one shot per line with explicit second ranges.

Cost: `higgsfield generate cost` per clip and TOTAL are printed (free).
Generation (--go): --cap is mandatory; nothing is generated if TOTAL > cap.
At most 2 clips run in parallel; clips whose <dir>/<name>.mp4 exists are
skipped; upload errors ("failed to PUT", "no response received") are retried up
to 3 times. On any other error the script does NOT retry (that could pay twice):
it looks in `higgsfield generate list --video --size 20 --json` for a completed
job created after this script started, with the same duration and prompt, and
downloads that result; if none exists the clip is reported FAIL.
Always uses --mode video_edit --generate_audio false.

Needs: Python 3 standard library, ffmpeg/ffprobe, the higgsfield CLI.
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

D = subprocess.DEVNULL
LOCK = threading.Lock()


def dur(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f],
                       capture_output=True, text=True, stdin=D, timeout=60)
    return float(r.stdout.strip())


def say(*a):
    with LOCK:
        print(*a, flush=True)


def ident(k):
    return int(k) if str(k).isdigit() else str(k)


def find_char(chars, who):
    if who in chars:
        return who
    for k in chars:
        if k.lower() == who.lower():
            return k
    sys.exit(f'line speaker "{who}" is not in "characters"')


def layout(scene, clip):
    """Return (cues, end_t) for a clip. end_t is the time after the last line plus the 0.45 s gap."""
    lead = float(clip.get('lead', 0.5))
    t = lead
    cues = []
    for n in clip['lines']:
        wav = f"{scene['audio_dir']}/l{n}.wav"
        if not os.path.exists(wav):
            sys.exit(f"clip {clip['name']}: missing audio {wav}")
        d = dur(wav)
        cues.append((ident(n), round(t, 2), round(t + d, 2)))
        t += d + 0.45
    return cues, t


def check_fit(scene):
    errs = []
    for c in scene['clips']:
        total = c['total']
        if total < 4 or total > 15:
            errs.append(f"clip {c['name']}: total {total} is outside the allowed 4..15 seconds")
            continue
        _, t = layout(scene, c)
        if not (t - 0.45 < total - 0.45):
            need = math.floor(t) + 1
            errs.append(f"clip {c['name']}: lines need {t:.2f} s but total is {total}; "
                        f"minimum total needed: {need} (max 15; otherwise split the clip)")
    return errs


def build_prompt(scene, clip, cues):
    chars = scene['characters']
    lines = scene['lines']
    total = clip['total']
    end = clip.get('end', '') or ''
    single = clip.get('single', False) or len(cues) == 1
    shots = []
    for k, (n, s, e) in enumerate(cues):
        info = lines[str(n)]
        who = find_char(chars, info['who']).upper()
        act, txt = info.get('act', ''), info['text']
        if single:
            last = round(e + 0.4, 1) if end else total
            shots.append(f'The whole clip (0 to {last} seconds) is one medium close up of {who} alone, who {act} '
                         f'and speaks the line "{txt}" from second {s} to second {e}.')
        else:
            a = 0 if k == 0 else round((cues[k - 1][2] + s) / 2, 1)
            if k == len(cues) - 1:
                b = round(e + 0.4, 1) if end else total
            else:
                b = round((e + cues[k + 1][1]) / 2, 1)
            shots.append(f'Shot {k + 1} ({a} to {b} seconds): medium close up of {who} alone, who {act} '
                         f'and speaks the line "{txt}" from second {s} to second {e}.')
    if end:
        end = ' ' + end.format(a=round(cues[-1][2] + 0.4, 1), b=total)
    desc = '; '.join(f'{k.upper()} ({v})' for k, v in chars.items())
    lang = (scene.get('language') or '').strip()
    spoken = f'The spoken {lang} dialogue' if lang else 'The spoken dialogue'
    if single:
        speaker = find_char(chars, lines[str(cues[0][0])]['who']).upper()
        mode = ('ONE single continuous shot without any cut' if not end else 'one continuous shot')
        shot_intro = (f'{mode}, only {speaker} in the picture for the whole clip, '
                      f'everyone else is off screen and never visible: ')
    else:
        shot_intro = 'one shot per line, shot and reverse shot: '
    eye = scene.get('eye_line') or 'They look at each other, never into the camera.'
    extra = (' ' + scene['extra_rules'].strip()) if scene.get('extra_rules') else ''
    return ('Replace the black screen with a filmed scene and keep the timing of the audio track of the video exactly '
            'as it is. Scene: ' + scene['scene'].rstrip('. ') + '. Characters: ' + desc + '. '
            + spoken + ' in the audio is performed by them with exact lip sync, the lips start moving on the first '
            'syllable of each line and clearly articulate every word until the line ends, ' + shot_intro
            + ' '.join(shots) + end
            + ' Only the person in the shot moves the lips, and only while that line is heard; before and after a line '
            'the mouth is closed. Every shot shows exactly ONE person alone in the frame with the face and mouth fully '
            'visible: no over the shoulder shots, no back of a head, never a wide shot. ' + eye
            + ' Keep faces, hair, makeup, clothing and the room identical in every shot. All are attractive, well '
            'groomed soap opera actors with light makeup. Each speaking person clearly articulates every word with '
            'clearly visible mouth movement for the whole line.' + extra + ' ' + scene['light'].strip()
            + ' Natural television drama look, locked off camera. No logos, no brand names, no packaging in the '
            'picture. No subtitles, no text, no music.')


def build_media(scene, clip, cues):
    d, name, total = scene['dir'], clip['name'], clip['total']
    ins, parts = [], []
    for i, (n, s, e) in enumerate(cues):
        ins += ['-i', f"{scene['audio_dir']}/l{n}.wav"]
        parts.append(f'[{i}:a]adelay={int(s * 1000)}:all=1[x{i}]')
    N = len(cues)
    fc = ';'.join(parts) + ';' + ''.join(f'[x{i}]' for i in range(N)) + f'amix=inputs={N}:normalize=0,apad=whole_dur={total}[o]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-map', '[o]', '-t', str(total),
                    '-ar', '44100', f'{d}/{name}.wav'], check=True, stdin=D, timeout=120)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=720x1280:r=30',
                    '-i', f'{d}/{name}.wav', '-t', str(total), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', f'{d}/{name}_black.mp4'], check=True, stdin=D, timeout=120)


def gen_args(scene, clip, prompt):
    a = [scene.get('model', 'seedance_2_5'), '--mode', 'video_edit', '--aspect_ratio', scene.get('aspect', '9:16'),
         '--resolution', scene.get('resolution', '720p'), '--generate_audio', 'false',
         '--duration', str(clip['total']), '--video', f"{scene['dir']}/{clip['name']}_black.mp4"]
    for i in clip.get('images', []):
        a += ['--image', i]
    return a + ['--prompt', prompt]


def cost(args, name):
    for _ in range(4):
        r = subprocess.run(['higgsfield', 'generate', 'cost', *args], capture_output=True, text=True, stdin=D, timeout=300)
        o = r.stdout.strip().splitlines()
        if o:
            return o[-1]
        say('cost error', name, r.stderr[-300:])
        time.sleep(5)
    sys.exit(f'cost failed for clip {name}')


def parse_time(s):
    return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


def download(url, dest):
    req = urllib.request.Request(url, headers={'User-Agent': 'drama-ad-skill'})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)


def recover(clip, prompt, started):
    """Look for an already finished job with the same prompt and duration; return its result url or None."""
    r = subprocess.run(['higgsfield', 'generate', 'list', '--video', '--size', '20', '--json'],
                       capture_output=True, text=True, stdin=D, timeout=120)
    try:
        jobs = json.loads(r.stdout)
    except Exception:
        return None
    for j in jobs:
        p = j.get('params') or {}
        try:
            fresh = parse_time(j['created_at']) >= started
        except Exception:
            fresh = False
        if (j.get('status') == 'completed' and fresh and j.get('result_url')
                and p.get('duration') == clip['total'] and (p.get('prompt') or '').strip() == prompt.strip()):
            return j['result_url']
    return None


def generate(scene, clip, prompt, started):
    name = clip['name']
    out = f"{scene['dir']}/{name}.mp4"
    if os.path.exists(out):
        return name, 'exists %.2f' % dur(out)
    args = gen_args(scene, clip, prompt)
    url = None
    for attempt in (1, 2, 3):
        r = subprocess.run(['higgsfield', 'generate', 'create', *args, '--wait', '--wait-timeout', '25m'],
                           capture_output=True, text=True, stdin=D, timeout=2400)
        log = r.stdout + r.stderr
        urls = re.findall(r'https://[^\s"\']+', log)
        mp4 = [u for u in urls if '.mp4' in u]
        if r.returncode == 0 and (mp4 or urls):
            url = (mp4 or urls)[-1]
            break
        if 'failed to PUT' in log or 'no response received' in log:
            continue  # upload problem: nothing was started, safe to retry
        url = recover(clip, prompt, started)
        if url:
            break
        return name, 'FAIL (no result, no matching finished job): ' + log.strip()[-300:]
    if not url:
        return name, 'FAIL upload (3 attempts)'
    download(url, out)
    return name, 'ok %.2f s (planned %s)' % (dur(out), clip['total'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('scene')
    ap.add_argument('--go', action='store_true', help='generate after the quote (spends credits)')
    ap.add_argument('--cap', type=float, help='maximum total credits; mandatory with --go')
    a = ap.parse_args()
    if a.go and a.cap is None:
        sys.exit('--go requires --cap <credits>; refusing to generate without a budget cap')
    started = datetime.datetime.now(datetime.timezone.utc)
    scene = json.load(open(a.scene))
    for k in ('dir', 'audio_dir', 'scene', 'light', 'characters', 'lines', 'clips'):
        if k not in scene:
            sys.exit(f'scene.json is missing "{k}"')
    errs = check_fit(scene)
    if errs:
        sys.exit('ERROR\n' + '\n'.join(errs))
    for c in scene['clips']:
        for n in c['lines']:
            if str(n) not in scene['lines']:
                sys.exit(f"clip {c['name']}: line {n} is not defined in \"lines\"")
        for im in c.get('images', []):
            if not os.path.exists(im):
                sys.exit(f"clip {c['name']}: image not found: {im}")
    os.makedirs(scene['dir'], exist_ok=True)

    plan, prompts = {}, {}
    for c in scene['clips']:
        cues, _ = layout(scene, c)
        build_media(scene, c, cues)
        p = build_prompt(scene, c, cues)
        plan[c['name']] = dict(ns=[x[0] for x in cues], cues=[list(x) for x in cues], total=c['total'], prompt=p)
        prompts[c['name']] = p
    json.dump(plan, open(f"{scene['dir']}/plan.json", 'w'), ensure_ascii=False, indent=1)

    tot = 0.0
    for c in scene['clips']:
        q = cost(gen_args(scene, c, prompts[c['name']]), c['name'])
        tot += float(q.split()[0])
        say(c['name'], c['total'], 'sec', q, plan[c['name']]['cues'])
    say('TOTAL', tot)
    if not a.go:
        say('quote only (use --go --cap <credits> to generate)')
        return
    if tot > a.cap:
        sys.exit(f'TOTAL {tot} is above cap {a.cap}, nothing generated')
    with cf.ThreadPoolExecutor(2) as ex:
        futs = [ex.submit(generate, scene, c, prompts[c['name']], started) for c in scene['clips']]
        for f in futs:
            say(*f.result())


if __name__ == '__main__':
    main()
