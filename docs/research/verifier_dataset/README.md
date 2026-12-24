# 验证器数据集 v1（Verifier Dataset）

> 2026-12-24 ｜ 把 12-17 起 18 步深挖里散落的 **candidates / matches / verdicts** 统一成一张表。
> 文件：`verifier_dataset.csv`（11,899 行 × 18 列，8.9 MB，UTF-8 BOM）、`verifier_dataset.jsonl`（12 MB）、`verifier_dataset_stats.json`、`build_verifier_dataset.py`
> 行数：**11,899** ｜ 论文数：**751**（按 line+paper_id 去重）｜ 去重后唯一 candidate：**9,713** ｜ 4 条线：E（推理型）/ AblationBench / PaperAudit / FLAWS

## 一、它是什么

一行 = **一条机检候选**（一条批评 / 一条缺消融建议 / 一条错误检测 finding / 一条 FLAWS chunk）
 + **它的事实依据**（逐字 quote）
 + **它的判定**（verdict：命中人类金标 / 被 judge 判对 / 否）。

这是「**候选 → 证据 → 判定**」的三元组，可直接用来训 / 评一个 **verifier**（给定 claim + 原文 → 该不该信、依据在哪）。

## 二、列（18）

| 列 | 含义 |
|---|---|
| `id` | `VD000001` … 行号 |
| `line` | `E`（推理型）/ `AblationBench` / `PaperAudit` / `FLAWS` |
| `step` | 来源步号（7/8/9/12/13/14/14b/15/16/17/18）|
| `split` | 数据划分：`dev`（25 篇 E 开发）/ `holdout`（35 篇 E 验收）/ `test40` / `test300` / `PaperAudit-517` / `FLAWS-GEMINI-NON_ML` |
| `paper_id` | 论文 id（AblationBench 是 name、PaperAudit 是下标字符串）|
| `paper_title` | 标题（E / AblationBench 有；PaperAudit 无）|
| `item_type` | E 的 type（assumption/overclaim/logic_gap/definition/setting）或 PaperAudit 的 error_type |
| `claim` | 机检的主张（E: claim；AblationBench: `name \|\| ablated_part`；PaperAudit: error_explanation；FLAWS: chunk 文本）|
| `evidence_quote` | **逐字 quote**（E: claim_quote；AblationBench: anchor evidence；PaperAudit: error_location；FLAWS: chunk）|
| `anchor_ok` | `1`/`0`/空：quote 归一化后是否是原文的逐字子串（**重算**，含大小写折叠+去空白）|
| `premise_quote` | E：premise_quote（相关假设/证据的逐字原文）|
| `anchor_premise_ok` | 同上的逐字命中 |
| `verdict` | `1` = 命中 / 判对；`0` = 未命中；**空 = 未判**（如 holdout 的单次采样、FLAWS 逐 chunk 无金标）|
| `verdict_basis` | `gold_match:deepseek`（E：deepseek 判官把候选与人类金标配对）/ `judge:LM`（AblationBench 官方判官）/ `judge:deepseek-match`（PaperAudit）/ 空 |
| `gold_text` | 命中的金标原文（E: 该篇人类评审问题点 / PaperAudit: gt error_location），未命中为空 |
| `gold_is_e` | E：命中的 gold 是否属于 E 类金标（`1`/`0`）；其他线空 |
| `generator` | 谁生成的：`deepseek-v1-t0` / `deepseek-v1-t0.7` / `deepseek-v1-t1.0` / `deepseek-v3gap` / `deepseek-v2` / `qwen-v1` / `ds3-union` / `ds4-union` / `union-ds+qwen` / `v18-baseline` / `deepseek-planner` / `glm-planner` / `qwen-planner` / `union-top5` / `deepseek` |
| `meta` | JSON：E 的 `why/check/gap/src`；AblationBench 的 `name/ablated_part/action/replacement/score/in_base/in_rerank`；FLAWS 的 `fuzzy/paper_correct/paper_hit`；PaperAudit 的 `error_type/anchor_retried` |

## 三、覆盖（11,899 行）

| 线 | 行数 | verdict 1 | verdict 0 | 空 | anchor 1/可评 |
|---|---:|---:|---:|---:|---:|
| **AblationBench** | 5,045 | 876 | 4,169 | 0 | 740 / 777（4,268 行无 anchor：rerank union 没做锚定）|
| **E（推理型）** | 4,622 | 742 | 2,784 | 1,096 | 4,342 / 4,622 = **93.9%** |
| **PaperAudit** | 1,630 | 362 | 1,268 | 0 | 1,619 / 1,630 = **99.3%** |
| **FLAWS** | 602 | — | — | 602 | 555 / 602 = **92.2%** |

按 generator（节选）：

| line | generator | split | n | verdict 1 | anchor |
|---|---|---|---:|---:|---:|
| E | deepseek-v1-t0 | dev | 199 | 43 | 188/199 |
| E | deepseek-v1-t1.0 | dev | 186 | 38 | 165/186 |
| E | qwen-v1 | dev | 200 | 59 | 197/200 |
| E | ds4-union | dev | 556 | 141 | 515/556 |
| E | ds4-union | holdout | 782 | 128 | 719/782 |
| E | v18-baseline | dev | 184 | 16 | 179/184 |
| AblationBench | qwen-planner | test300 | 554 | 155 | 538/546 |
| AblationBench | union-top5 | test300 | 3,754 | 560 | — |
| AblationBench | union-top5 | test40 | 496 | 89 | — |
| AblationBench | deepseek-planner | test40 | 81 | 19 | 49/71 |
| AblationBench | glm-planner | test40 | 80 | 25 | 73/80 |
| PaperAudit | deepseek | PaperAudit-517 | 1,630 | 362 | 1,619/1,630 |

## 四、怎么用

1. **训 / 评 verifier**：`(paper_id, claim, evidence_quote, anchor_ok) → verdict`。
   - 正例：verdict=1（742 E + 876 Ablation + 362 PA）；
   - 负例：verdict=0（4,169 Ablation + 2,784 E + 1,268 PA）。
2. **错误分析**：E 的 `gold_is_e` 可区分「命中 E 金标」与「命中非 E 金标」（E 覆盖率的分子只算 gold_is_e=1）。
3. **锚定分析**：`anchor_ok` 与 `verdict` 的交叉 → 锚定能不能预测命中。
4. **retriever/ranker 训练**：AblationBench union 的 `meta.score`、`in_base`、`in_rerank` 可做排序信号。

## 五、边界 / 注意

- **verdict 不是人工金标**：E 的 verdict 来自 deepseek 判官配对、AblationBench 来自 LM 判官、PaperAudit 来自 deepseek match。都是 **LLM 判断**。
- **E 的 holdout 单采样（4 个状态）没有单独 match** → verdict 空（1,096 行）。只有 ds4-union holdout 有判（782 行）。
- **anchor_ok 是重算的**（`re.sub(r'\s+','',s).lower()` 子串）——与早先各报告的数字略有 ±1pt 出入。
- **FLAWS 没有逐 chunk 的 verdict**（只有 paper 级 `meta.paper_correct`）。
- **行之间有重复**（同一 candidate 出现在多个 generator 里，例如 union 与单采样重叠）→ 训练要按 `claim/quote` 去重。
- PaperAudit 只有 324/517 条（qwen 欠费中断那批）→ 参与本表的是这 324 条的 findings。

## 六、下一步（建议）

- **去重后**统计：唯一 candidate 数、唯一 (claim, verdict) 对。
- 训一个 **小 verifier**：输入 `claim + quote`，输出 `verdict`（或与 human gold 的概率）→ 用它给新候选打分 → **自学习闭环的第一步**。
- 把 E 的 `gold_is_e=1` 子集单独存 → 作为 "E 命中真值" 的评估集。
