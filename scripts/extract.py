#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
extract.py — 从 PDF / docx / pptx 里抽出「文字 + 图片」。

用法:
    python extract.py <课程目录> --all
    python extract.py <课程目录> --pdf [--dpi 130] [--out DIR]
    python extract.py <课程目录> --docx

产物（默认 out = <课程目录>/_work）:
    _work/<TAG>.txt                 每页带 "===== PAGE N =====" 标记
    _work/png/<TAG>/pNN.png         全页渲染
    _work/docx/<文件名>.txt         docx/pptx 正文
    _work/media/<文件名>/imageN.*   嵌入图片（这一步最容易被漏掉）

TAG 规则: 文件名里有 "Lecture 3" / "L03" → L03；否则用清理过的文件名。

依赖: pymupdf（仅 --pdf 需要）
"""
import argparse
import os
import re
import sys
import zipfile

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None


def make_tag(fn):
    stem = os.path.splitext(fn)[0]
    m = re.search(r"(?:Lecture|Lec|L)\s*[_\-]?\s*(\d{1,2})", stem, re.I)
    if m:
        return f"L{int(m.group(1)):02d}"
    m = re.search(r"(\d{1,2})", stem)
    if m and len(stem) < 40:
        return f"L{int(m.group(1)):02d}"
    return re.sub(r"[^\w\-.]+", "_", stem)[:40]


def do_pdf(root, out, dpi):
    if pymupdf is None:
        print("[SKIP] 未安装 pymupdf，无法处理 PDF。pip install pymupdf", file=sys.stderr)
        return
    pdfs = []
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in {".obsidian", ".git", "_work"}]
        pdfs += [os.path.join(dp, f) for f in fns if f.lower().endswith(".pdf")]
    if not pdfs:
        print("[pdf] 没找到 PDF")
        return
    os.makedirs(os.path.join(out, "png"), exist_ok=True)
    print(f"\n## PDF ({len(pdfs)} 份)")
    for p in sorted(pdfs):
        tag = make_tag(os.path.basename(p))
        d = pymupdf.open(p)
        imgdir = os.path.join(out, "png", tag)
        os.makedirs(imgdir, exist_ok=True)
        lines, per_page = [], []
        for i, pg in enumerate(d, start=1):
            t = pg.get_text()
            lines.append(f"\n===== PAGE {i} =====\n{t}")
            per_page.append((i, len(t.strip())))
            pg.get_pixmap(dpi=dpi).save(os.path.join(imgdir, f"p{i:02d}.png"))
        txt = os.path.join(out, f"{tag}.txt")
        with open(txt, "w", encoding="utf8") as f:
            f.write("".join(lines))
        low = [i for i, c in per_page if c < 100]
        print(f"  {tag:6s} {os.path.basename(p)[:40]:40s} {d.page_count:3d}p  "
              f"avg={sum(c for _, c in per_page)//max(len(per_page),1):4d}  "
              f"低密度页={len(low):3d}  -> {txt}")
        if low:
            print(f"        必看（字符<100，纯图页）: {low[:20]}{' …' if len(low)>20 else ''}")


def docx_text(path):
    z = zipfile.ZipFile(path)
    import html
    names = z.namelist()
    if "word/document.xml" in names:
        x = z.read("word/document.xml").decode("utf8", errors="replace")
        x = x.replace("</w:p>", "\n").replace("</w:tr>", "\n").replace("</w:tc>", " | ")
        x = re.sub(r"<[^>]+>", "", x)
        return html.unescape(x)
    # pptx：把所有 slide 拼起来，保留页序
    slides = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))
    if slides:
        out = []
        for n in slides:
            num = re.search(r"slide(\d+)\.xml$", n).group(1)
            x = z.read(n).decode("utf8", errors="replace")
            x = x.replace("</a:p>", "\n")
            x = re.sub(r"<[^>]+>", "", x)
            out.append(f"\n===== SLIDE {int(num)} =====\n{html.unescape(x)}")
        return "".join(out)
    return ""


def do_docx(root, out):
    files = []
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in {".obsidian", ".git", "_work"}]
        files += [os.path.join(dp, f) for f in fns
                  if f.lower().endswith((".docx", ".pptx"))]
    if not files:
        print("[docx] 没找到 docx/pptx")
        return
    tdir = os.path.join(out, "docx")
    mdir = os.path.join(out, "media")
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(mdir, exist_ok=True)
    print(f"\n## docx/pptx ({len(files)} 份)")
    seen = {}
    for p in sorted(files):
        stem = re.sub(r"[^\w\-.]+", "_", os.path.splitext(os.path.basename(p))[0])[:50]
        # 同名文件（如 lab/ 与 o_lab/ 各一份）加父目录前缀，避免互相覆盖
        if stem in seen:
            parent = re.sub(r"[^\w\-.]+", "_", os.path.basename(os.path.dirname(p)))[:12]
            stem = f"{parent}__{stem}"[:60]
        seen[stem] = True
        try:
            t = docx_text(p)
        except Exception as e:
            print(f"  [ERR] {os.path.basename(p)}: {e}")
            continue
        t = "\n".join(l.strip() for l in t.split("\n") if l.strip())
        tp = os.path.join(tdir, stem + ".txt")
        with open(tp, "w", encoding="utf8") as f:
            f.write(t)
        # 提取嵌入图片 —— 这一步最容易被漏掉
        n_img = 0
        try:
            z = zipfile.ZipFile(p)
            media = [n for n in z.namelist()
                     if re.search(r"(^|/)(word|ppt)/media/", n)]
            if media:
                od = os.path.join(mdir, stem)
                os.makedirs(od, exist_ok=True)
                for n in media:
                    with open(os.path.join(od, os.path.basename(n)), "wb") as f:
                        f.write(z.read(n))
                    n_img += 1
        except Exception:
            pass
        flag = "  ⚠ 有嵌入图，务必看图" if n_img else ""
        print(f"  {stem[:44]:44s} {len(t):6d} 字符  图×{n_img}{flag}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course_dir")
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--docx", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dpi", type=int, default=130)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    root = os.path.abspath(a.course_dir)
    out = a.out or os.path.join(root, "_work")
    os.makedirs(out, exist_ok=True)

    if os.path.isdir(os.path.join(root, ".obsidian")):
        print(f"[warn] {root} 本身是 Obsidian vault，_work 会被索引。"
              f"建议用 --out 指到 vault 外。")

    if a.all or a.pdf:
        do_pdf(root, out, a.dpi)
    if a.all or a.docx:
        do_docx(root, out)

    if not (a.all or a.pdf or a.docx):
        print("请指定 --pdf / --docx / --all")
    print(f"\n工作目录: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
