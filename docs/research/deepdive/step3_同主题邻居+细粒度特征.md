# 步3 结果：同主题邻居 + 细粒度特征（拉多拉细）—— 新增 7 条命中

> 日期：2026-12-17 20:05 ｜ 数据：QCL 全库 + 1,000 篇金标 fulltext（去重后 334 篇）
> 模型：glm-5.2（匹配）｜ 文件：`.tmp/qcl_neighbors.py`、`fine_feats.py`、`fine_eval.py`

## 一、这轮做了三件事

| 子项 | 做法 | 结果 |
|---|---|---|
| **A. 同主题邻居（QCL）** | FTS 标题检索 + df 过滤 → 每篇 50 篇近 5 年相似论文 → 邻居上的特征普及率 | 28 篇出 47 条；命中 6 个金标（**无新增**，全被步2覆盖）|
| **B. 特征拉多拉细** | 自造 **25 个**正则特征（QCL 类 15 个 + 新增 10 个：sensitivity / failure_analysis / complexity / theory / zero_shot / few_shot / scaling / reproducibility / appendix / multiple_datasets），在 334 篇金标 fulltext 上算 | 54 篇出 **132 条**；命中 **22** 个金标，其中 **7 个是步2 没命中的新增** |
| **C. 同主题邻居（金标内）** | 334 篇内按标题+摘要 TF-IDF 余弦取 top20 邻居，算细粒度特征普及率 | 同上 B（B 的邻居就是这 20 篇）|

> 注：QCL 里的 `dr_`（ICLR2024 金标）**没有 fulltext**（只有摘要），所以细粒度特征只能在 334 篇有全文的金标内自算（基础 = 其余 274 篇）。

## 二、数字

**命中（去重后不同人类问题点）**

| 路线 | 产出问题 | 匹配条数 | 命中金标 | 占 2,274 |
|---|---:|---:|---:|---:|
| 步2：同会议基线（ICLR2024 4,094 篇 × 21 特征）| 104 | 23 (22.1%) | 24 | 1.06% |
| A：QCL 同主题邻居 × 21 特征 | 47 | 7 (14.9%) | 6 | 0.26% |
| B：细粒度特征 × 金标内同主题邻居 | 132 | 22 (16.7%) | 22 | 0.97% |
| **合并（步2 ∪ A ∪ B）** | — | — | **31** | **1.36%** |

- 步2 与 B 的重叠 15 个；**B 独有 7 个**；A 没有独有贡献。
- 三路并集 **31 / 2,274 = 1.36% 新增覆盖**。

**B 的命中按特征（命中数）**

| 特征 | 命中 |
|---|---:|
| 缺少对新颖性/贡献的明确陈述 | 8 |
| 没有与 SOTA/最强方法的对比 | 6 |
| 缺少局限性讨论 | 2 |
| 没有报告计算开销/算力预算 | 2 |
| 只在少量数据集上评测 | 1 |
| 没有讨论结果的重要性/显著性 | 1 |
| 超参数设置/敏感性没有交代 | 1 |
| 没有相关工作对比表 | 1 |

**B 独有的 7 条新增**（步2 没抓到的）：
- `1d2cLKeNgY`「UDA is a popular topic... expected to compare against more recent SOTA DA/UDA」
- `jsWCmrsHHs`「lack of evaluation on other scheduling problems limits the generalizability」 ← `multiple_datasets` 新特征抓的
- `oOGqJ6Z1sA`「I could not grasp the contributions of this study, especially the novelty」
- `vmiV4Z99lK`「It is not clear what the novelty of this work is」
- `imuVEKaU3b`「Novelty is somewhat low ...」(J 类)
- `Xlayxj2fWp`「not clear how certain terms in the score function is selected」← 超参数/敏感性
- `fDaLmkdSKU`「why such analyses is nontrivial/fundamentally harder」← 新颖性/重要性

## 三、结论

1. **"特征拉多拉细"有效**：新增 10 个细粒度特征中，`multiple_datasets`（跨数据集评测）与 `hyperparameter/sensitivity` 各贡献了步2 没有的命中；命中从 24 → 31（+29%）。
2. **"同主题邻居"单独用不如同会议基线**（6 vs 24）：50 个邻居 × 0.5 阈值太严，很多特征阈值过不去；但**把邻居当作"参照系"用于细粒度特征时可用**。
3. **最有信号的特征没变**：新颖性/贡献陈述（8）、SOTA 对比（6）、局限性（2）、算力（2）—— 与步2 一致。
4. PwC 数据集/基线对照**这轮没做成**：① 59 篇 dr_ 论文在 `pwc_paper_map` 里 0 命中（PwC 只映射 arxiv 论文）；② 用 PwC 的 7,432 个数据集名做全文匹配，大量误命中（math/based/general… 这些是通用英文词）→ 噪声不可用。要做得换方法（LLM 抽任务/数据集 + 人工校验）。

## 四、下一步（如果还继续）

1. **大基线上的细粒度特征**：QCL 有 363,756 篇有全文的论文，可在上面批量算这 25 个特征 → 得到一个更大的"领域标准"（现在是 274 篇的小样本）。
2. **PwC 换路径**：用 LLM 抽论文的 task/dataset 清单（不是字符串匹配），再对照 PwC 的 task→常用数据集；或者直接用"同主题邻居论文的表格"作对照。
3. **覆盖"缺实验/缺基线"**（金标里最大的一块）需要别的数据源（论文表格抽取），这轮没碰。
4. 31 条命中都还没有做**误报判定**（需要人工抽检），下一步应抽 30 条判对错。

## 五、产物

- `.tmp/qcl_neighbor_eval.json` / `_matched.json` — QCL 邻居版缺口与匹配
- `.tmp/fine_feats.json` — 25 特征 × 334 篇矩阵 + 普及率
- `.tmp/fine_gaps.json` / `fine_eval.json` — 细粒度缺口与匹配
- `.tmp/fine_union*.txt` — 命中并集
- `.tmp/qcl_neighbors.py`、`fine_feats.py`、`fine_eval.py` — 脚本
