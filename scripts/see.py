"""Crop a saved church book scan for reading. Coordinates are in original pixels."""

import argparse
import re
from pathlib import Path

from PIL import Image, ImageOps

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("output", type=Path, help="new JPEG file")
parser.add_argument("area", nargs="?", default="A", help="A, L, R or WIDTHxHEIGHT+X+Y")
parser.add_argument("--width", type=int, default=1500)
args = parser.parse_args()
if args.width < 1:
    parser.error("width must be positive")
with Image.open(args.image) as original:
    page = ImageOps.exif_transpose(original)
    width, height = page.size
    half = (width * 53 + 99) // 100
    if args.area == "L":
        box = (0, 0, half, height)
    elif args.area == "R":
        box = (width - half, 0, width, height)
    elif args.area == "A":
        box = (0, 0, width, height)
    elif match := re.fullmatch(r"(\d+)x(\d+)\+(\d+)\+(\d+)", args.area):
        w, h, x, y = map(int, match.groups())
        if not (w and h and x + w <= width and y + h <= height):
            parser.error(f"crop outside the {width}x{height} page")
        box = (x, y, x + w, y + h)
    else:
        parser.error("expected A, L, R or WIDTHxHEIGHT+X+Y")
    crop = page.crop(box).convert("RGB")
    size = (args.width, max(1, round(args.width * crop.height / crop.width)))
    result = crop.resize(size, Image.Resampling.LANCZOS)
    with args.output.open("xb") as file:
        result.save(file, format="JPEG", quality=90)
print(args.output)
