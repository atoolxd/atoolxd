"""Turn a photo into the ASCII portrait used on the hero card (data/portrait.txt).

Run locally, once:  python scripts/make_portrait.py <photo.jpg>
Needs Pillow + numpy (not installed in CI). The photo itself is never committed;
only the ASCII output is.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from render_cards import PORTRAIT, PORTRAIT_TONES, ROOT

CROP = (270, 445, 700, 875)  # head + shoulders on the 960x1280 photo; right edge stays clear of the people at x >= 770
# hand-traced outline of hair, hood and shoulders (photo coordinates): everything outside is background
SILHOUETTE = [(200, 990), (200, 850), (230, 800), (275, 760), (300, 740), (318, 715), (325, 690), (345, 660),
              (362, 640), (360, 600), (365, 570), (380, 535), (405, 505), (440, 487), (475, 480), (510, 483),
              (545, 497), (575, 525), (592, 565), (598, 600), (596, 615), (580, 628), (575, 640), (575, 680),
              (580, 692), (588, 702), (620, 712), (660, 718), (700, 732), (735, 760), (760, 800), (760, 990)]
HEAD = (85, 30, 335, 345)  # face + hair ellipse, crop coordinates
COLS, ROWS = 120, 72  # square crop at 0.6em x 1em cells
OUT = os.path.join(ROOT, "data", "portrait.txt")


def blur(a, s):
    r = int(3 * s)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s))
    k /= k.sum()
    h, w = a.shape
    t = np.pad(a, ((0, 0), (r, r)), mode="edge")
    a = sum(k[i] * t[:, i:i + w] for i in range(2 * r + 1))
    t = np.pad(a, ((r, r), (0, 0)), mode="edge")
    return sum(k[i] * t[i:i + h] for i in range(2 * r + 1))


def bilateral(a, r=4, ss=3.0, sr=0.08):
    # edge-preserving smooth: kills skin/fabric texture (which turns into glyph noise) but keeps eyes, brows, jaw
    h, w = a.shape
    p = np.pad(a, r, mode="edge")
    num, den = np.zeros_like(a), np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = p[r + dy:r + dy + h, r + dx:r + dx + w]
            wt = np.exp(-(dx * dx + dy * dy) / (2 * ss * ss) - (sh - a) ** 2 / (2 * sr * sr))
            num += wt * sh
            den += wt
    return num / den


def glyph_brightness():
    """How bright each PORTRAIT glyph reads on the card: ink coverage of a 0.6em x 1em cell x its tone's luminance."""
    font = ImageFont.truetype(os.path.join(ROOT, "fonts", "geistmono-400.woff"), 100)
    out = []
    for ch, tone in zip(PORTRAIT, PORTRAIT_TONES):
        cell = Image.new("L", (60, 100), 0)
        ImageDraw.Draw(cell).text((0, 78), ch, font=font, fill=255, anchor="ls")
        r, g, b = (int(tone[i:i + 2], 16) / 255 for i in (1, 3, 5))
        out.append(np.asarray(cell).mean() / 255 * (0.2126 * r + 0.7152 * g + 0.0722 * b))
    return np.array(out) / max(out)


def to_ascii(img, mask, cols, rows):
    """img: tone (L), mask: subject (L). Every subject cell gets a glyph, so dark hair still draws the outline."""
    g, m = (np.asarray(x.resize((cols, rows), Image.Resampling.BOX), dtype=np.float32) / 255 for x in (img, mask))
    level = np.abs(g[..., None] - glyph_brightness()).argmin(-1)
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
    inside = m > np.tile(bayer, (rows // 4 + 1, cols // 4 + 1))[:rows, :cols]  # dithered cut: faded edges dissolve
    return ["".join(PORTRAIT[k] if keep else " " for k, keep in zip(lr, ir)) for lr, ir in zip(level, inside)]


def prepare(photo):
    img = ImageOps.exif_transpose(Image.open(photo)).convert("L")
    outline = Image.new("L", img.size, 0)
    ImageDraw.Draw(outline).polygon(SILHOUETTE, fill=255)
    mask = np.asarray(outline.filter(ImageFilter.GaussianBlur(2)).crop(CROP), dtype=np.float32) / 255
    s = np.asarray(img.crop(CROP), dtype=np.float32) / 255
    for _ in range(2):
        s = bilateral(s)
    lo, hi = np.percentile(s[mask > 0.5], (3, 97))  # stretch over the subject only, not the background
    tone = np.clip((s - lo) / (hi - lo), 0, 1) ** 0.8  # lift mid-tones: small glyphs read darker than their ink
    tone -= 0.45 * np.clip((blur(s, 8) - blur(s, 2)) / 0.16, 0, 1)  # deepen thin dark features cell averaging washes out
    # the tan hoodie is as light as skin: dim everything outside the head so the face stays the brightest part
    focus = Image.new("L", outline.size, 0).crop(CROP)
    ImageDraw.Draw(focus).ellipse(HEAD, fill=255)
    tone *= 0.5 + 0.5 * np.asarray(focus.filter(ImageFilter.GaussianBlur(25)), dtype=np.float32) / 255
    y = np.linspace(0, 1, s.shape[0])[:, None]
    x = np.linspace(0, 1, s.shape[1])[None, :]
    # shoulders dissolve before the crop's left, right and bottom edges instead of being cut off there
    fade = np.clip((1 - y) / 0.18, 0, 1) * np.clip(x / 0.1, 0, 1) * np.clip((1 - x) / 0.12, 0, 1)
    as_img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return as_img(tone * mask * fade), as_img(mask * fade)


def main(photo, out=OUT):
    lines = to_ascii(*prepare(photo), cols=COLS, rows=ROWS)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
