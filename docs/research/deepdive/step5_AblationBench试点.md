# 步5 结果：AblationBench 试点（同行 benchmark 对照）

> 日期：2026-12-17 22:15 ｜ 数据：ReviewerAblationBench test 抽 12 篇（seed 42）
> 模型：glm-5.2（planner / judge）｜ 文件：`.tmp/rab_*.py`、`rab_out.json`、`rab_judged.json`

## 一、怎么做的

1. **数据集**：`ai-coscientist/reviewer-ablation-bench`（HuggingFace，经 hf-mirror resolve URL 下载 parquet：test 300 篇 + dev 50 篇 = 官方 350 篇）。每篇含 paper 标题/摘要/全文（GitHub LFS 的 md，经 `media.githubusercontent.com` 下载）、官方评审、`num_ablation_suggestions`（评审建议的缺失消融条数，均值 1.85）。
2. **我们的检出**：复用步1 的原型（抽 components/experiments/ablations → 找"组件无对应消融"）→ 把 C 类 issue 转成 AblationBench 的 plan 条目（`ablated_part`=组件名，`action`=REMOVE）。
3. **官方判官**：用仓库 `config/simple_lm/judge_missing_ablation_suggestions.yaml` 的 prompt（system+user 原样替换 placeholders），glm-5.2 判每条 plan 是否 `appears_in_review`。
4. **官方口径 metric**（读自 `ablation_bench/judge/simple_lm.py`）：
   `overlap = min(#appears_true, num_gold)`，`precision = overlap/(overlap+non_existing)`，`recall = overlap/num_gold`，`f1` 同常规。
5. **同条件对照**：用仓库 `config/simple_lm/plan_missing_ablations.yaml` 的 planner prompt（同一模型 glm-5.2、同 12 篇、`num_ablations` 设为该篇金标条数）生成 plan → 同一判官。

## 二、结果（12 篇均值）

| 系统 | Precision | Recall | F1 | 有命中的论文 |
|---|---:|---:|---:|---:|
| **我们（组件↔消融）** | 0.042 | **0.083** | 0.056 | 1 / 12（Video_STaR）|
| **他们的 planner prompt（同模型）** | 0.167 | **0.167** | 0.167 | 2 / 12（On_Policy_PG、Video_STaR）|
| 他们在论文里报告的最好 LM | — | **~0.45** | — | （全 350 篇）|

**命中例子**
- 我们的：`Video_STaR` → "Parser-Verifier (Label Verification)" 被判定出现在评审里（1 条对、1 条错）。
- 他们的 planner：`On_Policy_PG` → "KL cutoff (δPROPS) ablation" 命中；`Video_STaR` → "Label Verification (Parser-Verifier)" 命中。

## 三、结论

1. **我们这套"组件↔消融"检出，在标准 benchmark 上很差**：recall 0.083，只有他们 planner prompt 的一半（0.167），跟论文报告的最好 LM（0.45）差一个量级。
2. **差距不在"能不能想到消融"**：他们的 planner 用同样的模型能到 0.167（2/12），说明**prompt 形态和任务框架**（要求给出 ablated_part + action + replacement + metrics，要求按重要性排序、最多 k 条）很关键。
3. 我们的 C 类 issue 转化成 plan 时**太贫乏**：只给一个组件名 + REMOVE、"metrics" 是占位——判官按"ablated_part 精确匹配评审建议"判，天然吃亏。
4. **n=12 方差很大**（1-2 篇命中就决定均值）；这个数字只能当 pilot 看。要报得跑满 300 篇（或至少 100 篇）。

## 四、局限（如实）

- n=12（test 随机 12/300）；判官用 glm-5.2（非官方最强模型）；我们自实现 judge 的 prompt+metric（代码照抄 YAML + `simple_lm.py` 的公式，不是跑官方 harness）。
- 对照 planner 的 `num_ablations` 设为该篇金标条数（官方默认是 5）；两边口径一致，但不完全等于论文里报告的设置。
- `paper_source` 截断在 70k 字符（12 篇里有 1 篇 148k，被截）。
- PaperAudit 数据集：README 可读（hf-mirror），全套 220 篇×多文件太大，这轮没下；FLAWS 也没跑。

## 五、下一步（按收益）

1. **把 AblationBench 对照组跑大**（至少 60-100 篇；用官方 harness 或同口径重实现）→ 得到一个能写进材料的数字。
2. **按他们的 plan 规范改我们的"缺消融"输出**：`ablated_part`（精确到组件/机制）、`action`（REMOVE/REPLACE/ADD）、`replacement` 列表、`metrics`、按重要性排序前 k 条——这正是判官能认的形态。
3. **PaperAudit**：下 20-30 篇（含 `paper_synth_*.json` 的 8 类注入错误）→ 测我们的检出在标准错误类型上的 recall/precision（他们的指标是 coverage/precision）。
4. 补**误报率抽检**（35 条命中里没做过对错判定）。

## 六、产物

- `.tmp/rab_full.parquet`（5,910 篇大表）、`rab_test.parquet`（300）、`rab_dev.parquet`（50）
- `.tmp/rab_papers/`（12 篇全文 md）、`rab_sel12.json`
- `.tmp/rab_out.json`（我们的抽取/比对）、`rab_judged.json`（我们 plan 的判官结果）
- `.tmp/rab_planner_out.json`、`rab_planner_judged.json`（planner 对照）
- `.tmp/rab_*.py`（fetch / ours / retry / judge / planner）
