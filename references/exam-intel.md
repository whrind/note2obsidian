# 考点挖掘：去哪里找、找什么

> 一份课件的"知识密度"和"考点密度"完全不是一回事。
> 讲义告诉你**这门课有什么**；lab、考试须知、课堂录音告诉你**考什么**。
> 两者冲突时，**以考点为准**决定笔记的详略。

---

## 1. 四个信息源，按价值排序

| 排序 | 来源 | 能拿到什么 | 怎么拿 |
|---|---|---|---|
| **1** | **lab / tutorial 文档** | **往年真题原卷 + 分值 + 官方答案** | `extract.py --docx` + 搜 `From mid-term` / `N marks` |
| **2** | **课堂录音** | 老师的强调、答题格式要求、终止条件这类"评分点" | `asr_batch.sh` + `intel.py` |
| **3** | **考试须知 / syllabus** | 题型、时长、开闭卷、覆盖范围、占比 | 直接读 |
| 4 | 讲义 PPT | 知识内容本身 | `extract.py --pdf` |

**为什么 lab 排第一**：老师最省力的出题方式就是把往年真题放进 tutorial 让学生练。4330 的 `Lab4 Q2` 和 `Lab5 Q2` 都标注了 **"From Mid-term test 2024"**，连 `(4 marks)` `(5 marks)` `(8 marks)` 都原样保留——**这等于提前拿到了试卷结构**。

---

## 2. 关键词表

### 2a. 找往年真题（在 lab / 讲义 / 任何 docx 里）

```
From mid-term      From midterm       From final
From 20\d\d        past paper         last year
\(\s*\d+\s*marks?\s*\)      \[\s*\d+\s*marks?\s*\]
```

**命中之后必做**：把题干、每个小题的要求、分值、官方答案全部抄出来，做成 `真题还原` 页。
分值分布就是**整份笔记的权重表**——8 分的题值得单独写一节，2 分的题一句话带过。

### 2b. 找老师的口头强调（在转写稿里）

```
exam      test      midterm     marks      marking
important remember  note that   you should know
don't stop  do not stop        this table
let me show you            be careful
next week  deadline        worth
```

**4330 的 6 条核心情报全部来自这一步**：

| 关键词命中的句子 | 提炼出的情报 |
|---|---|
| "I put a problem from **2024 midterm test**… you should know how to construct a search tree" | 题型 = 给图建树 |
| "it's quite hard for me to do the marking, so I will just **look at your table**" | **答题只交表格，不画树** |
| "during the test or exam, all these link values will be **provided to you directly**" | 边权会给，不用建模 |
| "if this value is not 6, if it is 9, **we cannot stop**" | 终止条件是评分点 |
| "the **most important two** is first BFS and then DFS" | 优先级 |
| "In the tutorial I also put a **quite similar practice**" | tutorial 有同型题，必须做 |

> **注意**：`exam` 这个词命中率很高但噪音也大（"in the exam you don't need to…" 往往是**反向**信息——告诉你**不用**做什么）。**逐条回原文读上下文，不要只看关键词。**

### 2c. 找"答题格式"要求

这是最容易被忽略、但直接决定分数的一类信息：

```
show all steps      show the whole process     format of
write down          fill the table             column
```

**4330 的实例**：老师说 AC-3 要"**第一列是 agenda 里所有弧，同时显示每个变量当前的值域**"——这句话如果没听到，答案格式就会写错，过程分全丢。

---

## 3. 怎么读分值

拿到 `(4 marks) (5 marks) (5 marks) (8 marks)` 之后，做三件事：

**① 排序**：分值最高的那一小问，就是笔记里要最详细的那一节。
4330：UCS 8 分 → L04 §6 写成全讲最长的一节，含完整 7 步表 + 板书帧。

**② 拆分**：看分值是怎么分的。
`DFS (5 marks) = search order (3) + optimal path (2)` → **顺序比路径值钱**，但**路径更容易对**。所以策略是"先写路径保底，再补顺序"。

**③ 反推考法**：
- "show all steps in the format of Step / Chosen / Active List" → 这是**格式题**，不是计算题
- "write down your analysis" → 必须逐项列算式，只写结论不给分
- "construct the search tree (4 marks)" → 这是**画图题**，不能用表格代替

---

## 4. 真题还原页的结构

```markdown
# 20XX Midterm 真题还原

> [!danger] 来源
> 哪份 lab 的哪一题，原文标注是什么。

## 试卷结构（按原题分值还原）
| 小题 | 要求 | 分值 |

## 从分值能读出的三件事
1. …

## 官方答案格式（照抄）
（表格/式子/搜索顺序的写法）

## 官方答案（原文抄录）
（标明"以原文件为准"，因为 docx 合并单元格抽取后可能错行）

## 陷阱
（例：目标已生成但没出队，不能停）

## 你现在该做什么（20 分钟）
1. 只看图自己建一次树
2. 对答案
3. …
```

---

## 5. 录音情报页的结构

每条**必须带时间戳**，可回视频核对：

```markdown
> **L04 录音 01:46:45**
> "原文引用……"

**含义**：……

| 题型 | 交什么 | 不交什么 |
```

**为什么必须带时间戳**：情报的可信度取决于可验证性。用户看到 `[01:46:45]` 才会真的相信"只交表格"这条规则。

---

## 6. 一个反直觉的发现

**老师说"不用做"的话，和说"必须做"的话一样重要。**

- "you don't need to show me how to draw" → 不用画树
- "you don't need to model it yourself" → 不用建模
- "no python programming question" → 不用准备代码

这些"减法"信息能省掉大量无效准备。所以 `intel.py` 的关键词表里要包含 `don't` / `do not` / `no … question`。

---

## 7. 如果什么都挖不到

有些课没有录屏、lab 也不含真题。这时候：

1. 用**考试须知**定范围（覆盖哪几讲、什么题型）
2. 用**讲义的"Today / Outline"页**定重点（老师列出来的就是他认为重要的）
3. 用**每讲最后一页的 Summary** 定考点（Summary 页几乎就是出题清单）
4. 退回到"全面覆盖"策略，把时间按 `exam_weight` 平均分配
