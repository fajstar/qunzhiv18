# 步2 结果：领域对照（QCL 全库特征普及率）—— 从 0 到 24

> 日期：2026-12-17 19:10 ｜ 数据：QCL 全库（908,971 篇，含 59/60 篇 ICLR2024 精确命中）
> 模型：glm-5.2（匹配）｜ 代码：`.tmp/qcl_*.py`｜ 数据：`.tmp/qcl_domain_eval.json`

## 一、做了什么

1. **定位**：60 篇 ICLR2024 论文按标题在 QCL 全库精确命中 **59 篇**（pid 为 `dr_…`，venue=ICLR，year=2024）。
2. **拿特征**：`paper_tags` 表对每篇有 21 个 `feat_*`（是否做了消融/算力预算/局限性/hyperparameter/SOTA 对比/相关工作表/……）。
3. **建领域基线**：同会议同年 **ICLR 2024 4,094 篇**，算每个特征的普及率：
   - SOTA 对比 61.1%｜算力预算 82.5%｜局限性 74.0%｜hyperparameter 68.0%｜新颖性陈述 62.9%｜相关工作表 86.4%（消融 46.5%）
4. **找缺口**：目标没有、而 ≥50% 同行有的特征 → 报「缺 X」。
5. **金标匹配**：把「缺 X」问题（中文）与 2,022 条人类问题点（英文）配对（glm-5.2，同一步0/1的匹配器）。

## 二、结果

| 指标 | 数值 |
|---|---|
| 有缺口的论文 | 53 / 59 |
| 产出问题 | **104 条**（约 2 条/篇）|
| 与金标匹配 | **23 / 104 条**（22.1%）|
| 命中的不同人类问题点 | **24 / 2,022**（1.19%）|
| 对比：步1（组件↔消融清单）| **0 / 198** |

**按特征：产出 / 命中**

| 特征 | 产出 | 命中 | 命中率 |
|---|---:|---:|---:|
| 没有与 SOTA/最强方法对比 | 23 | 10 | **43%** |
| 缺少新颖性/贡献的明确陈述 | 17 | 6 | **35%** |
| 没有讨论结果的重要性/显著性 | 3 | 1 | 33% |
| 没有报告计算开销/算力预算 | 14 | 3 | 21% |
| 缺少局限性讨论 | 18 | 3 | 17% |
| 没有相关工作对比表 | 9 | 1 | 11% |
| 超参数设置/敏感性没交代 | 17 | 0 | 0% |
| 结论断言没有留余地 | 3 | 0 | 0% |

**命中的例子**（O=我们 | H=人类评审）
- `tmBKIecDE9` O:「没有与 SOTA/最强方法对比」｜H:「The paper could benefit from a more extensive comparison to other methods」
- `tmBKIecDE9` O:「没有报告计算开销/算力预算」｜H:「There is a lack of discussion on the computational cost and efficiency aspects of implementing Motif.」
- `kiwyQsZIGP` O:「没有报告计算开销」｜H:「The paper does not address the computational cost associated with developing and implementing...」
- `jolYuxpVn1` O:「没有与 SOTA/最强方法对比」｜H:「The study lacks comparative baselines using non-LLM models or previous LLM-based systems」
- `vmiV4Z99lK` O:「没有与 SOTA/最强方法对比」｜H:「there are no comparisons with state-of-the-art post-training quantization methods」
- `CAqdG2dy5s` O:「没有报告计算开销/算力预算」｜H:「The lack of computational performance analysis, especially concerning the scalability...」

## 三、和步1 对比的结论

- **方向对了**：同样"清单式"，换成**领域对照**后命中从 0 → 24 条（22.1% 的单条命中率）。
- **最有信号的两项**是 **SOTA 对比（43%）** 和 **新颖性/贡献陈述（35%）**；「算力预算」「局限性」也有 ~1/5 命中。
- **超参数（0/17）与 claim hedging（0/3）** 是无效特征——不该报。

## 四、局限（这版还是 v0）

1. **基线太粗**：用的是"同会议同年 4,094 篇"，不是"同主题"。应在同主题邻居上算普及率，才能说"你这个方向的论文都做了 X"。
2. **特征只有 21 个**：能不能覆盖"缺数据集/缺基线/缺架构/缺设置"这类 C/D 类，取决于有没有对应的特征或对照数据。
3. **阈值/准确性**：>50% 就报 → 有些"缺"其实不成立（如 82.5% 的算力预算率存疑；可能是特征抽取的假阳性）。
4. **命中 ≠ 误报低**：22% 命中是下限，未命中的 80% 里可能还有真实但人类没提的；要算误报需人工抽检。
5. 有 1 篇（60 篇中的 1 篇）在 QCL 里没找到对应。

## 五、下一步（建议）

1. **同主题邻居**：用标题+摘要找 top-K 相似论文 → 在邻居上算特征普及率/常用数据集与基线 → 更准的"领域标准"。
2. **扩特征**：从 `pwc_scores`（task/dataset/metric/model）取"该任务常用数据集"，对比本文数据集 → 抓「缺数据集/缺基线」。
3. **保留项**：只保留有信号的 SOTA 对比 / 算力预算 / 局限性 / 新颖性陈述；砍掉超参数与 claim hedging。
4. 若要算覆盖率：24 条命中的金标若都未在旧引擎 25% 覆盖内，则覆盖率 ≈ **+1.1pt**（24 / 2,274）。

## 六、产物

- `.tmp/qcl_domain_v0.json` — 每篇目标特征、领域普及率、缺口
- `.tmp/qcl_domain_eval.json` — 104 条问题与匹配对
- `.tmp/qcl_tgt_pids.json` / `qcl_hits.json` — 60 篇 → QCL pid 的映射
- `.tmp/qcl_*.py` — 全部脚本（建基线、评估、汇总）
