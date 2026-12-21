# 步12：k=5 官方设置 + critic-as-reranker（收敛器）—— 多智能体终于有正收益

> 日期：2026-12-18 20:45 ｜ 云端 `/home/ubuntu/rab_cloud/` ｜ 40 篇（seed 42 test 子集）
> 判官：**qwen**（GLM 余额不足→临时换；此前实测 qwen 自判偏保守：0.285 vs glm 判 0.315）

## 一、设计（三项一起做）

1. **k=5 官方设置**：planner prompt 的 `{{num_ablations}}` 改成官方默认 **5**（不再用金标条数）→ 去掉"k 泄漏"。
2. **多采样**：qwen planner ×3（T=0.3/0.6/0.8，k=5）→ 去重合并，每篇候选 **12.4 条**（平均）。
3. **Critic as reranker**（deepseek）：对每条候选打 0–10 分（"审稿人会不会真的问"），并把 `ablated_part` **改写成简洁组件名（clean_part）**；按分数排序取 **top-5**（只排序，不删除）。
4. 判官：官方 judge prompt（qwen）+ 官方 metric。

对照：**BASE** = 单采样（k=5，同批同判官）；**UNION** = 3 采样合并后原样（不 rerank）。

## 二、结果（40 篇，judge=qwen）

| 方案 | P | R | F1 | 命中篇 | overlap/80 | plans |
|---|---:|---:|---:|---:|---:|---:|
| **BASE** 单采样（k=5）| 0.174 | 0.443 | 0.234 | 25/40 | 34 | 197 |
| UNION 不 rerank（k=5）| 0.136 | **0.660** | 0.206 | 29/40 | **58** | 496（avg 12.4）|
| **RERANK top-5**（critic）| **0.200** | 0.438 | **0.258** | 22/40 | 36 | 200 |

- **RERANK 比 BASE 的 F1 +10%**（0.234 → 0.258）；precision +15%（0.174 → 0.200）；recall 基本不变（0.443→0.438）。
- UNION（不 rerank）recall 0.660 很高，但 precision 0.136 → F1 反而低（0.206）：**多采样有价值，但必须收敛。**
- 逐篇：RERANK 比 BASE 好的 14 篇、差的 8 篇、平 18 篇；RERANK 独有命中 2 篇，BASE 独有命中 5 篇。
- 旁证：**k=5 下我们的单采样 recall 0.443 ≈ 论文报告的最好 ~0.45** → 说明我们的设置现在跟官方对齐了（k 泄漏已去）。

## 三、结论

1. **critic 当 reranker 有效**：不放宽召回的前提下把精度做上去 → F1 首次超过单智能体基线。多智能体/多采样的价值终于体现出来了（虽然幅度不大：+0.024 F1）。
2. **"只排序不删除"是对的**：步10 的 critic（删）掉分（0.243）；改成排序后反而涨（0.258）。
3. **多采样 = 提召回**（0.660），**reranker = 把召回收敛回 k 条**（0.438，38% 候选保留率）→ 两者配合才有意义。
4. 候选写法用 `clean_part`（简洁组件名）——这一步是否单独有效，还没拆开测（是 rerank+clean 一起的）。

## 四、局限

- **判官是 qwen**（与 planner 同模型）——GLM 余额不足（429 1113）被迫换的；qwen 自判此前实测偏低（0.285 vs 0.315），所以数字可能略微保守；**GLM 充值后要重判一遍**。
- n=40（seed 42）；单次运行；k=5 固定；采样温度 0.3/0.6/0.8 随手设。
- `clean_part` 与 rerank 的效果没拆开（合在一起测的）。
- UNION 的判官与 BASE 同一判官（qwen）→ 内部可比，但不能和之前 judge=glm 的 k=gold 结果直接比。

## 五、下一步

1. **GLM 充值后**：用 glm 重判 → 三个数（BASE/UNION/RERANK）都重算（同判官再比一次）。
2. **拆因子**：rerank-only（不改写） vs rerank+clean_part → 看改写有没有加分。
3. **扩到 300 篇**（k=5）→ 稳定的 F1；顺便看 reranker 的收益是否稳定。
4. 进一步：把 rerank 分数与"多采样频次"融合（score + count），或让 critic 同时"补漏"。

## 六、产物

- 云端：`rab_rerank.py`、`state_rerank.json`、`run_rerank.log`
- 本地：`_深挖_步12_数据/`、`cloud_state_rerank.json`
