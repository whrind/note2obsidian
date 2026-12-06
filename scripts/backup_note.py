#!/usr/bin/env python
"""Timestamped note backups with 3-version rotation.

Why: notes get rewritten in place, and a bad rewrite destroys the previous good
version. This keeps the last N snapshots of each file under `_legacy/`, named
`<stem>__YYYYMMDD-HHMMSS.md`, and silently drops the oldest when N is exceeded.

Usage:
  python backup_note.py "<file>" ...                 # back up one or more files
  python backup_note.py "<file>" --keep 5            # keep 5 versions
  python backup_note.py "<file>" --list              # show stored versions
  python backup_note.py "<file>" --dry-run           # show what would happen
  python backup_note.py --dir _legacy "<file>"       # custom backup directory

Rules:
  * If the current content already equals the newest snapshot, nothing is copied
    (so running it twice does not burn a slot).
  * Rotation is per stem: `U08 CNN Principles__*.md` are pruned together.
  * Timestamps come from the file's mtime, not "now", so a stale file that is
    only being archived keeps its true date.
"""
import argparse
import glob
import hashlib
import os
import shutil
import sys
import time


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def versions(directory, stem):
    pattern = os.path.join(directory, f"{stem}__*.md")
    return sorted(glob.glob(pattern))


def stamp(path):
    return time.strftime("%Y%m%d-%H%M%S", time.localtime(os.path.getmtime(path)))


def backup(src, directory, keep, dry):
    src = os.path.abspath(src)
    if not os.path.isfile(src):
        print(f"SKIP  {src}  (not a file)")
        return 0
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(directory, exist_ok=True)

    existing = versions(directory, stem)
    cur = digest(src)

    if existing:
        newest = existing[-1]
        if digest(newest) == cur:
            print(f"SKIP  {stem}  (identical to {os.path.basename(newest)})")
            prune(directory, stem, keep, dry)
            return 0

    # avoid clobbering an existing snapshot with the same second
    ts = stamp(src)
    dest = os.path.join(directory, f"{stem}__{ts}.md")
    n = 1
    while os.path.exists(dest):
        dest = os.path.join(directory, f"{stem}__{ts}-{n}.md")
        n += 1

    if dry:
        print(f"WOULD {os.path.basename(dest)}")
    else:
        shutil.copy2(src, dest)
        print(f"SAVE  {os.path.basename(dest)}  ({os.path.getsize(dest):,} bytes)")

    prune(directory, stem, keep, dry)
    return 1


def prune(directory, stem, keep, dry):
    files = versions(directory, stem)
    if len(files) <= keep:
        return
    for old in files[: len(files) - keep]:
        if dry:
            print(f"WOULD DELETE {os.path.basename(old)}")
        else:
            os.remove(old)
            print(f"DROP  {os.path.basename(old)}  (kept newest {keep})")


def show(directory, stem):
    files = versions(directory, stem)
    if not files:
        print(f"no snapshots for {stem} in {directory}")
        return
    print(f"{stem}: {len(files)} snapshot(s) in {directory}")
    for i, f in enumerate(files):
        tag = "newest" if i == len(files) - 1 else ("oldest" if i == 0 else "")
        print(f"  {os.path.basename(f):<60} {os.path.getsize(f):>8,} B  {tag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--dir", default="_legacy")
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    total = 0
    for f in args.files:
        stem = os.path.splitext(os.path.basename(f))[0]
        if args.list:
            show(args.dir, stem)
        else:
            total += backup(f, args.dir, args.keep, args.dry_run)
    if not args.list:
        print(f"\n{total} snapshot(s) written, keep={args.keep}, dir={args.dir}")


if __name__ == "__main__":
    main()
