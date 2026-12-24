# 步13：300 篇收敛器（没复现）+ PaperAudit / FLAWS 两段式（2026-12-22 深夜）

> 云端 `/home/ubuntu/`：`rab_cloud/state_rerank300.json`、`pa/pa_state.json`、`flaws/flaws_state.json`
> 2026-12-22 23:55 汇总。**300 篇的"rerank 正收益"没有复现，要撤回。**

---

## 一、300 篇 k=5 + rerank：**40 篇的 +10% 不成立**

同一批 300 篇 test（seed 42），k=5 官方设置，judge=qwen（GLM 仍 429）。

| 方案（N=300）| P | R | F1 | 命中篇 | overlap/555 | plans |
|---|---:|---:|---:|---:|---:|---:|
| **BASE** 单采样（k=5）| 0.170 | **0.502** | **0.240** | 193 | 249 | 1500 |
| UNION（3 采样，不 rerank）| 0.110 | 0.673 | 0.179 | 221 | 370 | 3754 |
| RERANK（critic top5）| 0.161 | 0.390 | **0.215** | 142 | 216 | 1500 |

**同一个 run 里的 40 篇子集**（= 之前 meta40）：

| 方案（N=40）| P | R | F1 |
|---|---:|---:|---:|
| BASE | 0.181 | 0.483 | 0.246 |
| RERANK | 0.217 | 0.472 | **0.282**（+15%）|

→ 子集上还涨；**全 300 篇上 RERANK 0.215 < BASE 0.240（-10%）**。
→ 逐篇：rerank 好 74 / 差 79 / 平 147；"BASE 有命中而 RERANK 没有" 65 篇 vs "RERANK 独有" 14 篇。
→ **步12 的「多智能体收敛器 +10%」是 40 篇子集的乐观结果，撤回；当前正确结论：k=5 下最简单单采样 baseline F1 0.240 最好。**

### 为什么？（诊断）

1. **critic 打分信号很弱**：union 3754 条候选里，命中 560 条均分 6.83，未命中 3194 条均分 6.42；237/300 篇的 top 分是并列（tie）。
2. **近重复吃名额**：union 去重阈值 Jaccard≥0.5 太松 → rerank top5 里 **264/300 篇有近重复对**（Jaccard≥0.3，571 对）。例：`Missing ablation: gradient clipping and large learning-rate robustness` 与 `Gradient clipping ablation` 同时进 top5 → 5 个名额被同义候选占掉。
3. 结果：rerank 把召回从 0.502 砍到 0.390（precision 也没救回来）。

### 下一步（若继续）

- 先去重（同义合并：词集包含/词干化/嵌入相似）→ 再排序；
- reranker 换成"多采样共识 + critic"融合，或者干脆不做 rerank；
- 或按每篇 gold 数取 top-k（不用固定 5）。

---

## 二、FLAWS 两段式（GEMINI_NON_ML，67 篇）**已跑完**

| 指标 | 值 |
|---|---:|
| 论文数 | 67（Gemini 2.5 Pro 注入的非 ML 子集）|
| 命中（≥1 条预测被判对）| **27 / 67 = 40.3%** |
| 预测 chunk 数 | 602（avg 9.0/篇，k≤10）|
| **逐字锚定** | **555 / 602 = 92.2%** |
| 锚定（逐字 or fuzzy≥0.8）| 585 / 602 = 97.2% |

- 论文自报：**GPT-5 最高 39.1%（k=10，全量 713）** → 我们用 qwen3.8-flash 在这个 non-ML 子集上 40.3%，**同量级**（不可直接比：子集、LaTeX 文本截断 120k chars 不是 PDF、判官是 deepseek 复现的官方 evaluation prompt）。
- 流程：官方 identification prompt（k=10，word_limit=120，qwen）→ 逐字锚定核对（norm substring）→ 官方 evaluation prompt（deepseek）判 CORRECTLY/INCORRECTLY；至少 1 条判对 = hit。

## 三、PaperAudit 两段式（517 条，592 金标，8 类）——跑了一半崩了，已修好重启

- 数据：`rl_data/test.jsonl` 517 条（592 金标错误，avg 1.15/条，8 类：evidence_data_integrity 113、experimental_design_protocol 108、method_logic_consistency 99、reference_background_fabrication 80、claim_interpretation_distortion 77、rhetorical_presentation_manipulation 58、ethical_integrity_omission 49、context_misalignment_incoherence 8）。
- 流程：官方 detection prompt（qwen）→ **逐字锚定**（error_location 若逐字命中即 ok，不中则让模型回原文找引文重试）→ 官方式 match 判官（deepseek）。
- **事故**：00:42 启动 → 05:06 跑到 230/515 时 crash：`json.dump` 时 worker 线程在改 dict → `RuntimeError: dictionary changed size during iteration`；state 被写坏，只能救回前 29 条（用 raw_decode 逐条恢复）。
- **已修**：worker 只读拷贝、主线程统一写回；恢复 29 条 + 重启 → **todo 488，23:52 重新开跑**（`run_pa2.log`），约 4 小时。
- **29 条恢复样本的早期数字**（不可当结论）：hit 22/37 金标，preds 155，matched 28 → macro R 0.61 / P 0.29 / F1 0.34；锚定 153/155 = **98.7%**。
- 待办：明早拉 `pa_state.json` 算全量 P/R/F1 + 锚定率。

---

## 四、产物

- 本地：`cloud_state_rerank300.json`、`cloud_state_rerank300` 分析、`cloud_flaws_state.json`、`cloud_pa_state.json`（29 条恢复）
- 云端：`/home/ubuntu/rab_cloud/`、`/home/ubuntu/pa/`、`/home/ubuntu/flaws/`（含 GEMINI_NON_ML 解压数据）
- 脚本：`.tmp/rab_rerank.py`（支持 RAB_STATE）、`.tmp/pa_two_stage.py`（已修并发）、`.tmp/flaws_two_stage.py`
