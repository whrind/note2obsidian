# 板书笔记：审计、转写、入文

> 这一篇解决一个问题：**老师写在屏幕上的东西，你抄全了没有、抄对了没有。**
> 2026-12 的 U05 复盘发现：旧稿 57 帧只用了 2 张图，还读错了两个场景名；漏掉的 4 处板书恰好是最可能进考卷的（数值例子、耦合图、手算、答案三元组）。**板书是这门课唯一"老师亲口给答案形状"的地方，漏了没有第二次机会。**

---

## 1. 为什么板书比 PDF 值钱

PDF 给的是**结论**（干净的公式、最终的表格），板书给的是**动作**：

| 板书的类型 | 例子（4930 U05） | 为什么 PDF 没有 |
|---|---|---|
| **答案三元组** | 三个场景各写 `5, softmax, categorical` / `1, sigmoid, binary` / `1, linear, MA.` | 讲义只给表，不给"拿到题目该怎么答" |
| **数值演示** | 公平硬币 vs 偏心硬币，$\mathrm{CE}=1.126$ vs $0.854$ | 讲义只给公式，不给"两个数不一样" |
| **示意图** | 三个 $z$ 汇于一点再分出 → softmax 是整层操作 | 讲义只有文字 "whole-layer normalisation" |
| **判定括号** | 红笔 `[` 圈住 $\delta$ 公式写 "not universal"，另一个 `[` 圈更新公式写 "universal" | 讲义把两者并列，不区分通用性 |
| **缩写** | `MSE` / `BCE` / `CCE` 写在全名下面 | 讲义只写全名，考卷用缩写 |
| **现场反例** | 4 个神经元 $z_1,z_2<0$ 输出 0，$z_3,z_4>0$ 原样通过 | 讲义只有一句 "sparse activation" |

**规律：凡是"老师边说边写"的内容，都是在把讲义的一句话翻译成"考场上能写的东西"。**

---

## 2. 覆盖审计（必做，否则无法证明"没漏"）

一讲通常产出 40–60 帧，其中一半是重复镜头或干净幻灯片。**逐帧全读太贵，抽样读又不可靠**——按墨迹密度排序。

```bash
# 1) 按红笔占比排序，输出 top-N
python scripts/ink_density.py <frames_dir> --top 30 --json ink.json

# 2) 时间顺序看全貌（找出哪些时段老师根本没写字）
python scripts/ink_density.py <frames_dir> --all
```

输出三列：`red%`（红笔占比）、`blue%`（蓝笔）、`any%`（任意饱和墨迹）。
`any%` 会被幻灯片本身的配色污染，**排序用 `red%`**（老师批注几乎都是红笔）。

**读多少帧**：

| 帧总数 | 必读 | 判据 |
|---|---|---|
| ≤ 30 | **全部** | 便宜，别省 |
| 31–60 | `red%` 前 **20** 帧 + 任意 `red% > 0.3` 的帧 | 前 20 通常覆盖 >90% 的板书量 |
| > 60 | `red%` 前 **25** 帧，其余只看 `any% > 1.5` | 需要按 `--dupes` 先去重 |

**验收**：在笔记的 `[!info]` 覆盖审计块里写清三个数——**总帧数 / 核读帧数 / 有板书的幻灯片数**，例如：

```markdown
> [!info] Coverage audit (覆盖审计)
> `1008 L01` produced **57 frames**. 26 were read frame by frame;
> **15 slides carry handwriting**, and all of it is transcribed below.
> 中文说明：57 帧，逐帧核读 26 帧，15 张幻灯片有板书，下面全部收录。
```

这句话的作用不是装饰——**它让你自己无法含糊过去**。写不出这三个数，说明审计没做。

### 去重

同一张幻灯片常被抽到 2–4 次（老师写字的过程）。`--dupes` 用 dhash 标出近似帧；**同组里保留 `red%` 最高的那张**（写得最满的那一刻）。

---

## 3. 转写纪律（读错比不读更糟）

### 3.1 先裁图放大，再读

整帧 1280×720 直接看，手写字大约 12–16 px 高，**小写字母会糊**。U05 的教训：整帧读出来是 `Straight A, N, strong discipline`，裁到 4 倍放大后是 `Strog A, A, N, Strog disagree, d` —— **漏了一个 A，还把 disagree 读成 discipline**，而正确答案恰好是"5 个等级 → 5 类"。

```bash
# 单区域：坐标是原图像素 x0,y0,x1,y1
python scripts/crop_region.py --src frame.jpg --box 600,340,1280,475 --scale 3 --out s1.png

# 不知道坐标就先切 3x3 网格，逐个看
python scripts/crop_region.py --src frame.jpg --grid 3x3 --outdir crops/

# 先问尺寸
python scripts/crop_region.py --src frame.jpg --info
```

工具会顺手做 unsharp mask + 对比度提升，红笔在浅色底上会明显变清楚。

**规则：任何要写进笔记的引号原文（`"..."`），都必须经过至少 3 倍放大确认。**

### 3.2 三种转写状态，必须区分

| 状态 | 写法 | 例 |
|---|---|---|
| **清晰可读** | 直接引号引用 | **"mitigate vanish g gradient (Der = 1 on positive side)"** |
| **部分遮挡/字迹模糊** | 引用 + 括注 | `CE(Q,P) = … = 0.854`（板书末位被字幕遮挡，按 $\log_2$ 重算） |
| **需要推断** | **不加引号**，写"推断" | 她说 S3 是回归（`classification` 被划掉，左上角答案是 `1, linear, MA.`） |

**禁止**：把推断写成引号内的"原文"。U05 新版把 S3 写成 `background → salary`——**板书上没有 salary 这个词**，这是推断。推断可以留，但必须标出来。

### 3.3 数字要复算

板书写的是**过程**，结果可能写错或写一半。**凡是板书里的数值，自己按公式重算一遍**：

- 一致 → 直接引用，标注"板书原值"
- 不一致 → 笔记里给正确值，并注明"板书为 X，按公式算得 Y"

U05 的 $\mathrm{CE}(P,Q)=1.126$ 复算一致；$\mathrm{CE}(Q,P)$ 末位看不清，重算得 $0.854$——**标注了来源，就不算错**。

### 3.4 三道自检（漏字与叠字的唯一防线）

手写识别有两个高频失败模式，**都会产生"看起来很合理但少一个字母"的结果**：

| 失败模式 | 实例 | 判据 |
|---|---|---|
| **连笔吞字母** | `Strong` → 读成 `Strog`；`vanishing` → 读成 `vanish g` | ① **词典校验**：读出来不是英文词就必须重读；② **笔画校验**：`on`/`ing` 在 cursive 里会压成一个团，别按形状数字母，按**语义**补 |
| **手写压印刷字** | `salary` 写在标题大字 `Classification` 上 → 读成"被划掉的 classification" | ① **颜色分离**：红=手写、青/蓝=印刷，按颜色取笔画；② **线型判断**：线在字母**下方**是下划线，穿过字母**中部**才是删除线；③ **字母数比对**：手写词 6 个字母、底下印刷词 14 个字母 → 一定是两个词 |

**必做的三项校验**：

1. **词典校验** —— 转写出的英文词必须是真实单词。`Strog` / `vanish g` / `clasſification` 都通不过。
2. **语义校验** —— 这个词在课程语境里成立吗？`Style value` 讲不通，`Single value` 讲得通。
3. **字母数比对** —— 手写词与它重叠的印刷词的字母数是否一致。不一致就是两个词。

**方法上的硬要求**：先用 `board_tiles.py` 让机器找出所有红笔簇，再逐块读，**不要靠猜坐标**：

```bash
# 自动检测所有红笔簇，按从上到下、从左到右输出，并生成高倍切片
python scripts/board_tiles.py --src frame.jpg --outdir tiles/ --scale 8
python scripts/board_tiles.py --src frame.jpg --list        # 只看坐标，不生成图
python scripts/board_tiles.py --src frame.jpg --color any   # 绿笔/蓝笔批注
```

它会打印 `#  x0,y0,x1,y1  w  h  file`，每块单独放大 8 倍并锐化。
**逐块读，不要从整帧推断一个词。** 整帧上 `Strog` 和 `Strong` 无法区分，8 倍切片上一眼就能看出 `n`。

**转写审计块**（写进笔记，让错误无法隐藏）：

```markdown
> [!warning] Transcription audit — N misreadings found and corrected
> | # | First reading (wrong) | Corrected | What fooled it |
> |---|---|---|---|
> | 1 | `Strog A` | **`Strong A`** | cursive joins o+n into one blob |
```

---

## 4. 入文规范

### 4.1 位置：独立成节，放在正文之前

```markdown
## 1. Board Notes from the Recordings (课堂板书全录)
> [!info] Coverage audit ...
### 1.1 <板书内容一句话标题> (1008 L01, `00:12:30`, U04 p21)
![[1008_L_012m30s.jpg]]
<转写内容：表格 / 代码块 / 引用块>
> **中文解析**：<为什么重要 + 考试怎么问>
```

**每小节三件套**：`时间码 + 幻灯片页码` → `帧图` → `转写 + 中文解析`。缺时间码就无法回查，缺帧图就无法自证。

### 4.2 图片密度下限

| 笔记类型 | 下限 |
|---|---|
| 讲义笔记 | **≥ 1 张帧图 / 2 个核心概念**，且总帧图数 ≥ 6 |
| 实验笔记 | ≥ 2 张（关键输出截图、老师口头强调的画面） |
| 有板书的幻灯片 | **每张至少 1 张帧图**，不允许"只写文字不贴图" |

密度不足是最隐蔽的失败：**笔记读起来完整，但你看不到老师到底怎么写的**。U05 旧稿 19.9 KB 只配 2 张图，就是这个问题。

### 4.3 帧图命名

`<日期>_<L|P><序号>_<分>m<秒>s.jpg`，例：`1008_L_012m30s.jpg`。
放在 `06_Slides/frames/<unit>/` 下，正文用 `![[文件名]]`（短路径，Obsidian 全库解析）。

**注意**：一次录屏可能横跨两个 unit（U05 的反向传播尾段在 `1015 L01` 里），帧图放在 `u06/` 目录下也能被 `![[...]]` 解析——**不要因为目录不对就以为是坏链接**。

---

## 5. 反模式

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 只挑 2–3 张"看起来重要"的帧 | 漏掉数值例子和答案三元组 | 按 `red%` 排序，读前 20 |
| 整帧直接读手写字 | 小写字母误读（disagree→discipline） | 裁图放大 ≥3 倍 |
| 把推断写成引号原文 | 笔记里出现"老师没说过的话" | 三种状态分开写 |
| 板书的数字不复算 | 抄进错误结果 | 一律重算，标注来源 |
| 板书全堆到附录 | 不会翻 | 独立成节放在正文之前 |
| 只贴图不转写 | 图片里的字搜不到 | 图 + 文字转写都要 |
| 同一张幻灯片贴 3 张近似帧 | 占版面，无信息增量 | `--dupes` 去重，留最满的一张 |

---

## 6. 依赖

`ink_density.py` 与 `crop_region.py` 只需要 **Pillow**。

Windows 上如果 `.env_tools/venv/Scripts/python.exe` 直接调用静默失败（exit code 5），是 venv 的基础解释器被移动过。用基础解释器 + `PYTHONPATH` 指向 venv 的 site-packages：

```bash
BASE="/path/to/base/python.exe"          # 未被移动过的那个解释器
export PYTHONPATH="<course_root>/.env_tools/venv/Lib/site-packages"
"$BASE" scripts/ink_density.py <frames_dir> --top 30
```

`crop_region.py --info` 可先确认帧图尺寸，再换算裁切坐标。
