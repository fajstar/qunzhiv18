# 子项目：假设的「推理审稿」— gap → 假设 → 审 → 查新 串起来（2026-12-26 晚）

> 第 12 个工具 `hypothesis_review`；`gap_hypothesis` 加 `review`（默认 true）。
> 测试数据：`_研究工具API/gap_hypothesis_review_test_20261226.json`

## 做了什么

- 新端点 **`POST /hypothesis/review`**：给一条假设 → E 类口径的推理审稿
  - `verdict`: `sound`（站得住且可检验）/ `weak`（有道理但缺关键论证或操作化）/ `flawed`（硬伤）
  - `issues`（≤3）：`type ∈ assumption|overclaim|logic_gap|definition|setting` + claim/why/check
  - `min_test`：验证它的最小实验 / 数据（≤80字）
- **`gap_hypothesis`** 默认 `review: true`：每条假设现在带 `novelty`（查新）+ `review`（推理审稿）
  → **完整链路：gap → 假设 → 审 → 查新**
- MCP：`qunzhi_hypothesis_review`（第 12 个 tool）；`qunzhi_gap_hypothesis` 加 `review` 参数

## 实测（gap=`生成×其他`，n=2，24.6 秒）

| # | 假设（节选）| novelty | review |
|---|---|---|---|
| 1 | 把审稿人历史评审做「个人偏好记忆」注入生成，作者偏好不一致投诉降≥20%（跨领域更强）| recombination | **weak**，3 条 issue |
| 2 | 生成时强制「证据锚定」：每条批评必须绑定原文段落/页码，否则剔除；无依据比例减半、覆盖损失≤15% | recombination | **weak**，3 条 issue |

**review 给出的 issues（1）：**
- `definition` 「与本人历史偏好不一致」的投诉缺乏可操作定义 → 要给出投诉判定规则与一致性度量
- `logic_gap` 跨领域审稿人效应更强的机制未论证 → 要说明机制 + 预设方向性检验
- `setting` 20% 降幅阈值与基线设定缺乏依据 → 要同审稿人无记忆对照 + 阈值来源

**review 给出的 issues（2）：**
- `definition` 「无依据批评」「证据锚定」判定标准未操作化 → 要判据 + 双人标注一致性
- `logic_gap` 覆盖率下降≤15% 与剔除机制的关系未论证 → 报告基线自发引用率分布
- `overclaim` 「下降一半以上」是固定阈值，缺效应量依据

**min_test（例）**：*同一批稿件 → 同模型生成 → 随机分「锚定约束组 / 无约束对照组」→ 两名标注者盲评每条批评有无原文依据 → 比较无依据比例与覆盖率，并报告一致性。*

## 观察

- **review 有用**：它把假设往"可操作化 / 可检验"上拽 —— definition 类（缺操作定义）+ logic_gap 类（机制没论证）+ overclaim（阈值拍脑袋）都点得准，而且给了一个能直接做的 min_test。
- 2/2 假设都是 `weak`（不是 sound）→ 生成出来的假设还太"论文腔"，需要被审后再收敛。
- 都是 `recombination`（不是 novel）→ 与昨天 20 条假设里 9 novel / 11 recombination 的比例不同（样本小）。

## 边界

- **LLM 自审（同一 deepseek 生成 + 审 + 查新）**，没有人工金标；review verdict 没做校准；
- 单次采样 T=0；
- `hypothesis_review` 不需要原文 → 无法做逐字锚定（anchor 不适用）；只报推理/可检验性；
- 只测了 2 条。

## 下一步（候选）

- 把「gap → n 条假设 → 审 → 查新」跑一次完整 demo（1 个格 × 5 条）→ 一页 `_demo_...md`
- 或者：review 的方向性检验 / 把 `weak` 的 issues 回灌给生成器 → 迭代一版（类似 revision），看假设质量是否变好
- 阶段 3 闭环仍**不开**（没用户点头）
