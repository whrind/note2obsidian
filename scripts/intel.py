#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
intel.py — 在转写稿 / 讲义文本 / lab 文档里扫「考试情报」。

用法:
    python intel.py <工作目录>                  # 扫课堂转写，找老师强调的内容
    python intel.py <工作目录> --pastpaper      # 扫 lab/讲义，找往年真题与分值
    python intel.py <工作目录> --terms          # 统计高频术语（用于 Glossary 覆盖检查）

为什么单独做这一步：从头读 700 行转写稿不现实，但"exam / important / remember /
don't stop / this table"这几类词一出现，那一行几乎必然是考点。
4330 的 6 条核心考试情报全部来自这一步。
"""
import argparse
import os
import re
import sys
from collections import Counter

# 老师强调型
SIGNAL = [
    "exam", "test", "midterm", "mid-term", "final", "marks", "marking",
    "important", "remember", "note that", "you should know", "don't stop",
    "do not stop", "this table", "let me show you", "be careful",
    "next week", "deadline", "submission", "worth", "marks)",
]
# 往年真题型
PASTPAPER = [
    r"from\s+mid-?term", r"from\s+final", r"from\s+20\d\d",
    r"\(\s*\d+\s*marks?\s*\)", r"\[\s*\d+\s*marks?\s*\]",
    r"past\s*(paper|exam)", r"last\s+year",
]
TS = re.compile(r"\[(\d{2}:\d{2}:\d{2})\]")


def collect(root, exts=(".txt", ".md")):
    out = []
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in {".obsidian", ".git", "png", "media"}]
        for f in fns:
            if f.lower().endswith(exts):
                out.append(os.path.join(dp, f))
    return sorted(out)


def scan_signals(files, patterns, flags=re.I):
    hits = []
    rx = [re.compile(p, flags) for p in patterns]
    for p in files:
        try:
            lines = open(p, encoding="utf8", errors="replace").read().splitlines()
        except OSError:
            continue
        for i, ln in enumerate(lines):
            if any(r.search(ln) for r in rx):
                hits.append((os.path.relpath(p, os.path.dirname(p)), i + 1, ln.strip()))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work_dir")
    ap.add_argument("--pastpaper", action="store_true")
    ap.add_argument("--terms", action="store_true")
    ap.add_argument("--max", type=int, default=60)
    a = ap.parse_args()

    root = os.path.abspath(a.work_dir)
    files = collect(root)
    if not files:
        print(f"[FATAL] {root} 下没有 .txt/.md", file=sys.stderr)
        return 2

    if a.pastpaper:
        print(f"# 往年真题扫描（{len(files)} 个文件）\n")
        hits = scan_signals(files, PASTPAPER)
        if not hits:
            print("未发现 'From mid-term' / 'N marks' 之类的标记。")
            print("提示：也检查 docx 的 word/media/ 图片——真题有时只以图片形式存在。")
        for f, ln, txt in hits[:a.max]:
            print(f"- `{f}:{ln}`  {txt[:160]}")
        return 0

    if a.terms:
        print(f"# 高频术语统计（{len(files)} 个文件）\n")
        cnt = Counter()
        for p in files:
            txt = open(p, encoding="utf8", errors="replace").read()
            for m in re.findall(r"\b([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){0,2})\b", txt):
                cnt[m] += 1
        for term, n in cnt.most_common(80):
            print(f"{n:5d}  {term}")
        print("\n提示：出现 ≥3 次但 Glossary 里没有的，就是覆盖缺口。")
        return 0

    print(f"# 课堂强调扫描（{len(files)} 个文件）\n")
    hits = scan_signals(files, SIGNAL)
    if not hits:
        print("未命中。可能是：① 转写语言不匹配 ② 关键词表需要扩充")
    cur = None
    for f, ln, txt in hits[:a.max]:
        if f != cur:
            print(f"\n## {f}")
            cur = f
        print(f"- `{ln:4d}` {txt[:180]}")
    print(f"\n共 {len(hits)} 条命中。逐条回原文核对上下文，再决定哪些写进 Exam Intel。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
