# 步7：换到我们自己的云端跑 —— AblationBench 40 篇

> 日期：2026-12-18 00:50 ｜ 服务器 139.155.129.66 ｜ 模型：planner/anchor=deepseek-chat，judge=qwen3.8-flash
> 数据：test 抽 40 篇（seed=42，含之前 12 篇里的 12 篇）｜ 官方 planner prompt + 官方 judge prompt + 官方 metric

## 一、环境切换

- 华为 MaaS 被冻结（403 ModelArts.81006）→ 改用自有服务器上的 `qunzhi-experiments/app/llm.py`：
  - `deepseek`（deepseek-chat）：可用 ✅（本次用到末尾余额 402）
  - `qwen`（qwen3.8-flash）：可用 ✅
  - `glm`：可用 ✅ ｜ `maas`：未配置（自动回落 deepseek）
- 论文全文由服务器直接下载 GitHub LFS（`media.githubusercontent.com`，HTTP 200）。

## 二、结果（40 篇，test）

| 指标 | 值 |
|---|---:|
| 论文数 | 40 |
| 金标"缺消融"建议总数 | 80 |
| planner 产出的建议数 | 81 |
| 有命中的论文 | 13 / 40 |
| 判官命中（overlap） | 19 / 80（占金标 23.8%）|
| **Precision** | **0.196** |
| **Recall** | **0.200** |
| **F1** | **0.198** |

- 对照：MaaS 上 12 篇 pilot（同 prompt、glm-5.2）P/R/F1 = 0.167/0.167/0.167 → 换我们云端后 0.196/0.200/0.198，**同一量级**（模型/判官都换了）。
- 论文里报的最好 LM ~0.45（全 350 篇）——我们还有距离，但已经是标准 benchmark 上的数字。

## 三、锚定（我们的卖点）

后置补锚点（deepseek）在 40 篇的 81 条建议上：

| 口径 | 结果 |
|---|---|
| 有 evidence 的条目 | 71 / 81（10 条空——最后一篇 `A_Foundation_Model...` 的 10 条，deepseek 返回 402 余额不足）|
| **严格逐字命中**（空白归一化 substring）| **49 / 71 = 69%** |
| 宽松（去掉空白 + NFKC）| 49 / 71 = 69% |
| 再宽（只留字母数字）| 52 / 71 = 73% |

- 对比：MaaS/glm-5.2 在 12 篇上的锚定是 **15/16=94%** → **引文逐字率与模型强相关**（glm-5.2 高，deepseek 会改写/公式写成文本）。
- 失败案例多为"公式被写成纯文本"（如 `z̃₀^{t-1}` → `z~0 t-1`），以及 paraphrase。
- 改进方向：锚点校验失败时**回退重试**（把失败引文回给模型，让它找同一段的逐字句），或换 glm-5.2 做锚定。

## 四、遇到的问题（要处理）

1. **deepseek 余额 402**：跑到最后 1 篇时 `Insufficient Balance`（"deepseek 失败(尝试3): Error code: 402"）→ 需充值/换 key，或锚定改用 qwen/glm。
2. 服务器上 `python3` 没有 openai → 要用 `/home/ubuntu/qunzhi/venv/bin/python`。
3. 云上 40 篇跑了 ~6 分钟（4 并发）——比 MaaS 快。

## 五、下一步

1. 充值/换 key 后：补上最后一篇的锚定；**把 40 篇扩到 300 篇 test**（云端 6 分钟/40 篇，300 篇约 45 分钟）→ 得到一个完整的标准 benchmark 数字。
2. 锚定重试循环（失败就回退重问）+ 用 glm-5.2 做锚定（94% 那个模型）。
3. 把"两段式"套到 PaperAudit / FLAWS 上（不同错误类型）。
4. 记一个"锚定率 + P/R"双指标，作为差异化卖点。

## 六、产物

- 云端：`/home/ubuntu/rab_cloud/`（`rab_cloud.py`、`meta40.json`、`prompts.json`、`papers/*.md`、`state.json`、`run.log`）
- 本地：`.tmp/rab_cloud_state40.json`、`.tmp/rab_cloud_run.log`、`.tmp/rab_cloud.py`、`.tmp/rab_cloud_meta40.json`、`.tmp/rab_prompts.json`
