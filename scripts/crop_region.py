#!/usr/bin/env python
"""Crop + upscale a region of an image so handwritten notes become readable.

Usage:
  python crop_region.py --src frame.jpg --box 520,330,1000,460 --scale 3 --out crop.png
  python crop_region.py --src frame.jpg --grid 3x3 --outdir crops/   # split into tiles
  python crop_region.py --src frame.jpg --info

Box coordinates are in ORIGINAL pixels: x0,y0,x1,y1 (left, top, right, bottom).
Requires PIL (available through .env_tools/venv site-packages).
"""
import argparse
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter


def load(src):
    img = Image.open(src)
    return img.convert("RGB")


def crop(img, box, scale, sharpen=True):
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.width, x1), min(img.height, y1)
    if x1 <= x0 or y1 <= y0:
        raise ValueError(f"empty box {box} for image {img.width}x{img.height}")
    out = img.crop((x0, y0, x1, y1))
    if scale != 1:
        out = out.resize(
            (int(out.width * scale), int(out.height * scale)), Image.LANCZOS
        )
    if sharpen:
        out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=2))
        out = ImageEnhance.Contrast(out).enhance(1.15)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--box", help="x0,y0,x1,y1 in original pixels")
    ap.add_argument("--grid", help="split into NxM tiles, e.g. 3x3")
    ap.add_argument("--scale", type=float, default=3.0)
    ap.add_argument("--out")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--info", action="store_true")
    args = ap.parse_args()

    img = load(args.src)
    if args.info:
        print(f"{args.src}: {img.width}x{img.height}")
        return

    os.makedirs(args.outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.src))[0]

    if args.grid:
        nx, ny = (int(v) for v in args.grid.lower().split("x"))
        tw, th = img.width // nx, img.height // ny
        for j in range(ny):
            for i in range(nx):
                box = (i * tw, j * th, (i + 1) * tw, (j + 1) * th)
                out = crop(img, box, args.scale)
                p = os.path.join(args.outdir, f"{stem}_r{j}c{i}.png")
                out.save(p)
                print(p)
        return

    if not args.box:
        sys.exit("need --box or --grid")
    box = tuple(int(v) for v in args.box.split(","))
    out = crop(img, box, args.scale)
    p = args.out or os.path.join(args.outdir, f"{stem}_crop.png")
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    out.save(p)
    print(p)


if __name__ == "__main__":
    main()
