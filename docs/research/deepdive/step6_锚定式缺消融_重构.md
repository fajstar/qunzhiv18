# 步6：锚定式缺消融 —— 借他们的任务/判官 + 留我们的前提锚定（重构）

> 日期：2026-12-18 00:20 ｜ 12 篇 test 试点（与步5同一批，可直接比）
> 模型：glm-5.2（同一模型）｜ 判官：AblationBench 官方 judge prompt + 官方 metric
> 文件：`.tmp/rab_anchor_plan.py`、`rab_anchor_attach.py`、`rab_scale.py`

## 一、重构设计（两段式）

```
论文全文 ──[A] 他们官方 planner prompt（plan_missing_ablations.yaml）──> 建议（name/ablated_part/action/replacement/metrics）
        └─[B] 后置补锚点：让 LM 找"被消融对象"的逐字原文句 + 位置，程序校验是否在全文逐字命中
        └─[C] 他们官方 judge prompt → appears_in_review → 官方 metric（P/R/F1）
```

- **A（生成）**：保留他们的输出 schema 与排序要求，不改。
- **B（锚定，我们的东西）**：每条建议挂 `evidence`（逐字原文） + `where`（章节/表）；程序做「归一化空白后 substring」校验；不通过的不算锚定。
- **C（判分）**：官方口径 `overlap=min(#appears_true, gold)`、`precision=overlap/(overlap+non_existing)`、`recall=overlap/gold`。

## 二、结果（12 篇，同一模型 glm-5.2）

| 方案 | P | R | F1 | 锚定率 |
|---|---:|---:|---:|---:|
| 步5 旧方案：组件↔消融清单 | 0.042 | 0.083 | 0.056 | —（C 类有 premise，但判官不认）|
| **A：他们 planner prompt** | **0.167** | **0.167** | **0.167** | 无锚点 |
| B：一阶段（同一个 prompt 里强加锚定）| 0.083 | 0.083 | 0.083 | 12/16 = 75% |
| **C：两段式（A 生成 + 后置补锚点）** | **0.167** | **0.167** | **0.167** | **15/16 = 94%** |

**结论：**
1. **重构有效**：两段式把 benchmark 表现保住了（0.167），同时拿到 **94% 的逐字锚定**——我们的"锚定"卖点可以挂在他们的任务上。
2. **锚定不能塞进同一个 prompt**：硬加要求会让召回掉一半（0.167→0.083）——锚定要**后置**，不能挤占生成的注意力。
3. 比旧方案好 3 倍（F1 0.056 → 0.167）：差在**任务形态/schema/判官**，不是"我们的想法不行"。
4. 与论文报告的最好 LM（~0.45）还差；同模型我们已有 0.167 的对照。

## 三、扩样（24 篇）中断 —— MaaS 被冻结

扩到 36 篇时，跑到一半 MaaS 返回 **HTTP 403**：

```
ModelArts.81006: The resources for the model service you are trying to access are frozen.
Check whether your account is in good standing and whether there are any overdue payments.
```

- 24 篇里 13 篇 planner 成功（生成计划），10 篇失败；judge/锚定全部拿不到（403）→ 这轮**作废**，不计入。
- 需要：**解冻/充值 MaaS，或换一个可用的模型 key**，再继续扩样。
- 或换后端：把 `chat()` 的 base_url/key 改成别的（DeepSeek / 通义 / 本地 vLLM），脚本不用改逻辑。

## 四、下一步

1. 解冻后：把 36-60 篇跑完 → 一个能写进材料的稳定数字（同模型 baseline + 锚定率）。
2. 把两段式推广到别的问题类型（缺基线/缺实验设置/claim-evidence）→ 用 PaperAudit / FLAWS 的 schema 与数据。
3. 写"可核验性"指标：`锚定率`（本步 94%）+ `判官认可率`（P/R）两个数一起报。
4. 误报抽检：目前"判官说不匹配"的条目里，有多少其实合理（评审没说但确实该做）。

## 五、产物

- `.tmp/rab_anchor_out.json` — 一阶段锚定 planner（16 条建议，12/16 anchored）
- `.tmp/rab_anchor_attach.json` — 两段式锚点（16 条建议，15/16 anchored）
- `.tmp/rab_planner_out.json` / `.tmp/rab_planner_judged.json` — 他们 planner baseline（12 篇）
- `.tmp/rab_scale_state.json` / `rab_scale.log` — 扩样 24 篇（部分，因 403 作废）
- `.tmp/rab_anchor_plan.py`、`rab_anchor_attach.py`、`rab_scale.py`
