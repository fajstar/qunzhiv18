# 步8：三模型对比（云端 40 篇，AblationBench ReviewerAblation）

> 日期：2026-12-18 01:20 ｜ 服务器 139.155.129.66 ｜ 数据：test 40 篇（seed 42）
> 官方 planner prompt + 官方 judge prompt + 官方 metric ｜ 锚定后置（两段式）+ 失败重试一轮

## 一、配置与结果

| planner | judge | anchor | P | R | F1 | 命中篇 | overlap | 锚定 pre → post |
|---|---|---|---:|---:|---:|---:|---:|---|
| deepseek-chat | qwen3.8-flash | deepseek | 0.196 | 0.200 | 0.198 | 13/40 | 19/80 | 49/81 60% → 60% |
| **qwen3.8-flash** | glm-5.3-flash | qwen | **0.315** | **0.315** | **0.315** | **20/40** | **28/80** | 78/80 98% → **80/80 100%** |
| glm-5.3-flash | qwen3.8-flash | glm | 0.236 | 0.247 | 0.239 | 16/40 | 25/80 | 64/80 80% → **73/80 91%** |

- 每组都是 **planner ≠ judge**（异模型判官），避免自判；但三组的 judge 不完全相同（qwen 组判官是 glm，另两组是 qwen）——不是严格控制的 A/B。
- 对比：论文报告的最好 LM ~0.45（全 350 篇）；MaaS/glm-5.2 的 12 篇 pilot 是 0.167。
- deepseek 配置是 40 篇里最先跑的，**当时没有重试逻辑**（所以 pre=post）；qwen/glm 组带了重试。

## 二、结论

1. **qwen 在这任务上明显最好**：F1 0.315（vs glm 0.239、deepseek 0.198），命中 20/40 篇、overlap 28/80。
2. **锚定率与模型强相关**：qwen 98% 起始（重试后 100%）、glm 80%（重试后 91%）、deepseek 60%。
3. **锚定失败重试有效**：glm 从 64/80 → 73/80（+9 条救回）、qwen 78/80 → 80/80（+2）。
4. **qwen 的 0.315 已到论文最好（0.45）的 ~70%**，且判官不是同一模型（glm 判），没有明显自判偏差。
5. 三组都是"官方 planner prompt 直接跑"，**还没加我们的锚定要求到 planner**——锚定是后置的、不损伤 recall（这是步6 的结论）。

## 三、qwen 组的命中示例

| 论文 | 命中的缺失消融建议 |
|---|---|
| `MF_LAL`（多保真药物生成）| "Active Learning Fidelity Progression Ablation" |
| `Video_STaR` | "Missing Ablation: Label Verification Filtering" |
| `Shh__don_t_say_that`（LLM domain certification）| "Guide Model Capacity and Training Ablation" |
| `xLSTM_Mixer`（时间序列）| "Variate ordering robustness ablation"、"Multi-view construction ablation" |
| `A_Robustly_and_Effectively_Optimized_Pretrai` | "Decoder attention dropout ablation"、"Mid-level masked token insertion position and ratio ablation"、"Reconstructed target normalization scope ablation"（3/3 全中）|
| `DPO_Diff`（离散提示优化）| "Shortcut Gradient Design Ablation" |
| `NatureLM_audio` | "Audio encoder backbone ablation" |
| `I_Want_to_Break_Free` | "Missing Ablation 3: Alter communication rules and turn-taking protocol" |

## 四、局限

- n=40（test 抽 40/300）；单次运行，没有多次采样方差。
- 判官：每组不同（glm vs qwen），可能带一点判官偏差 → 需补一次"同判官重判"。
- 模型名：`deepseek-chat`、`qwen3.8-flash`、`glm-5.3-flash`（服务器 `.env` 配置，GLM reasoning_effort=low）。
- 锚定重试只做了一轮；deepseek 组没有重试。

## 五、下一步

1. **同判官重判**：用同一个判官（比如 qwen）把 deepseek/glm 的 plan 重判一遍，排除判官差异。
2. **qwen 配置扩到 300 篇**（40 篇约 15 分钟 → 300 篇约 1.5–2 小时；可后台跑）。
3. **deepseek 的 plan 补锚定重试**（看 60% 能救回多少）。
4. 把两段式套到 PaperAudit / FLAWS。

## 六、产物

- 云端 `/home/ubuntu/rab_cloud/`：`state.json`（deepseek）、`state_qwen.json`、`state_glm.json`、`run_glm.log`、`rab_cloud2.py`
- 本地：`_深挖_步8_数据/`（三份 state + meta + prompts + 脚本）
