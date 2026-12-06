---
name: n2o
license: MIT
description: |
  把一门课的原始素材（讲义 PDF / PPT / lab Word / 课堂录屏）转成一套可直接备考的 Obsidian 笔记与题库。
  六阶段流水线：素材侦察 → 考试形状 → 内容提取 → 看图听音 → 笔记落盘 → 应试件。
  当用户给出某门课的课件/录屏/lab 目录，要求做笔记、整理考点、挖往年真题、准备期中或期末考时使用。
  适用于任何有 PDF 讲义 + lab + 录像的大学课程。
agent_created: true
---

# N₂O · Course Note Pipeline — 从课件到备考笔记

> **N₂O** — *Note → Obsidian*（`2` 读作 `to`），也是一氧化二氮：燃料单独放着烧不起来，注入 N₂O 供氧才有推力。
> 命名故事与落选方案见 `docs/naming.md`。

⚠️ **这个流水线的核心不是"把 PDF 转成笔记"，而是"先搞清楚考什么，再决定写什么"。**
产出物的形状由考试决定，不是由素材决定。

## 何时使用

- 用户给出一门课的目录（含 `lecturepdf/`、`lab/`、`recording/` 之类），要求"帮我做笔记 / 整理考点 / 准备考试"
- 用户要"把某门课的课件变成 Obsidian 笔记"
- 用户要在短时间内突击一门有录像的课

## 产出物

```
<vault>/obsidian_notes/
├── 00 Dashboard.md          # 考试信息 + 优先级排序 + 自测清单
├── 00 Study Plan.md         # 带勾选框的时间表（冲刺时必做）
├── 01_Lectures/             # 每讲一页，线性主干
├── 02_Labs/                 # 每个实验一页
├── 03_Compare/              # 对比表
├── 04_Exam/                 # Glossary / 真题还原 / 手算演练 / 答题模板 / 考点情报 / 三栏卡
├── 05_Transcripts/          # 蒸馏版 + 原始逐句稿
├── 06_Slides/frames/<unit>/ # PDF 原图 + 课堂板书帧
└── 07_Coverage/             # 覆盖审计矩阵
```

> **默认不做概念卡。** 用户在真实使用中几乎不点开——跳转的成本高于收益，需要细节时他会直接问。
> 只在两种情况下做：① 用户明确要求 ② 存在**成对易混**的概念，且做成一张对比卡而非两张独立卡。

---

## 六阶段流水线

> 每阶段都有**验收标准**。不达标不要进下一阶段——返工成本远高于补做成本。

### Phase 0 · 素材侦察（10 分钟）

```bash
python scripts/probe.py <课程目录>
```

产出：PDF 页数/字符密度/图片页数、docx 清单、视频时长与码率、总体积。

**判据**：

| 观察到 | 结论 |
|---|---|
| PDF 平均字符/页 < 150 | 是 slide，**正文只有 bullet，真正内容在图里** → Phase 3 必须看图 |
| 视频总时长 > 8 小时 | 不可能全看 → 只转写高优先级讲，其余靠 PDF |
| 视频码率 < 100 kb/s | 是低码率录屏，但 1080p 手写字**通常仍可读**，值得抽帧 |
| 有 `lab/` 目录 | **立刻进 Phase 1，不要先读讲义** |

**决策点**：问用户时间预算（24 小时 / 1 周 / 2 周）。24 小时冲刺要砍掉 Phase 2 的视频转写和大部分概念卡。

### Phase 1 · 考试形状（30 分钟）⭐ 最高优先级

**这一步先于读讲义。** 理由见 `references/antipatterns.md` 第 1 条。

1. **读考试须知**：syllabus / 老师邮件 / `Arrangement of Mid-Term.docx` → 题型、时长、开闭卷、覆盖范围、占比
2. **找"官方考点清单"**：很多课会发 review 讲义（如 4930 的 `Course Review.pdf`，一页一个 unit 逐条列考点）。**它是笔记的验收标准**，比任何推断都可靠。
3. **完整读所有 lab**（不是只看标题）：
   ```bash
   python scripts/extract.py <课程目录> --docx
   ```
   同时**提取嵌入图片**（`word/media/`）——lab 里的图和表文本提取不到
4. **搜往年真题标记**：
   ```bash
   python scripts/intel.py <work_dir> --pastpaper
   ```
   关键词：`From Mid-term` / `From final` / `From 20xx` / `(N marks)` / `[N marks]`

**产出**：`04_Exam/<年份> 真题还原.md`（题干 + 分值 + 官方答案 + 答题格式）、`04_Exam/Exam Intel.md`（已确认 vs 推断，两栏分开）。

### Phase 2 · 内容提取（并行，机器时间）

```bash
python scripts/extract.py <课程目录> --all          # PDF 文本+PNG、docx 文本+图片
bash scripts/asr_batch.sh <课程目录> <work_dir> en   # 抽音 + 批量转写（后台跑）
```

**必须做对的三件事**：

1. **PDF 按页导出文本**，保留 `===== PAGE N =====` 标记——后面定位"第 23 张幻灯片"全靠它
2. **全页渲染 PNG**（130 dpi），不要只渲染有图的页——你事先不知道哪页重要
3. **ASR 必须换掉默认 prompt**。默认是中文会议词表，英文课必须传领域词表，否则首行会漏 prompt 内容且术语错得离谱：
   ```
   --language en --prompt "COMP 4930 lecture. Topics: dense layers, sigmoid, softmax, cross-entropy, backpropagation, delta, gradient descent."
   ```

**验收**：转写稿里出现课程专有名词（而不是 `BFS, BFS, BFS, BFS`）。

### Phase 3 · 看图听音（最容易被跳过，价值最高）

> **完整方法见 `references/board-notes.md`。** 这一节只给必须执行的步骤。

#### 3a. 板书覆盖审计（先做，否则无法证明"没漏"）

```bash
python scripts/ink_density.py <frames_dir> --top 30 --json ink.json   # 按红笔占比排序
python scripts/ink_density.py <frames_dir> --dupes                    # 标近似帧，同组留最满
```

| 帧总数 | 必读 |
|---|---|
| ≤ 30 | 全部 |
| 31–60 | `red%` 前 20 帧 + 任意 `red% > 0.3` |
| > 60 | `red%` 前 25 帧，其余只看 `any% > 1.5` |

**验收**：笔记里必须有这个块，三个数字都要写出来：

```markdown
> [!info] Coverage audit (覆盖审计)
> `1008 L01` produced **57 frames**. 26 were read frame by frame;
> **15 slides carry handwriting**, and all of it is transcribed below.
> 中文说明：57 帧，逐帧核读 26 帧，15 张幻灯片有板书，下面全部收录。
```

#### 3b. 转写（读错比不读更糟）

**任何要写进笔记的引号原文，都必须先裁图放大 ≥3 倍（关键词语 ≥6 倍）再读。**

```bash
python scripts/board_tiles.py --src frame.jpg --outdir tiles/ --scale 8   # 自动找红笔簇并逐块放大
python scripts/crop_region.py --src frame.jpg --info                      # 先问尺寸
python scripts/crop_region.py --src frame.jpg --box 600,340,1280,475 --scale 3 --out s1.png
python scripts/crop_region.py --src frame.jpg --grid 3x3 --outdir crops/  # 不知道坐标就切网格
```

**用 `board_tiles.py` 而不是猜坐标**：它按连通域找出所有墨迹簇，逐块放大 8 倍并打印坐标。整帧上 `Strog` / `Strong` 无法区分，8 倍切片上一眼看出 `n`。

**读每个词必须过三道校验**（详见 `references/board-notes.md` §3.4）：

| 校验 | 抓什么 |
|---|---|
| **词典校验** | 转写出的英文词不是真实单词 → 必是漏字（`Strog`、`vanish g`） |
| **语义校验** | 在课程语境里讲不通 → 读错（`Style value` vs `Single value`） |
| **字母数比对** | 手写词与重叠的印刷词字母数不一致 → 是两个词（`salary` 6 字母 vs `classification` 14 字母） |

**两个高频失败模式**：① **连笔吞字母**（`on`/`ing` 压成一团）；② **手写压印刷大字**（红笔写在标题上，两个词融合；线在字母下方是下划线，穿过中部才是删除线）。

三种转写状态必须分开写：

| 状态 | 写法 |
|---|---|
| 清晰可读 | 直接引号引用 |
| 部分遮挡 | 引用 + 括注"被字幕遮挡，按公式重算" |
| 需要推断 | **不加引号**，写"推断" |

**禁止把推断写成引号原文。** 板书的数字一律自己复算一遍，不一致就标注两个值。

#### 3c. 看图（PDF 页）

按字符密度挑页，不要均匀看：

| 类型 | 判断方法 | 为什么 |
|---|---|---|
| **纯图页** | 该页字符数 < 100 | 图就是全部内容 |
| **公式页** | 含 `=`、`≤`、`Σ`、`P(` 等 | **文本提取会把公式打乱成散字符**，必须视觉复核 |
| **表格页** | 含多列数字 | 行列表头在文本里会丢 |

#### 3d. 听音

```bash
python scripts/intel.py <work_dir>            # 自动扫关键词并输出摘要
```

必搜：`exam` `test` `marks` `important` `remember` `note that` `you should know` `will be provided`。

**`will be provided` 是高价值信号**：老师说明哪些公式会在卷面给出，直接决定你要背什么、能推什么。

**验收**：产出一份 `intel.md`，每条带 `[HH:MM:SS]` 时间戳，可回视频核对。

### Phase 4 · 笔记落盘

> 规范见 `references/note-architecture.md`，板书部分见 `references/board-notes.md`。

#### 4.1 讲义笔记的标准骨架（照抄这个顺序）

```markdown
---
unit: N
title: <Title>
slides: uNN.pdf (N pages)
recording: <date> COMP4930SEF (L01) + <date> (L01, 00:20–00:40 <topic>)
board_frames: <总帧> 帧 / <核读> 帧核读 / <N> 张幻灯片有板书
tags: [...]
---

# UN · <Title>

> [!abstract] One-Page Overview (本讲总览)
> <English paragraph: what this unit covers + how it is examined>
> **中文说明**：<中文段落：两大模块 + 最可能考什么>

## 0. Exam-Ready English Keyword & Sentence Bank (考场英文关键词与句型库)
> [!tip] How to use this table (用法) ...
| Concept | Exam-Ready English Phrasing | 中文解释 |

## 1. Board Notes from the Recordings (课堂板书全录)
> [!info] Coverage audit ...
### 1.1 <板书标题> (<日期> L01, `HH:MM:SS`, p<页>)
![[frame.jpg]]
<转写>
> **中文解析**：...

## 2..N <正文，按讲义逻辑分节>
## N+1. Common Traps & Self-Test (易错点与自测)
## Links
```

#### 4.2 六条硬规则

**① §0 必须是「考场英文句型库」，不是「考点优先级表」**

三列：`Concept | Exam-Ready English Phrasing | 中文解释`。中栏写**能直接抄上卷子的完整句子**（主语 + 动词 + 术语齐全），不是关键词堆。

> 优先级/分值分布放在 `04_Exam/Exam Intel.md` 集中维护，**单讲笔记不重复**。

**② 双语标题 + 中文解析块**

- 每个 `##` 标题都带中文：`## 2. Neural Networks for Classification (分类任务配置)`
- 每个小节末尾用 `> **中文解析**：` 引用块，**3–5 行，写英文没说的东西**（为什么重要、考试怎么问、易错点、与别讲的呼应）

> **不要写成 `> 中文：一句话`**——那是翻译，不是解析。中文的价值在于补英文缺的那部分。

**③ 公式三件套，按符号数决定形态**

| 符号数 | 形态 |
|---|---|
| **≥ 3 个符号** | LaTeX 公式 → **符号表**（`符号 | 含义`）→ 一句话直觉 |
| **≤ 2 个符号** | 公式 → 行内散文解释（不必列表） |

```markdown
$$\delta_j = a_j(1-a_j)\sum_k w_{kj}\delta_k$$

| 符号 | 含义 |
|---|---|
| $a_j(1-a_j)$ | $\sigma'(z_j)$，sigmoid 导数，可从输出直接算 |
| $\sum_k w_{kj}\delta_k$ | 下一层所有误差按连接权重加权收回 |
| $k$ | 下一层的神经元 |

**一句话直觉**：改多少 = 误差多大 × 输入多强。
```

**④ 每个核心公式/机制配一条「一句话直觉」**

一行，中文，能被背下来，带对比或因果。例：

- 权重更新 → "改多少 = 误差多大 × 输入多强"
- 交叉熵 → "只惩罚押错的那一边"
- 梯度消失 → "每退一层乘一个 ≤0.25，乘够多层就没了"

> 中文解析负责"讲清"，一句话直觉负责"考场回忆"。**两者都要有，不能互相替代。**

**⑤ 易错点：就地 `[!warning]` + 文末清单，两个都要**

| 位置 | 作用 |
|---|---|
| **犯错点旁边**（§2.2 的 CE 不对称、§2.3 的 one-hot 前提、参数表下的 Total≠Trainable） | 第一次学时不踩坑 |
| **文末 checklist**（8–10 条） | 考前 5 分钟扫一遍 |

> 只做文末清单 = 读到犯错点时没有提示；只做就地警告 = 考前找不到汇总。**两条都要，不许二选一。**

**⑥ 编号归一化**

`0 → 1 → 2 → … → N` 连续。**不要跟讲义页码走**（`5.1 → 5.2 → 5.11` 这种，读者会以为漏了 5.3–5.10）。

#### 4.3 自测题下限

**≥ 8 题**，每题三件套：

```markdown
> [!question]- Q1. <题干>
> **English Answer**: <完整英文答案，可直接抄>
> **中文解析**：<思路 + 易错点>
```

覆盖至少：**1 道数值计算 + 1 道概念对比 + 1 道手算步骤 + 1 道"为什么"机制题**。
题量不够是最常见的缩水方式——**旧稿 6 题、新稿 4 题都偏少，8 题起**。

#### 4.4 语言比例

| 内容 | 语言 |
|---|---|
| 概念定义、定理陈述、答题句式 | **英文**（要能直接抄进卷子） |
| 答题句式、术语 | **英文** |
| 为什么重要 / 考点怎么问 / 易错点 / 类比 | 中文 |
| 课堂原话引用 | 英文原文 + 中文一句话 |

**自检**：任取一节，英文部分应占一半以上。中文批注比英文正文还长，就是写反了。

### Phase 5 · 应试件（按考试题型决定做哪几件）

| 题型 | 必做 | 模板 |
|---|---|---|
| 名词解释 / explain terms | **Glossary**（术语 + 可直接写进卷子的英文定义句） | `assets/templates/glossary.md` |
| 对比 / compare | **对比表**（维度必须写出来） | `assets/templates/compare.md` |
| 手算 / trace / compute | **演练题**（答案折叠，先做再看） | `assets/templates/drills.md` |
| 书面问答 | **答题模板**（8 个问法的三段式） | `assets/templates/answer-templates.md` |
| 有往年真题 | **真题还原**（题干 + 分值 + 官方答案 + 格式） | — |
| 记忆型失分多 | **三栏卡**（正面 / 背面 / 错因） | `references/note-architecture.md` §5 |

**手算题必须给"答案格式"，不只是答案。** 老师的原话常常是"I will just look at your table"——格式就是分数。

### Phase 6 · 质检

```bash
python scripts/linkcheck.py <vault>/obsidian_notes
```

五条必查：

1. **所有 `[[wikilink]]` 都能解析**
2. **所有 `![[图片]]` 文件真实存在**（注意：跨 unit 目录的帧图也能短路径解析，不要误判为坏链）
3. **Glossary 覆盖率**：讲义高频术语是否都有条目
4. **图片密度**：讲义笔记 ≥ 1 张帧图 / 2 个核心概念，且总数 ≥ 6
5. **自测题数** ≥ 8

---

## 质量红线（交付前逐条打勾）

| # | 红线 | 不达标的典型症状 |
|---|---|---|
| 1 | 有 `[!abstract]` 双语总览 | 开头直接进正文 |
| 2 | 有 §0 英文句型库 | 只有考点优先级表 |
| 3 | 有 §1 板书全录 + 覆盖审计三个数 | 板书散落在正文里，或只有 2–3 张图 |
| 4 | 每张有板书的幻灯片都有帧图 | 图片密度 < 1/2 概念 |
| 5 | 引号原文都经过 ≥3 倍放大（关键词 ≥6 倍）确认，且过了词典/语义/字母数三道校验 | 出现"老师没说过的话"，或漏一个字母（`Strog`） |
| 6 | 板书数字都复算过 | 直接抄了板书的结果 |
| 7 | ≥3 符号的公式都有符号表 | 公式后面直接接散文 |
| 8 | 核心公式都有「一句话直觉」 | 只有长段中文解析 |
| 9 | 就地 `[!warning]` ≥ 3 处 **且** 文末 checklist ≥ 8 条 | 只有其中一种 |
| 10 | 自测题 ≥ 8，每题有 English Answer | 只有裸答案 |
| 11 | 编号连续 0→N | 跟着讲义页码走 |
| 12 | 链接内联，不堆文末 | 所有 `[[...]]` 挤在最后 |
| 13 | **没有 Mermaid**；流程图一律改表格（`阶段 / 层 / 形状 / 参数量`） | 出现 ` ```mermaid ` |
| 14 | 帧图都带尺寸 `![[x.jpg\|600]]` | 原尺寸插入，一张图占满一栏 |
| 15 | frontmatter 有 `aliases` | `[[U08]]` 解析不到 |
| 16 | 引用录音带**时间码**（`1106 P03 [00:06:19]`） | 只写 `P03`，无法回查 |
| 17 | lab 笔记：结果表每个数字都能在 notebook 输出里找到 | 写"约 0.95"这种估数 |
| 18 | lab 笔记：§1 列的模型 **全部**出现在结果表里 | 承诺 15 个、只报 8 个 |
| 19 | 跨配置结论**控变量**；做不到就标证据等级 A/B/C | 把"加深"的效果算到"dropout 率"头上 |

---

## 时间预算（重要）

| 场景 | 读讲义 | 自测/回忆 | 做真题 |
|---|---|---|---|
| **24 小时冲刺** | 1.5 h | **2 h** | 1.5 h |
| **1 周** | 6 h | 8 h | 4 h |
| **2 周** | 10 h | 16 h | 8 h |

> **比例是 1 : 1.5**，不是反过来。读的边际收益极低——第二遍读的时候大部分时间花在"已经会的部分"上。

---

## 反模式（这些是踩过的坑）

完整清单见 `references/antipatterns.md`，板书相关见 `references/board-notes.md` §5。最要命的七条：

1. **先读讲义再读 lab** → 往年真题就在 lab 里，晚发现等于白做一遍笔记
2. **docx 只读文本不看 `word/media/`** → lab 的图、h 值表全在图片里
3. **板书只挑几张"看起来重要"的帧** → 漏掉数值例子和答案三元组；应按 `red%` 排序读前 20
4. **整帧直接读手写字** → 小写字母误读；应裁图放大 ≥3 倍
5. **把链接堆在文末** → 用户不会看；必须内联
6. **概念卡做太多** → 22 张卡不如 6 张卡 + 一份好 Glossary
7. **中文解析写成翻译** → `> 中文：xxx` 只是复述；要写英文没说的那部分

---

## 目录约定

- 临时工作区放**课程目录外**（`_work/`），避免污染 Obsidian vault 的索引
- 原始素材**只读不动**（`lecturepdf/`、`recording/`、`lab/`）
- 笔记写进 vault 的子目录（如 `obsidian_notes/`），不要散落在根目录
- 帧图放 `06_Slides/frames/<unit>/`，命名 `<日期>_<L|P><序号>_<分>m<秒>s.jpg`
- 若 vault 装了 `remotely-save` 之类云同步，**先排除视频目录**再启用，否则会推几 GB 上去

---

## 依赖

- Python：`pymupdf`（PDF 文本 + 渲染）、`Pillow`（板书帧审计与裁切）。优先复用已装好的环境，不要污染全局。
- ffmpeg：抽音/抽帧。若系统没有，用便携版并显式指定路径。
- ASR：`faster-whisper`（本地 GPU，无 API 费用）。`scripts/asr_batch.sh` 顶部的路径需按本机调整。

> Windows 上 venv 的 `python.exe` 可能静默失败（exit code 5，基础解释器被移动过）。用基础解释器 + `PYTHONPATH` 指向 venv 的 `Lib/site-packages`，详见 `references/board-notes.md` §6。

## 参考文档

- `references/pipeline.md` — 每阶段的详细判据、检查点、返工信号
- `references/board-notes.md` — **板书审计、裁图放大转写、入文规范**（本次新增）
- `references/note-architecture.md` — 笔记结构规范、内联链接规则、三栏卡、模板说明
- `references/exam-intel.md` — 考点挖掘的关键词表、往年真题识别、分值解读
- `references/antipatterns.md` — 完整反模式清单
