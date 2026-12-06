#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
probe.py — 课程素材侦察。只读，不改任何文件。

用法:
    python probe.py <课程目录> [--ffmpeg <ffmpeg路径>]

输出:
    1. 按类型统计（PDF / docx / pptx / 视频 / 其他）
    2. 每个 PDF 的页数、总字符、平均字符/页、含图页数、纯图页数
    3. 每个视频的时长与码率（需要 ffmpeg；没有则跳过）
    4. 末尾给出判据提示（字符密度低 → 必须看图，等等）

依赖: pymupdf（可选，缺失时只统计文件大小）
"""
import argparse
import os
import re
import subprocess
import sys

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf  # 兼容旧名
    except ImportError:
        pymupdf = None

PDF_EXT = {".pdf"}
DOC_EXT = {".docx", ".doc", ".pptx", ".ppt"}
VID_EXT = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
AUD_EXT = {".mp3", ".wav", ".m4a"}


def human(nbytes):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def probe_pdf(path):
    d = pymupdf.open(path)
    total = 0
    img_pages = 0
    empty_pages = 0
    for pg in d:
        t = pg.get_text().strip()
        total += len(t)
        if not t:
            empty_pages += 1
        if pg.get_images():
            img_pages += 1
    n = max(d.page_count, 1)
    return {
        "pages": d.page_count,
        "chars": total,
        "avg": total // n,
        "img_pages": img_pages,
        "empty_pages": empty_pages,
    }


def probe_video(path, ffmpeg):
    if not ffmpeg:
        return None
    try:
        r = subprocess.run([ffmpeg, "-hide_banner", "-i", path],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        s = r.stderr
        dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+)", s)
        br = re.search(r"bitrate:\s*(\d+)\s*kb/s", s)
        res = re.search(r"(\d{3,4})x(\d{3,4})", s)
        if not dur:
            return None
        h, m, sec = map(int, dur.groups())
        return {
            "minutes": h * 60 + m + sec / 60,
            "kbps": int(br.group(1)) if br else None,
            "res": f"{res.group(1)}x{res.group(2)}" if res else None,
        }
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg 可执行文件路径")
    a = ap.parse_args()

    root = os.path.abspath(a.course_dir)
    if not os.path.isdir(root):
        print(f"[FATAL] 不是目录: {root}", file=sys.stderr)
        return 2

    pdfs, docs, vids, auds, others = [], [], [], [], []
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in {".obsidian", ".git", "node_modules"}]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            ext = os.path.splitext(fn)[1].lower()
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            total_size += sz
            rel = os.path.relpath(p, root)
            if ext in PDF_EXT:
                pdfs.append((rel, p, sz))
            elif ext in DOC_EXT:
                docs.append((rel, p, sz))
            elif ext in VID_EXT:
                vids.append((rel, p, sz))
            elif ext in AUD_EXT:
                auds.append((rel, p, sz))
            else:
                others.append((rel, p, sz))

    print("=" * 72)
    print(f"课程目录: {root}")
    print(f"总体积: {human(total_size)}")
    print(f"PDF {len(pdfs)} · 文档 {len(docs)} · 视频 {len(vids)} · 音频 {len(auds)} · 其他 {len(others)}")
    print("=" * 72)

    if pdfs:
        print("\n## PDF")
        print(f"{'文件':44s} {'页':>4s} {'字符':>7s} {'字符/页':>7s} {'含图页':>6s} {'纯图页':>6s}")
        print("-" * 84)
        low_density = 0
        img_heavy = 0
        for rel, p, _ in sorted(pdfs):
            if pymupdf is None:
                print(f"{rel[:44]:44s}  (未安装 pymupdf，跳过统计)")
                continue
            try:
                st = probe_pdf(p)
            except Exception as e:
                print(f"{rel[:44]:44s}  [ERR] {e}")
                continue
            print(f"{rel[:44]:44s} {st['pages']:4d} {st['chars']:7d} "
                  f"{st['avg']:7d} {st['img_pages']:6d} {st['empty_pages']:6d}")
            if st["avg"] < 150:
                low_density += 1
            if st["pages"] and st["img_pages"] / st["pages"] > 0.8:
                img_heavy += 1
        if low_density or img_heavy:
            print()
        if low_density:
            print(f"  ⚠ {low_density} 份 PDF 平均字符/页 < 150 —— 正文只有 bullet，内容在图里")
        if img_heavy:
            print(f"  ⚠ {img_heavy} 份 PDF 超过 80% 的页面含图 —— Phase 3 必须逐页看图，"
                  f"不能只读文字")

    if docs:
        print("\n## 文档（docx/pptx）")
        for rel, _, sz in sorted(docs):
            print(f"  {rel[:60]:60s} {human(sz):>10s}")
        print("  ⚠ docx/pptx 一定要提取 word/media/ 或 ppt/media/ —— 图里的表文本提取不到")

    if vids:
        print("\n## 视频")
        total_min = 0
        for rel, p, sz in sorted(vids):
            info = probe_video(p, a.ffmpeg)
            if info:
                total_min += info["minutes"]
                print(f"  {rel[:52]:52s} {info['minutes']:6.1f} min  "
                      f"{info['kbps'] or '?'} kb/s  {info['res'] or '?'}")
            else:
                print(f"  {rel[:52]:52s} {human(sz):>10s}  (无 ffmpeg，时长未知)")
        if total_min:
            print(f"\n  合计约 {total_min/60:.1f} 小时")
            if total_min > 480:
                print("  ⚠ 超过 8 小时 —— 不要全转写，只挑高优先级讲，其余靠 PDF")

    if others:
        print("\n## 其他")
        for rel, _, sz in sorted(others)[:20]:
            print(f"  {rel[:60]:60s} {human(sz):>10s}")
        if len(others) > 20:
            print(f"  … 另有 {len(others)-20} 个")

    print("\n" + "=" * 72)
    print("下一步：")
    print("  1) 若有 lab/ 目录 → 立刻 extract.py --docx，搜 'From Mid-term' / 'marks'")
    print("  2) extract.py --all 提取 PDF 文本+PNG")
    print("  3) asr_batch.sh 批量转写（记得传领域 prompt）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
