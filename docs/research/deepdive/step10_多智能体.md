# 步10：多智能体第一版（AblationBench 40 篇）—— 加了角色，没涨分

> 日期：2026-12-18 14:10 ｜ 云端 `/home/ubuntu/rab_cloud/` ｜ 同一批 40 篇（seed 42）
> 单智能体基线：qwen planner、glm judge → F1 0.315

## 一、设计（5 个角色，串起来）

| 角色 | 模型 | 干什么 |
|---|---|---|
| **A1 分析员** Analyst | glm-5.3-flash | 抽 `design_choices`（方法的设计选择，avg 11.5 条）+ `existing_ablations`（已做过的消融）|
| **A2 规划员** Planner | qwen3.8-flash | 官方 planner prompt + **分析员清单作为上下文** → 缺失消融建议（≤k）|
| **A3 批评者** Critic | deepseek-chat | 逐条裁：已做过 / 凭空捏造 / 太琐碎 → 丢弃（其余保留）|
| **A4 判官** Judge | glm-5.3-flash | 官方 judge prompt + 官方 metric |
| **A5 锚定** Anchor | qwen3.8-flash | 后置逐字锚定 + 失败重试 |

## 二、结果（40 篇，同一判官 glm）

| 方案 | P | R | F1 | 命中篇 | overlap | plans | 锚定 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **单智能体** qwen（他们的 prompt）| **0.315** | 0.315 | **0.315** | 20/40 | 28/80 | 80 | — |
| 多智能体 MA（analyst→planner→critic）| 0.249 | 0.239 | **0.243** | 16/40 | 21/80 | 74 | 72/73 99% |
| 合议 union（single ∪ MA kept）| 0.254 | **0.360** | 0.292 | 19/40 | **32/80** | 141 | — |

- **多智能体这版不如单智能体**（0.243 vs 0.315）。
- 合议（union）把召回拉到 **0.360**（overlap 32/80 最高），但候选数 141 翻倍 → 精度掉到 0.254 → F1 0.292，仍低于单智能体。

## 三、为什么掉分（看了数据）

1. **批评者删掉了对的**：`A_Robustly_and_Effectively_Optimized_Pretrained` 一篇，plan 出了 3 条，critic 砍成 1 条——砍掉的正是单智能体命中的两条（"Target normalization pipeline"、"Mid-level masked token insertion strategy"）。全 40 篇 critic 共删 6 条。
2. **分析员上下文把规划员带偏了**：6 篇丢分的论文里只有 1 篇是 critic 删的；另外 5 篇 MA 的规划员根本提了别的（没提对的那个）。
   - 例：`xLSTM_Mixer`：单智能体（qwen）提 "Variate ordering robustness / Multi-view construction"（2 条都命中）；MA（带分析员清单）提 "RevIN normalization / sLSTM head / Training loss"（全不中）。
3. 分析员给的"设计选择清单"把规划员从「审稿人问什么」的视角拉向「方法组件清点」的视角——**多了一个信息源，反而稀释了任务**。

## 四、结论

- **"多智能体"不等于"加角色就涨分"**。在"缺消融建议"这种单点任务上，最强的单次 planner（官方 prompt）已经不错；加分析师+批评者反而干扰。
- 有用的部分是**多采样**：union 把 recall 从 0.315 提到 0.360，说明多视角能补召回；缺的是**收敛/排序**——候选一多，精度就掉。
- 所以下一步真正该做的是**「多采样 + 收敛」**，而不是「多加环节」：
  1. **planner 不动**（官方 prompt），多次独立采样（2–3 次、不同温度/模型）→ 去重合并；
  2. **收敛**：用批评者当 **reranker**（按重要性排序选 top-k），或只保留被多次采样共同提出的（共识）；
  3. Critic 不要"删"：只有在有证据表明已做过时才删；或改成"加候选"（让它提漏掉的）。
- 另外：这轮锚定率 72/73 = 99%（多智能体输出同样能挂锚点——锚定后置在哪个上游都成立）。

## 五、产物

- 云端：`rab_multiagent.py`、`state_ma.json`、`run_ma.log`；`rab_union.py`、`state_union.json`、`run_union.log`
- 本地：`_深挖_步10_数据/`（state_ma、state_union、脚本）
- 对比数据：`rab_state_qwen.json`（单智能体 0.315）、`rab_cloud_meta40.json`
