#!/usr/bin/env python
"""Detect handwritten-ink clusters in a lecture frame and emit high-zoom tiles.

Why: reading handwriting off a full 1280x720 frame is unreliable. Small letter
clusters get dropped ("Strong" read as "Strog"), and handwriting written over
large printed text fuses with it ("salary" over the slide title "classification"
looked like a crossed-out word). Guessing crop coordinates is also slow and
error-prone. This tool finds every ink cluster for you and upscales each one.

Usage:
  python board_tiles.py --src frame.jpg --outdir tiles/            # all clusters
  python board_tiles.py --src frame.jpg --outdir tiles/ --color red
  python board_tiles.py --src frame.jpg --list                     # just the boxes
  python board_tiles.py --src frame.jpg --box 600,340,1280,475 --scale 8 --out one.png

Output: one PNG per cluster, named <frame>_t<NN>_x<X>y<Y>.png, plus a printed
table of coordinates so you can re-crop a single region tighter if needed.
"""
import argparse
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter

SKIP_RIGHT = 0.18   # webcam strip
SKIP_TOP = 0.04     # browser chrome
MIN_PIXELS = 8      # ignore specks (letters at half resolution are small)
PAD = 6             # padding around each cluster, in original pixels


def ink_mask(img, color):
    """Return a boolean list (row-major) marking ink pixels, at reduced size."""
    w, h = img.size
    px = list(img.getdata())
    mask = bytearray(w * h)
    x_hi = int(w * (1 - SKIP_RIGHT))
    y_lo = int(h * SKIP_TOP)
    for y in range(y_lo, h):
        base = y * w
        for x in range(x_hi):
            r, g, b = px[base + x]
            mx, mn = max(r, g, b), min(r, g, b)
            if mx - mn < 55 or mx < 90:
                continue
            if color == "red":
                ok = r > 110 and r > g * 1.45 and r > b * 1.45
            elif color == "blue":
                ok = b > 110 and b > r * 1.3 and b > g * 1.05
            else:
                ok = True
            if ok:
                mask[base + x] = 1
    return mask, w, h


def components(mask, w, h):
    """8-connected components over the mask. Returns list of (x0,y0,x1,y1,count)."""
    seen = bytearray(w * h)
    out = []
    for start in range(w * h):
        if not mask[start] or seen[start]:
            continue
        stack = [start]
        seen[start] = 1
        x0 = x1 = start % w
        y0 = y1 = start // w
        n = 0
        while stack:
            i = stack.pop()
            n += 1
            x, y = i % w, i // w
            if x < x0: x0 = x
            if x > x1: x1 = x
            if y < y0: y0 = y
            if y > y1: y1 = y
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if nx < 0 or nx >= w:
                        continue
                    j = ny * w + nx
                    if mask[j] and not seen[j]:
                        seen[j] = 1
                        stack.append(j)
        if n >= MIN_PIXELS:
            out.append((x0, y0, x1, y1, n))
    return out


def merge(boxes, gap):
    """Merge boxes that are within `gap` pixels — a word is many components."""
    boxes = [list(b) for b in boxes]
    changed = True
    while changed:
        changed = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if (a[0] - gap <= b[2] and b[0] - gap <= a[2] and
                        a[1] - gap <= b[3] and b[1] - gap <= a[3]):
                    boxes[i] = [min(a[0], b[0]), min(a[1], b[1]),
                                max(a[2], b[2]), max(a[3], b[3]), a[4] + b[4]]
                    boxes.pop(j)
                    changed = True
                    break
            if changed:
                break
    return boxes


def crop_zoom(img, box, scale, pad=PAD):
    x0, y0, x1, y1 = box
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(img.width, x1 + pad), min(img.height, y1 + pad)
    out = img.crop((x0, y0, x1, y1))
    if scale != 1:
        out = out.resize((int(out.width * scale), int(out.height * scale)), Image.LANCZOS)
    out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=2))
    return ImageEnhance.Contrast(out).enhance(1.18)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--outdir", default="tiles")
    ap.add_argument("--color", default="red", choices=["red", "blue", "any"])
    ap.add_argument("--scale", type=float, default=6.0)
    ap.add_argument("--gap", type=int, default=14, help="merge boxes closer than this")
    ap.add_argument("--min-width", type=int, default=30, help="drop clusters narrower than this")
    ap.add_argument("--box", help="crop one explicit box instead of detecting")
    ap.add_argument("--out")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    img = Image.open(args.src).convert("RGB")

    if args.box:
        box = tuple(int(v) for v in args.box.split(","))
        out = crop_zoom(img, box, args.scale, pad=0)
        p = args.out or os.path.join(args.outdir, "crop.png")
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        out.save(p)
        print(p)
        return

    # cluster at reduced resolution, then map back to the original
    k = 0.5
    small = img.resize((int(img.width * k), int(img.height * k)), Image.BILINEAR)
    mask, w, h = ink_mask(small, args.color)
    boxes = merge(components(mask, w, h), int(args.gap * k))
    boxes = [b for b in boxes if (b[2] - b[0]) >= args.min_width * k]
    boxes.sort(key=lambda b: (b[1], b[0]))

    os.makedirs(args.outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.src))[0]

    print(f"{'#':>3}  {'x0,y0,x1,y1':<24} {'w':>4} {'h':>4}  file")
    for i, b in enumerate(boxes):
        X = [int(v / k) for v in b[:4]]
        name = f"{stem}_t{i:02d}_x{X[0]}y{X[1]}.png"
        print(f"{i:>3}  {str(tuple(X)):<24} {X[2]-X[0]:>4} {X[3]-X[1]:>4}  {name}")
        if not args.list:
            crop_zoom(img, X, args.scale).save(os.path.join(args.outdir, name))

    if not boxes:
        print("no ink clusters found — try --color any or lower --min-width")
    elif not args.list:
        print(f"\n{len(boxes)} tiles -> {args.outdir}/  (scale x{args.scale})")
        print("Read each tile individually; do not infer a word from the full frame.")


if __name__ == "__main__":
    main()
