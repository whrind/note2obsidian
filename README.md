<div align="center">

# N₂O

**Not a converter. An oxidizer.**

A skill that turns one semester of lecture PDFs, screen recordings and lab reports
into an exam-ready Obsidian vault — by deciding *what will be marked* before writing a single note.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-8b5cf6)](SKILL.md)
[![Output](https://img.shields.io/badge/output-Obsidian%20vault-7c3aed)](https://obsidian.md)
[![Notes](https://img.shields.io/badge/notes-English%20%2B%20%E4%B8%AD%E6%96%87-0ea5e9)](#)

</div>

> **中文速览**
> N₂O 把一门课的讲义 PDF、课堂录屏、lab 报告整理成一套能直接拿去备考的 Obsidian 笔记。
> 它的核心不是「转换格式」，而是 **先搞清楚考什么，再决定写什么** —— 产出物的形状由考试决定，不由素材决定。
> 名字来自 `Note → Obsidian`（`2` 读作 `to`），也来自一氧化二氮：燃料单独放在那里烧不起来，注入 N₂O 供氧才有推力。
> 完整命名故事见 [`docs/naming.md`](docs/naming.md)。

---

## The problem

Every "PDF → notes" tool optimizes the wrong variable: **fidelity**. It converts everything, equally, faithfully.

But an 8-hour recording contains maybe 40 minutes of examinable content. A 400-slide deck contains maybe 12 slides that will actually be asked about. A lab handout quietly contains the past paper.

Converting everything is the same as converting nothing. You get a beautiful vault you never open — and a reading list you finish at 3 a.m. the night before.

N₂O inverts the order:

```
material ──► [ exam shape ] ──► notes ──► exam artefacts
                    ▲
              this runs first
```

Phase 1 reads the syllabus, the review sheet, the past papers and **every lab** before a single lecture slide is opened. Everything downstream is filtered through that answer.

> 先读讲义再读 lab，是这套流程里最贵的错误：往年真题就躺在 lab 里，晚发现等于白做一遍笔记。

---

## Why "N₂O"

| Layer | Reading |
|---|---|
| **Typography** | `Note → Obsidian`, with `2` read as `to`. Four characters, no shift key, works as a CLI name. |
| **Chemistry** | Nitrous oxide is not a fuel — it's an **oxidizer**. Fuel sitting in a cylinder doesn't burn. Inject N₂O and it produces thrust. |
| **The mapping** | Your PDFs are the fuel. The exam shape is the oxidizer. Without it you read for eight hours and produce nothing that moves you forward. |
| **The joke** | It's also laughing gas: anaesthesia for a procedure nobody enjoys. |

> 一句话版本：**N₂O 不是转换器，是氧化剂。** 没有考试形状，材料不燃烧。

Five other chemistry names were considered and rejected — ATP, HCl, RNA, K₂O, SAM. The stories are in [`docs/naming.md`](docs/naming.md); it's a better read than it sounds.

---

## The six phases

Each phase has a **gate**. You don't move on until it passes — rework costs more than the phase itself.

| # | Phase | What actually happens | Command | Gate |
|---|---|---|---|---|
| 0 | **Recon** | Page count, chars/page, image-page ratio, video bitrate, total volume | `python scripts/probe.py <course>` | You know whether the PDFs are *slides* (content lives in the images) or *handouts* |
| 1 | **Exam shape** ⭐ | Read syllabus → review sheet → past papers → **all labs**. Extract embedded images from `.docx` | `extract.py <course> --docx`<br>`intel.py <work> --pastpaper` | A written list of what is examinable, and in what format |
| 2 | **Extraction** | PDF text per page (`===== PAGE N =====` kept) + full-page PNG @130 dpi; batch ASR with a domain prompt | `extract.py <course> --all`<br>`asr_batch.sh <course> <work> en` | The transcript contains course terms, not `BFS BFS BFS BFS` |
| 3 | **See & hear** | Rank board frames by red-ink density, dedupe, crop ≥3× before reading a single word | `ink_density.py <frames> --top 30`<br>`board_tiles.py --src f.jpg --scale 8` | Every handwritten slide has a transcribed frame; every quote survived three checks |
| 4 | **Write** | Bilingual notes: English skeleton, Chinese annotation, formula triple, self-test ≥ 8 | — | The 19 red lines pass |
| 5 | **Exam artefacts** | Glossary / compare tables / drills / answer templates / past-paper reconstruction — chosen by *question type* | — | Every question type on the paper has a matching artefact |
| 6 | **QC** | Wikilinks resolve, images exist, glossary coverage, image density, self-test count | `python scripts/linkcheck.py <vault>/obsidian_notes` | 0 broken links, 0 missing images |

Phase 3 is the one everyone skips and the one that pays. A 57-frame lecture is not 57 equal frames: sort by how much red ink is on them, read the top 20, and you have the worked examples, the answers, and the numbers the slides never printed.

> 板书只挑「看起来重要」的几张，是第二个最贵的错误。按红笔占比排序读前 20 帧，漏掉的往往是数值例子和答案三元组。

---

## What you get

```
<vault>/obsidian_notes/
├── 00 Dashboard.md          # exam format, priority ranking, self-test checklist
├── 00 Study Plan.md         # checkbox timeline (mandatory for a sprint)
├── 01_Lectures/             # one page per lecture — the linear spine
├── 02_Labs/                 # one page per lab, every number traceable to notebook output
├── 03_Compare/              # comparison tables, dimensions written out
├── 04_Exam/                 # Glossary / past papers / drills / answer templates / intel / 3-column cards
├── 05_Transcripts/          # distilled + raw sentence-level transcript
├── 06_Slides/frames/<unit>/ # original PDF pages + board frames
└── 07_Coverage/             # coverage audit matrix
```

A lecture note looks like this:

```
frontmatter: unit, title, slides, recording, board_frames, tags, aliases
├── [!abstract] One-Page Overview        (English + 中文说明)
├── 0. Exam-Ready English Phrase Bank    (Concept | phrasing you can copy onto the paper | 中文)
├── 1. Board Notes from the Recordings   (coverage audit → frame image → transcription → 中文解析)
├── 2..N  Body                            (mirrors the slide logic, not the slide numbering)
├── N+1. Common Traps & Self-Test         (≥8 questions, English answer + 中文解析)
└── Links                                 (inline, never piled at the bottom)
```

---

## Why not just ask the model to "summarize this PDF"

| Naive pipeline | N₂O |
|---|---|
| Reads the deck top to bottom | Reads the syllabus and past papers first |
| Summarizes every slide equally | Ranks by probability of being marked |
| Text-only extraction | Renders every page to PNG and reads the figures |
| Ignores the recording | Audits 57 frames, transcribes the 15 with handwriting |
| Writes Chinese as translation | Writes what the English *doesn't say* — why it matters, how it's asked, where people lose marks |
| One long note | Linear spine + inline branches, numbered `0 → N` |
| Trusts its own reading of handwriting | Crops 3× (6× for keywords) and checks dictionary / semantics / letter count |
| Ships and forgets | 19 red lines + link check before delivery |

---

## Install

```bash
git clone https://github.com/whrind/note2obsidian.git

# Claude Code
cp -r note2obsidian ~/.claude/skills/n2o

# WorkBuddy
cp -r note2obsidian ~/.workbuddy-ai/skills/n2o
```

Windows (Git Bash) works the same way. No build step, no package to install — a skill is just a folder with a `SKILL.md`.

---

## Use

Point it at a course directory that looks like this:

```
COMP3310/
├── lecturepdf/     u01.pdf … u12.pdf
├── lab/            Lab1.docx … Lab6.docx
├── recording/      20251006 L01.mp4 …
└── Course Review.pdf
```

Then say any of:

```
Use N2O on ~/courses/COMP3310. Exam is in two weeks.
```
```
帮我把这门课的讲义、录屏和 lab 变成 Obsidian 笔记，两周后期中
```
```
把 05_Transcripts 里 L04 那段板书重读一遍，我怀疑数字抄错了
```

It will ask **one** question — your time budget (24 hours / 1 week / 2 weeks) — because that changes what gets skipped. Then it runs.

| Budget | Read | Recall | Past papers |
|---|---|---|---|
| 24-hour sprint | 1.5 h | **2 h** | 1.5 h |
| 1 week | 6 h | 8 h | 4 h |
| 2 weeks | 10 h | 16 h | 8 h |

The ratio is deliberate: **read : recall = 1 : 1.5**. Reading has terrible marginal returns — the second pass is mostly spent on what you already know.

---

## Requirements

| Dependency | Why | Notes |
|---|---|---|
| Python 3.10+ | all scripts | `pymupdf` (PDF text + render), `Pillow` (frame audit + cropping) |
| `ffmpeg` | audio/frame extraction | portable build is fine, just pass an explicit path |
| `faster-whisper` | ASR | local GPU, no API cost |

```bash
pip install pymupdf Pillow
```

> Windows: a venv `python.exe` can fail silently (exit code 5) if the base interpreter was moved. Run the base interpreter with `PYTHONPATH` pointed at the venv's `site-packages` — see [`references/board-notes.md`](references/board-notes.md) §6.

---

## What's inside

```
.
├── SKILL.md                        # the pipeline itself — read this first
├── references/
│   ├── pipeline.md                 # per-phase criteria, checkpoints, rework signals
│   ├── board-notes.md              # board audit, crop-and-zoom transcription, how to cite it
│   ├── note-architecture.md        # note structure, inline links, 3-column cards
│   ├── exam-intel.md               # where exam intel hides, keyword tables, mark parsing
│   └── antipatterns.md             # every mistake made, ranked by cost
├── scripts/
│   ├── probe.py                    # recon: pages, density, duration, volume
│   ├── extract.py                  # PDF text + PNG, docx text + word/media images
│   ├── asr_batch.sh                # audio extraction + batch transcription
│   ├── frames.sh                   # frame sampling from recordings
│   ├── ink_density.py              # rank frames by red-ink %, flag near-duplicates
│   ├── board_tiles.py              # find ink clusters, tile them, upscale 8×
│   ├── crop_region.py              # box / grid cropping for manual reading
│   ├── intel.py                    # keyword sweep over transcripts ("will be provided")
│   ├── linkcheck.py                # wikilinks, images, glossary coverage, density
│   └── backup_note.py              # snapshot a note before rewriting it
├── assets/templates/               # glossary / compare / drills / answer templates
└── docs/naming.md                  # why N₂O, and the five names that lost
```

---

## The quality bar

19 red lines, checked before delivery. The ones that catch the most damage:

| # | Red line | Symptom when it fails |
|---|---|---|
| 5 | Quoted board text was cropped ≥3× and passed dictionary / semantic / letter-count checks | You attribute a sentence the lecturer never said — or drop one letter (`Strog` for `Strong`) |
| 6 | Every number on the board is recomputed | You copied a wrong intermediate result into a worked example |
| 8 | Every core formula has a one-line intuition | You can recite the formula but can't recall when to use it |
| 10 | ≥ 8 self-test questions, each with a full English answer | You recognize the material but can't produce it |
| 12 | Links are inline, never piled at the end | Nobody clicks them |
| 13 | No Mermaid | Diagrams render as literal `\n` and break on the third node |
| 16 | Recordings are cited with a timecode (`1106 P03 [00:06:19]`) | You can't get back to the source |
| 19 | Cross-config conclusions control variables, or carry an A/B/C evidence grade | You attribute a depth effect to dropout rate |

Full list: [`SKILL.md`](SKILL.md) § 质量红线.

---

## Design principles

1. **Exam first, material second.** The shape of the output is set by the exam, not by the folder you were given.
2. **Read less, recall more.** 1 : 1.5. Reading feels productive and isn't.
3. **Chinese is annotation, not translation.** `> 中文：…` restating the English is a failure mode. The Chinese block exists to say what the English doesn't.
4. **Never trust a single read of handwriting.** Crop, upscale, and cross-check before quoting.
5. **No concept cards.** People don't open them. A good glossary beats 22 atomic cards.
6. **Every claim traceable.** Page number, timecode, or notebook cell — or it doesn't go in.

---

## Limitations, honestly

- **Tuned for English-taught courses.** The ASR prompt, the phrase bank and the bilingual split all assume English slides and an English paper. Chinese-taught courses work, but the language ratio rule flips.
- **Phase 1 degrades without a syllabus.** If there's no review sheet and no past paper, "what's examinable" becomes inference — and it says so, in a separate column, instead of pretending.
- **Board transcription needs a human on the numbers.** The three checks catch letters; arithmetic still gets recomputed by hand.
- **It's a skill, not an app.** No GUI, no server, no sync. It writes Markdown into a folder you own.

---

## License

MIT — see [LICENSE](LICENSE).
