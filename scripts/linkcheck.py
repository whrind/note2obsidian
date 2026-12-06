#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
linkcheck.py — 校验 Obsidian 笔记里的 [[wikilink]] 与 ![[图片]] 是否都能解析。

用法:
    python linkcheck.py <obsidian_notes 目录>

输出:
    ALL LINKS OK          —— 全部可解析
    MISSING: <目标> <- <来自哪些文件>

规则:
    - 链接按「文件名（不含扩展名）」匹配，Obsidian 就是这种行为
    - [[目标|显示文本]] 只看竖线左边
    - 图片 ![[x.png]] 会同时试 x.png 与 x
"""
import os
import re
import sys
import glob

LINK = re.compile(r"\[\[([^\]|#]+)")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(root):
        print(f"[FATAL] 不是目录: {root}", file=sys.stderr)
        return 2

    names = set()
    for p in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(p):
            b = os.path.basename(p)
            names.add(b)
            names.add(os.path.splitext(b)[0])

    missing = {}
    mds = glob.glob(os.path.join(root, "**", "*.md"), recursive=True)
    for p in mds:
        txt = open(p, encoding="utf8", errors="replace").read()
        for m in LINK.findall(txt):
            m = m.strip()
            if m and m not in names:
                missing.setdefault(m, set()).add(os.path.basename(p))

    print(f"md files: {len(mds)}")
    if not missing:
        print("ALL LINKS OK")
        return 0
    print("MISSING:")
    for k, v in sorted(missing.items()):
        print(f"  {k}  <-  {', '.join(sorted(v))[:100]}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
