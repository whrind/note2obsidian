# 流水线详解：每阶段的判据、检查点与返工信号

## 环境准备（一次性）

```bash
# PDF 处理
pip install pymupdf

# 抽音/抽帧（若系统没有 ffmpeg，用便携版并显式指定路径）
ffmpeg -version

# 本地 ASR（可选，但价值最高）
export ASR_ROOT=/path/to/asr-toolchain   # 含 scripts/extract_audio.py 与 transcribe.py
export ASR_PY=$ASR_ROOT/bin/asr-python.cmd
```

**不要污染全局环境**：优先复用已有 venv，或在项目内建 venv。

---

## Phase 0 · 侦察

```bash
python scripts/probe.py <课程目录>
```

**检查点**

- [ ] 每个 PDF 的"字符/页"是多少？< 150 的必须进 Phase 3 看图
- [ ] 视频总时长？> 8 小时就要挑着转
- [ ] 有没有 `lab/`、`tutorial/`、`assignment/` 目录？
- [ ] 有没有考试须知类文件（`Arrangement`、`syllabus`、`assessment`）？

**返工信号**：跳过这一步直接读讲义 → 很可能把 60 页导论课当成重点。

---

## Phase 1 · 考试形状

**顺序不能改：lab → 考试须知 → 讲义。**

```bash
python scripts/extract.py <课程目录> --docx
python scripts/intel.py <课程目录>/_work --pastpaper
```

**检查点**

- [ ] 每份 lab 都完整读过（不是只看标题）
- [ ] lab 里的嵌入图片都导出并看过
- [ ] 搜过 `From mid-term` / `N marks` / `From 20xx`
- [ ] 考试须知里的：题型、时长、开闭卷、覆盖范围、占比，全部记录

**产出**：`04_Exam/<年份> Midterm 真题还原.md`

**返工信号**：笔记写了 5 讲才发现 lab 里有真题 → 前 5 讲的详略分配可能全错。

---

## Phase 2 · 内容提取（可并行）

```bash
# 前台：PDF（几分钟）
python scripts/extract.py <课程目录> --pdf --dpi 130

# 后台：ASR（每 2 小时音频约 8 分钟）
nohup bash scripts/asr_batch.sh <课程目录> <work_dir> en "<领域prompt>" > asr.log 2>&1 &
```

**检查点**

- [ ] 每个 PDF 都有对应的 `.txt`（带 `===== PAGE N =====`）和 `png/<TAG>/`
- [ ] docx 的 `media/` 已导出
- [ ] 转写稿里出现了课程专有名词（不是 `BFS, BFS, BFS`）

**返工信号**：转写首行出现中文会议词表内容 → `--prompt` 没生效。

---

## Phase 3 · 看图听音

这是**唯一不能自动化**的阶段，也是最容易被跳过、但价值最高的。

### 3a. 看图

优先级：**公式页 > 纯图页 > 表格页 > 其余**

```bash
# extract.py 会打印每页字符数；< 100 的列为"低密度页"
python scripts/extract.py <课程目录> --pdf
```

**检查点**

- [ ] 所有"低密度页"都看过
- [ ] 所有公式页都视觉复核过（文本提取会把 `≤`、`Σ`、`P(` 打乱）
- [ ] 关键图示已复制进 `06_Slides/` 并内联进讲义

### 3b. 听音

```bash
python scripts/intel.py <work_dir>            # 强调型
python scripts/intel.py <work_dir> --pastpaper # 真题型
```

**检查点**

- [ ] 每条命中都回原文读过上下文（`exam` 也会命中"不用做"的反向信息）
- [ ] 提炼出的每条情报都有 `[HH:MM:SS]` 时间戳
- [ ] 已产出 `04_Exam/Exam Intel 录音情报.md`

### 3c. 抽板书帧

**先定位、后抽帧**：

```bash
grep -n "let me show you\|this table\|very important" <work_dir>/L04/transcript_plain.txt
bash scripts/frames.sh "<视频>" "01:46:30" "06_Slides/板书_L04_UCS填表法.png"
```

**检查点**

- [ ] 抽出来的帧里**有老师的笔迹/红笔标注**（没有就说明时间点选错了）
- [ ] 板书帧内联在讲那个动作的小节里
- [ ] 板书与 PDF 原图不重复：PDF 给结论，板书给动作

---

## Phase 4 · 笔记落盘

规范见 `note-architecture.md`。

**建议的写作顺序**（不是按讲次顺序）：

1. **Dashboard** —— 先定优先级，它会反过来影响后面每讲的详略
2. **Exam Intel** —— 把 Phase 3 的发现先落盘
3. **真题还原** —— 把 Phase 1 的发现落盘
4. **讲义** —— 按 `exam_weight` 从高到低写，不是从 L01 写到 L07
5. **Glossary / 演练 / 模板** —— 从讲义里抽
6. **概念卡** —— 最后做，且 ≤10 张

**检查点**

- [ ] 每讲有 `One line` 摘要
- [ ] 每段英文后有中文批注
- [ ] 图内联在讨论它的段落之后
- [ ] 结尾只有"上一讲/下一讲"
- [ ] 概念卡 ≤10 张

**返工信号**：用户说"链接放在结尾不方便看" → 说明违反了内联规则，全部重排。

---

## Phase 5 · 应试件

按题型选做，不要全做。

| 题型 | 必做 | 数量参考 |
|---|---|---|
| explain technical terms | Glossary | 每讲 8–15 条 |
| compare X and Y | 对比表 | 每个易混对 1 张 |
| trace / compute | 演练题 | 10–15 题，答案折叠 |
| written questions | 答题模板 | 6–8 个问法 |
| 有往年真题 | 真题还原 | 全部 |

**检查点**

- [ ] Glossary 每条都能直接写进卷子（自足的英文句子，不是关键词）
- [ ] 演练题的答案给的是**格式**，不只是结果
- [ ] 答题模板覆盖了"定义/对比/动机/性质/手算/PEAS/分类/设计"这 8 类问法

---

## Phase 6 · 质检

```bash
python scripts/linkcheck.py <vault>/obsidian_notes
```

**检查点**

- [ ] 输出 `ALL LINKS OK`
- [ ] 所有 `![[图片]]` 真实存在
- [ ] 抽 3 篇讲义通读，确认没有断裂的 markdown（表格/callout/公式）
- [ ] Dashboard 的链接全部可点

**交付前告诉用户**：
1. 笔记在哪（绝对路径）
2. 临时文件在哪、能不能删
3. 从哪一页开始读（Dashboard → Exam Intel → 真题还原）

---

## 时间参考（7 讲规模，24 小时冲刺）

| 阶段 | 机器时间 | 我的时间 |
|---|---|---|
| Phase 0 侦察 | 1 min | 5 min |
| Phase 1 考试形状 | 1 min | 25 min |
| Phase 2 提取（含 4 讲 ASR） | 30 min（后台） | 5 min |
| Phase 3 看图听音 | 5 min | **60 min** |
| Phase 4 笔记 | — | 3–4 h |
| Phase 5 应试件 | — | 1.5 h |
| Phase 6 质检 | 1 min | 10 min |

**Phase 3 是投入产出比最高的一小时**——4330 的全部关键情报（真题、答题格式、板书）都来自这里。
