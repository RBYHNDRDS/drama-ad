#!/usr/bin/env python3
"""Make a transparent hook-text overlay PNG for the first seconds of the ad.

Usage:
  uv run --python 3.11 --with pillow python overlay.py <out.png> --style yellow|sticker \\
      --line "text" [--line "text2"] [--y 215] [--width 720 --height 1280] [--font <ttf/ttc>]

Styles:
  yellow   up to two centred lines, demi-bold, 36 px, yellow with a thin black stroke
           (line spacing 50 px).
  sticker  first line: white heavy caps on a red rounded box; second line: dark caps on
           a white rounded box under it; each auto-shrunk to at most 600 px wide.
           (give the text in capitals yourself; it is drawn as written)
--y is the top of the first line (default 215). Keep hook text small, max two lines and
inside the platform safe zone. Font: --font path, default Avenir Next if present, else
Helvetica, else the Pillow default font (weights are then not available).
Use the PNG as the "variants" entry in final.json.
"""
import argparse
import os
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('out')
ap.add_argument('--style', choices=['yellow', 'sticker'], required=True)
ap.add_argument('--line', action='append', required=True)
ap.add_argument('--y', type=int, default=215)
ap.add_argument('--width', type=int, default=720)
ap.add_argument('--height', type=int, default=1280)
ap.add_argument('--font')
a = ap.parse_args()
if len(a.line) > 2:
    sys.exit('at most two --line values')

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = a.width, a.height
FONT = a.font
if not FONT:
    for f in ('/System/Library/Fonts/Avenir Next.ttc', '/System/Library/Fonts/Helvetica.ttc',
              '/System/Library/Fonts/Supplemental/Arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f):
            FONT = f
            break


def font(size, want):
    if not FONT:
        try:
            return ImageFont.load_default(size)
        except TypeError:
            return ImageFont.load_default()
    for i in range(14):
        try:
            f = ImageFont.truetype(FONT, size, index=i)
            if f.getname()[1].lower() == want.lower():
                return f
        except Exception:
            break
    return ImageFont.truetype(FONT, size)


im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)


def fit(text, want, size, maxw=600):
    while True:
        f = font(size, want)
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        if r - l <= maxw or size <= 20:
            return f
        size -= 1


def box(text, f, y, fill, col, padx=22, pady=13):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    w, h = r - l, b - t
    x0 = (W - w) / 2 - padx
    d.rounded_rectangle([x0, y, x0 + w + 2 * padx, y + h + 2 * pady], radius=14, fill=fill)
    d.text(((W - w) / 2 - l, y + pady - t), text, font=f, fill=col)
    return y + h + 2 * pady


if a.style == 'sticker':
    y = box(a.line[0], fit(a.line[0], 'Heavy', 44), a.y, (226, 52, 62, 255), (255, 255, 255, 255))
    if len(a.line) > 1:
        box(a.line[1], fit(a.line[1], 'Bold', 36), y + 10, (255, 255, 255, 255), (20, 20, 20, 255))
else:
    f = font(36, 'Demi Bold')
    for j, line in enumerate(a.line):
        l, t, r, b = d.textbbox((0, 0), line, font=f)
        d.text(((W - (r - l)) / 2 - l, a.y + j * 50), line, font=f, fill=(255, 212, 0, 255),
               stroke_width=3, stroke_fill=(0, 0, 0, 255))
im.save(a.out)
print('wrote', a.out, a.style, 'font:', FONT)
