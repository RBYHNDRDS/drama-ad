#!/usr/bin/env python3
"""Align script text to word timestamps and write an ASS subtitle file inside the 4:5 safezone.

The subtitle text comes from the script, not from speech-to-text. Script words without a
match are reported: a long unmatched run means the line was cut from the video (it is left
out of the subtitles), a short one is filled in by interpolation.

inputs
  clips.json    [{"clip": "01", "lines": [["Speaker", "Line text"], ...]}, ...] in film order
  words.json    whisper json made with --word_timestamps True on the text-free cut

example
  subs_align.py clips.json words.json subs.ass --low-clips 24,25 --super "24.6-27.4:Later that afternoon..."
Burn in with:  ffmpeg -i cut.mp4 -vf ass=subs.ass -c:a copy out.mp4
"""
import argparse, difflib, json, re

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('clips'); ap.add_argument('words'); ap.add_argument('out')
ap.add_argument('--offset', type=float, default=0.0, help='seconds to add to every time (for a hook placed before the body)')
ap.add_argument('--max-chars', type=int, default=26)
ap.add_argument('--font', default='Helvetica Neue'); ap.add_argument('--size', type=int, default=66)
ap.add_argument('--margin', type=int, default=540, help='distance of the text bottom from the frame bottom on 1080x1920')
ap.add_argument('--low-margin', type=int, default=380, help='same, for clips where the product is held in the lower half')
ap.add_argument('--low-clips', default='', help='comma-separated clip ids that use the low position')
ap.add_argument('--super', action='append', default=[], help='top text as start-end:text (use \\N for a line break)')
ap.add_argument('--drop-over', type=int, default=4, help='unmatched runs longer than this many words are treated as cut')
a = ap.parse_args()

SAFE_TOP, SAFE_BOTTOM = 285, 1635          # 4:5 centre crop of 1080x1920
assert 1920 - a.low_margin <= SAFE_BOTTOM - 60, 'low position leaves the 4:5 safezone'
N = lambda w: re.sub(r"[^a-z0-9']", '', w.lower().replace('’', "'"))
W = [x for s in json.load(open(a.words))['segments'] for x in s.get('words', [])]
S = [[w, sp, c['clip'], None, None] for c in json.load(open(a.clips)) for sp, line in c['lines'] for w in line.split()]
m = difflib.SequenceMatcher(None, [N(x[0]) for x in S], [N(x['word']) for x in W], autojunk=False)
for i, j, n in m.get_matching_blocks():
    for k in range(n): S[i + k][3] = W[j + k]['start']; S[i + k][4] = W[j + k]['end']

out = []; i = 0
while i < len(S):
    if S[i][3] is None:
        j = i
        while j < len(S) and S[j][3] is None: j += 1
        prev = out[-1][4] if out else 0.0
        nxt = S[j][3] if j < len(S) else prev + 0.4 * (j - i)
        text = ' '.join(x[0] for x in S[i:j])
        if j - i > a.drop_over:
            print(f'CUT   clip {S[i][2]} at {prev:.2f}: "{text}" (left out)')
            if out: out[-1][0] = out[-1][0].rstrip(',') + ('' if out[-1][0][-1] in '.?!' else '.')
        else:
            print(f'FILL  clip {S[i][2]} at {prev:.2f}: "{text}"')
            k = j - i
            for q in range(i, j):
                S[q][3] = prev + (nxt - prev) * (q - i) / k; S[q][4] = prev + (nxt - prev) * (q - i + 1) / k; out.append(S[q])
        i = j
    else:
        out.append(S[i]); i += 1
S = out
L = lambda b: len(' '.join(x[0] for x in b))
chunks = []; buf = []
for x in S:
    if buf:
        p = buf[-1]
        if (x[1] != p[1] or x[2] != p[2] or p[0][-1] in '.?!' or x[3] - p[4] > 0.45
                or L(buf) + 1 + len(x[0]) > a.max_chars or (p[0][-1] == ',' and L(buf) >= 14)):
            chunks.append(buf); buf = []
    buf.append(x)
if buf: chunks.append(buf)
for n in range(1, len(chunks)):            # no orphan words: a short last line borrows from the line before
    p, b = chunks[n - 1], chunks[n]
    same = p[-1][1] == b[0][1] and p[-1][2] == b[0][2] and p[-1][0][-1] not in '.?!,' and b[0][3] - p[-1][4] <= 0.45
    while same and len(p) > 2 and L(b) < L(p) - len(p[-1][0]) - 1 and L([p[-1]] + b) <= a.max_chars:
        b.insert(0, p.pop())

def ts(t):
    t += a.offset
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
low = set(x for x in a.low_clips.split(',') if x)
ev = []
for n, b in enumerate(chunks):
    s = max(0, b[0][3] - 0.05); e = b[-1][4] + 0.3
    if n + 1 < len(chunks): e = min(e, chunks[n + 1][0][3] - 0.05)
    e = max(e, s + 0.45)
    ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},{'SubLow' if b[0][2] in low else 'Sub'},,0,0,0,,{' '.join(x[0] for x in b)}")
for sp in a.super:
    rng, text = sp.split(':', 1); s, e = (float(x) for x in rng.split('-'))
    ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},Super,,0,0,0,,{{\\fad(200,200)}}{text}")
style = "{name},{font},{size},&H00FFFFFF,&H00FFFFFF,{oc},{bc},-1,0,0,0,100,100,0,0,{bs},{ol},{sh},{al},90,90,{mv},1"
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: {style.format(name='Sub', font=a.font, size=a.size, oc='&H00000000', bc='&H80000000', bs=1, ol=5, sh=2, al=2, mv=a.margin)}
Style: {style.format(name='SubLow', font=a.font, size=a.size, oc='&H00000000', bc='&H80000000', bs=1, ol=5, sh=2, al=2, mv=a.low_margin)}
Style: {style.format(name='Super', font=a.font, size=58, oc='&H30202020', bc='&H30202020', bs=3, ol=14, sh=0, al=8, mv=SAFE_TOP + 85)}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(a.out, 'w').write(head + '\n'.join(ev) + '\n')
print(f'{len(chunks)} subtitle lines, longest {max(L(b) for b in chunks)} characters, written to {a.out}')
