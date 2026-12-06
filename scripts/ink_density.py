#!/usr/bin/env python
"""Rank lecture frames by handwritten-annotation density, so no board note is missed.

Why: a lecture produces 40-60 frames but only some carry handwriting. Reading all of
them is expensive; reading none of them loses the highest-value content. This tool
ranks by coloured-ink pixel share so you can read the top-N and prove coverage.

Usage:
  python ink_density.py <frames_dir> [--top 20] [--color red] [--json out.json]
  python ink_density.py <frames_dir> --all          # print every frame, sorted
  python ink_density.py <frames_dir> --dupes        # flag near-identical frames

Colors:
  red    highlighter/pen red     (R high, G low, B low)
  blue   blue pen / annotations  (B high, R low)
  any    any saturated non-grey ink

Output columns:
  score   percentage of the frame covered by that ink colour (0-100)
  frac    same, but restricted to the slide area (excludes webcam strip)
"""
import argparse
import json
import os
import sys

from PIL import Image

# Frames are 1280x720 screen captures with the lecturer's webcam in a corner.
# Ignore the right 18% and top 4% where the browser chrome / camera sits.
SKIP_RIGHT = 0.18
SKIP_TOP = 0.04


WORK_W = 400  # downscale for speed; ink share is scale-invariant


def ink_masks(data, w, h):
    """Count coloured-ink pixels over the slide area (webcam strip excluded)."""
    red = blue = any_ink = total = 0
    x_hi = int(w * (1 - SKIP_RIGHT))
    y_lo = int(h * SKIP_TOP)
    for y in range(y_lo, h):
        base = y * w
        for x in range(x_hi):
            r, g, b = data[base + x]
            total += 1
            mx, mn = max(r, g, b), min(r, g, b)
            # saturated enough to be pen ink, not a grey UI element
            if mx - mn < 55 or mx < 90:
                continue
            any_ink += 1
            if r > 110 and r > g * 1.45 and r > b * 1.45:
                red += 1
            elif b > 110 and b > r * 1.3 and b > g * 1.05:
                blue += 1
    return {"red": red, "blue": blue, "any": any_ink, "total": total}


def analyse(path):
    img = Image.open(path).convert("RGB")
    if img.width > WORK_W:
        h = max(1, round(img.height * WORK_W / img.width))
        img = img.resize((WORK_W, h), Image.BILINEAR)
    w, h = img.size
    counts = ink_masks(list(img.getdata()), w, h)
    t = max(1, counts["total"])
    return {k: round(100.0 * counts[k] / t, 3) for k in ("red", "blue", "any")}


def dhash(path, size=8):
    img = Image.open(path).convert("L").resize((size + 1, size), Image.LANCZOS)
    px = img.load()
    bits = 0
    for y in range(size):
        for x in range(size):
            bits = (bits << 1) | (1 if px[x, y] > px[x + 1, y] else 0)
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--top", type=int, default=0, help="show only top N by chosen colour")
    ap.add_argument("--color", default="any", choices=["red", "blue", "any"])
    ap.add_argument("--json")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dupes", action="store_true", help="flag frames with identical content")
    args = ap.parse_args()

    files = sorted(
        os.path.join(args.dir, f)
        for f in os.listdir(args.dir)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    if not files:
        sys.exit(f"no images in {args.dir}")

    rows = []
    for f in files:
        s = analyse(f)
        s["file"] = os.path.basename(f)
        rows.append(s)

    rows.sort(key=lambda r: -r[args.color])

    if args.dupes:
        seen = []
        for r in rows:
            h = dhash(os.path.join(args.dir, r["file"]))
            dup_of = next((n for n, hh in seen if hamming(h, hh) <= 3), None)
            r["dup_of"] = dup_of
            if dup_of is None:
                seen.append((r["file"], h))
        for r in rows:
            if r["dup_of"]:
                print(f"DUP  {r['file']:<28} == {r['dup_of']}")

    limit = args.top or (len(rows) if args.all else 25)
    print(f"{'file':<30} {'red%':>7} {'blue%':>7} {'any%':>7}")
    print("-" * 55)
    for r in rows[:limit]:
        print(f"{r['file']:<30} {r['red']:>7.3f} {r['blue']:>7.3f} {r['any']:>7.3f}")

    zeros = [r["file"] for r in rows if r["any"] < 0.05]
    print(f"\n{len(rows)} frames, {len(zeros)} with <0.05% ink (blank/slide-only)")
    print(f"top-{limit} cumulative ink = "
          f"{sum(r['any'] for r in rows[:limit]):.1f}% of total "
          f"{sum(r['any'] for r in rows):.1f}%")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=1)
        print(f"wrote {args.json}")


if __name__ == "__main__":
    main()
