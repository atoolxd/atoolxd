"""Turn a photo into the ASCII portrait used on the hero card (data/portrait.txt).

Run locally, once:  python scripts/make_portrait.py <photo.jpg>
Needs Pillow + numpy (not installed in CI). The photo itself is never committed;
only the ASCII output is.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

RAMP = " .:-=+*#%@"
CROP = (220, 450, 740, 970)  # head + shoulders on the 960x1280 photo; keeps the people on the right out
HEAD = (131, 15, 381, 345)  # head ellipse, crop coordinates
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "portrait.txt")


def to_ascii(img, cols, rows):
    g = ImageOps.autocontrast(img.convert("L")).resize((cols, rows), Image.Resampling.LANCZOS)
    idx = np.rint(np.asarray(g, dtype=np.float32) / 255 * (len(RAMP) - 1)).astype(int)
    return ["".join(RAMP[i] for i in row) for row in idx]


def prepare(photo):
    img = ImageOps.exif_transpose(Image.open(photo)).convert("L").crop(CROP)
    # bust-shaped mask (head + shoulders, in crop coordinates) so the busy background drops to black
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse(HEAD, fill=255)
    draw.ellipse((-80, 260, 600, 940), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(10))
    subject = ImageOps.equalize(img, mask=mask).filter(ImageFilter.UnsharpMask(radius=4, percent=160, threshold=2))
    out = Image.composite(subject, Image.new("L", img.size, 0), mask)
    # dim everything but the head so the face is the brightest, most legible part
    weight = Image.new("L", img.size, 160)
    ImageDraw.Draw(weight).ellipse(HEAD, fill=255)
    return ImageChops.multiply(out, weight.filter(ImageFilter.GaussianBlur(25)))


def main(photo, out=OUT):
    lines = to_ascii(prepare(photo), cols=96, rows=52)  # 96x52 keeps the crop square at Geist Mono's 0.55 char aspect
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
