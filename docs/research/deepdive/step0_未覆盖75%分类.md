# 步0 报告：2,274 条人类问题点里，"深"的那部分长什么样

> 日期：2026-12-17 ｜ 样本：60 篇 ICLR2024（30 Accept / 30 Reject）的 2,274 条人类问题点
> 方法：随机抽 200 条（seed=20261217），用 glm-5.3 按 9 类口径分类（每批 8 条，低温）
> 文件：`_深挖_步0_数据/`、`_深挖_步0_人类问题点分类.png`

---

## 一、结论先行

| 组 | 条数 | 占比 |
|---|---:|---:|
| **推理型**（A 数值 / B 贡献缺证据 / C 消融实验 / D 基线文献 / E 假设结论） | **115** | **57.5%** |
| **表层 / 可锚定**（T1 文字格式 + T2 局部事实一致） | 49 | 24.5% |
| **整体判断**（J：novelty / 重要性 / 取舍） | 18 | 9.0% |
| **套话 / 无法判断**（O：截断套话、无实质） | 18 | 9.0% |

**三条结论：**

1. **现有引擎的 25% 覆盖率 ≈ 表层 24.5%**。可逐字锚定的问题我们基本已经吃掉了——剩下 75% 不是"再挖一点引文"能拿到的。
2. **剩下 75% 的主体是推理型，占全体 57.5%**。其中最大的一类不是"数值对不上"（只有 3%），而是 **E 假设/设置/结论的推理漏洞（20%）**、**C 消融/实验覆盖（15%）**、**B 贡献缺证据（11.5%）**。
3. **先做 B+C 最划算**：两类合计 26.5%，需求最大、且是清单比对（贡献清单 ↔ 实验清单），自动化程度最高。**D 基线（8%）** 是唯一真正要接文献知识的。**E（20%）** 最难，接近人类评审的"读懂了才能说"那一层。

---

## 二、分类分布

```
E 假设/设置/结论推理   40  20.0%   ████████████████████████████████████████
C 消融/实验覆盖        30  15.0%   ███████████████████████████████
B 贡献 vs 证据         23  11.5%   ███████████████████████
T1 文字/格式           31  15.5%   ███████████████████████████████
T2 局部事实/一致       18   9.0%   ██████████████████
J 整体判断             18   9.0%   ██████████████████
D 基线/文献对照        16   8.0%   ████████████████
A 数值主张 vs 证据      6   3.0%   ██████
O 套话/无法判断        18   9.0%   ██████████████████
```

**按决策分**（抽样里 Accept 85 / Reject 115）：

| | Accept (n=85) | Reject (n=115) |
|---|---:|---:|
| 推理型 | 50 (58.8%) | 65 (56.5%) |
| 表层 | 20 (23.5%) | 29 (25.2%) |
| J | 7 (8.2%) | 11 (9.6%) |
| O | 8 (9.4%) | 10 (8.7%) |

> 两档分布基本一致——深层问题不是"拒稿论文才有"。

---

## 三、每类长什么样（抽样实例）

| 类 | 人类评审原话（截断） | 缺的是什么能力 |
|---|---|---|
| **A** 数值主张 | "According to Table 5, Compared with No Global, BarLeRIa achieves 72.2 on RefCOCO using 2.21M, while without GST, the model achieves 71.4 using 0.39M." | 抽主张 → 查表 → 复算 |
| **B** 贡献缺证据 | "Unlike the proposed algorithm 1, the experiments in this paper, on the other hand, mainly compare networks trained on two datasets 'with' and 'without' shortcut." | 贡献清单 ↔ 实验清单 |
| **C** 消融覆盖 | "Lack of experiment on more advanced architectures."；"The model size, computational cost, etc should be explained to support this figure." | 实验清单 ↔ 应做清单 |
| **D** 基线文献 | "Or perhaps, a comparison to A3C, since that is the algorithm the current paper is based on?"；"There's a line of research called Programmatically Interpretable RL (PiRL)..." | 领域文献知识 |
| **E** 推理漏洞 | "When the input *does* fit in the transformer's context window, most results that I've seen are not that bad."；"One would think that algorithms based on neural networks would perform quite differently than a kernel-based approach using a single poorly chosen kernel." | 前提+知识+推理链 |
| **T1** 文字格式 | "Perhaps could be better presented in a table." | 逐字可锚定（已有） |
| **T2** 局部一致 | "Some notations in Algorithm 1 are not mentioned in Section 3 and Section4..." | 同篇可对照（已有） |
| **J** 整体判断 | "Determinant normalization is not too common approach."；"why such analyses is nontrivial..." | 评审经验/主观取舍 |
| **O** 套话 | "This is a critical point that is not addressed by the authors."（截断） | 无实质 |

---

## 四、对"补齐"路线的修正

原来我建议 "A → B/C → D → E"（按可验证性排序）。**数据说需求排序是 E > C > B > T1 > D > A**。两条线取折中：

| 优先级 | 做什么 | 理由 | 验收（在 60 篇上） |
|---|---|---|---|
| **1** | **B+C 清单比对**（贡献清单↔实验；组件清单↔消融） | 需求 26.5%、可自动化、前提可锚定 | 新增匹配金标 ≥ 50 条；前提锚定 100%；人工抽 30 条误报 < 20% |
| **2** | **D 接 QCL**（同任务高引论文的基线集合） | 需求 8%，唯一用"已有知识" | 新增匹配 ≥ 20 条；知识来源可溯源（哪篇论文的哪个表） |
| **3** | **A 数值复算** | 需求只 3%，但最硬、可复算，适合当"零误报"招牌 | 复算全对；可复算率 100% |
| **4** | **E 推理型** | 需求 20% 最大，但最难 | 先只做"疑点提问"形态（不判对错），人工判有用率 |

一句话：**"深"的大头是清单化（B+C 26.5%），不是数值复算（3%）；真正靠知识的是 D（8%）；最难的是 E（20%）。**

---

## 五、口径与局限

- **抽样是全体随机**（2,274 → 200），不是"逐条标记的未覆盖集"：`exp_ag_final.json` 只存了每篇的 `cov_pct` 汇总，没存逐条"哪条被覆盖"的匹配。用表层 24.5% ≈ 覆盖率 25% 做旁证，说明分布与覆盖/未覆盖同构。
- **分类器是 LLM**（glm-5.3）单模型判断，输入只有"问题点单句 + 标题"，没有看全文 → D/E/T2 之间会有误判。
- **一致性**：随机 60 条用另一模型（deepseek-v4.1-flash-1017）复判：**逐类一致 49/60 = 81.7%，分组一致 58/60 = 96.7%**。
- 人类问题点本身可能被截断（如 "7."），无法判断的 9% 已归 O。
- 全部数据与分类理由（`why` 字段）在 `_深挖_步0_数据/分类200_合并.json`，可逐条复核。
