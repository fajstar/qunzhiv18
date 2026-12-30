# 研究材料（2026-12）

> 这是 v18「可核验的论文体检」背后的研究记录：
> ① 审稿批评分类的可信度审计与人工 IAA；② 2026-12-17~18 的「深挖」系列
> （把"缺消融/深层问题"往可比的 benchmark 上推的实验，含失败的）。
>
> 所有数字来自对应文件，**以各文件里的原始记录为准**；本页只做索引与摘要。
> 最后更新：2026-12-24。**先看 [`11_总收尾_20261224.md`](11_总收尾_20261224.md)（结项总表）**。

## 一、论文研究（审稿批评分类 / 标注审计）

| 文件 | 内容 |
|---|---|
| [00_总索引.md](00_总索引.md) | 研究总索引（先看这个） |
| [01_立项书.md](01_立项书.md) | 立项书 |
| [02_数据可信度审计_M1.md](02_数据可信度审计_M1.md) | 数据可信度审计（含 40 条人工判读：cls 准确率约 25–33% 错误 → 不通过） |
| [03_主实验结果_M2.md](03_主实验结果_M2.md) | 主实验结果 |
| [04_分类规则手册.md](04_分类规则手册.md) | 九类分类 codebook（标注口径） |
| [05_评审独立性核查.md](05_评审独立性核查.md) | ICLR 规则 + 独立性威胁评估 |
| [06_IAA_标注说明.md](06_IAA_标注说明.md) | 给第二标注人的说明 |
| [07_IAA_人工标注结果与一致性.md](07_IAA_人工标注结果与一致性.md) | **人工第二标注（2026-12-21，30 条）结果与一致性** |
| [08_外部核实记录.md](08_外部核实记录.md) | 外部核实记录 |
| [09_参考文献_已核实.md](09_参考文献_已核实.md) | 参考文献核实清单 |
| [10_IAA_二次评判_5评委_20261222.md](10_IAA_二次评判_5评委_20261222.md) | **5 个独立 LLM 评委的二次评判**：再标 30 条（κ 0.789–0.874）、盲裁 5 条分歧（人工 2 : AI 2 : 平 1）|
| [draft_v1.0_EN.md](draft_v1.0_EN.md) | 英文草稿 v1.0（含 IAA 结果） |
| [data/IAA_30条_人工标注_20261221.csv](data/IAA_30条_人工标注_20261221.csv) | 人工标注逐条表（30 条，含先前的 AI 标注与原系统标签） |

**人工 IAA 一句话结果**（详见 07）：人工 vs 先前 AI 标注 **25/30 = 83.3%**，**Cohen's κ = 0.793**
（bootstrap 95% CI 0.62–0.96）；人工 vs 原系统标签 13/30 = 43.3%（κ=0.32）。
n=30、覆盖 6/9 类 —— 这是「给定 codebook 的可复现性检查」，**不是** 998 条的人工验证，也不是准确率。

**二次评判（5 个独立 LLM 评委，2026-12-22）**：与人工一致 25–27/30（κ 0.789–0.874，均值 0.815）；5 条分歧盲裁 人工 2 胜 / AI 2 胜 / 1 平（#2 5:0 人工、#21 4:1 人工；#20 3:2 AI、#23 3:2 AI；#22 平）——是真边界而非「谁对」；详见 10。

## 二、深挖系列（deepdive/，2026-12-17~24）

从「逐句锚定找表面问题」往「推理型问题」推的实验；**很多是负结果**，都写进来了。

| 文件 | 做了什么 | 一句话结果 |
|---|---|---|
| [step0_未覆盖75%分类.md](deepdive/step0_未覆盖75%分类.md) | 2,274 条人类评审问题点随机 200 条分类 | 推理型 **57.5%**（E 20 / C 15 / B 11.5 / D 8 / A 3）；表层锚定型 24.5% ≈ 现有覆盖率 → 现有引擎已到顶 |
| [step1_B+C清单比对_负结果.md](deepdive/step1_B+C清单比对_负结果.md) | 组件↔消融 / 贡献↔证据 清单比对，10 篇 | **0/198 命中**；金标里提「ablation」的只有 0.8% |
| [step2_领域对照.md](deepdive/step2_领域对照.md) | QCL 全库建 21 个特征的领域普及率，找「缺 X」 | 104 条 → 命中 24（22.1%）；SOTA 对比 43%、新颖性陈述 35% 最有信号 |
| [step3_同主题邻居+细粒度特征.md](deepdive/step3_同主题邻居+细粒度特征.md) | 自造 25 个细粒度正则特征 + 20 邻居 | 22 命中，其中 **7 条新增**；并集 31/2,274 = 1.36% |
| [step4_邻居放宽+PwC.md](deepdive/step4_邻居放宽+PwC.md) | 邻居 top100 + 阈值 0.35；PwC 数据集对照 | 邻居 +5；**PwC 路线 0/144，判死** |
| [step5_AblationBench试点.md](deepdive/step5_AblationBench试点.md) | 借 AblationBench 任务/金标/判官，12 篇 | 我们的「组件↔消融」recall 0.083；他们的 planner prompt 0.167；论文最好 ~0.45 |
| [step6_锚定式缺消融_重构.md](deepdive/step6_锚定式缺消融_重构.md) | 两段式：他们的 planner + 后置逐字锚定 | 锚定 94% 不损 recall；一阶段硬塞锚定会掉一半 |
| [step7_云端40篇.md](deepdive/step7_云端40篇.md) | 自建云端（deepseek/qwen/glm）跑 40 篇 | P/R/F1 0.196/0.200/0.198；锚定 69%（deepseek 引文常改写） |
| [step8_三模型对比.md](deepdive/step8_三模型对比.md) | 三模型 × 三判官配置 | **qwen 最好**（0.315），glm 0.239，deepseek 0.198；锚定 qwen 100% / glm 91% / deepseek 60% |
| [step9_同判官+300篇+锚定重试.md](deepdive/step9_同判官+300篇+锚定重试.md) | 同判官矩阵 + qwen 全量 300 篇 + 锚定重试 | 300 篇 **F1 0.242、锚定 97%**；排序 qwen>glm>deepseek 稳定 |
| [step10_多智能体.md](deepdive/step10_多智能体.md) | Analyst→Planner→Critic→Judge→Anchor | 0.243 **不如单智能体**（critic 删掉了对的；分析员把 planner 带偏） |
| [step11_多采样与合议.md](deepdive/step11_多采样与合议.md) | 3 采样 union / 共识 top-k / 三模型合议 | recall 0.43↑ 但 precision↓，F1 0.31 未超单智能体 |
| [step12_k5收敛器.md](deepdive/step12_k5收敛器.md) | **k=5 官方设置 + critic-as-reranker** | **F1 0.258 vs BASE 0.234（+10%）**；多智能体首次正收益 |
| [step13_300篇收敛器失效+PaperAudit+FLAWS.md](deepdive/step13_300篇收敛器失效+PaperAudit+FLAWS.md) | **300 篇 k=5：rerank 没复现** + FLAWS / PaperAudit 两段式 | RERANK 0.215 < BASE 0.240 → **撤回** +10%；FLAWS 40.3% / 锚定 92.2% |
| [step14_推理型E原型.md](deepdive/step14_推理型E原型.md) | E 类（推理型）审查原型（25 篇 / 40 条 E） | 候选 199，E 覆盖 5/40（12.5%），锚定 92.5% |
| [step14b_qwen对照.md](deepdive/step14b_qwen对照.md) | qwen 当生成器的对照 | qwen E 覆盖 7/40；慢 30× |
| [step15_并集去重与v18基线.md](deepdive/step15_并集去重与v18基线.md) | 并集去重 + v18 旧引擎 E 基线 | **v18 旧引擎 0/38**；并集 E 8/40 |
| [step16_promptv2与人工抽检.md](deepdive/step16_promptv2与人工抽检.md) | prompt v2 三段式 + 20 条人工抽检 | v2 更差（3/40）；抽检：有效 10 / 疑似 10 / 误报 0 |
| [step17_ds多采样并集.md](deepdive/step17_ds多采样并集.md) | ds-only 多采样并集 | **ds4 并集 13/40 = 32.5%**、锚定 89.4%（dev，之后未过 holdout）|
| [step18_holdout验收.md](deepdive/step18_holdout验收.md) | **独立 holdout（35 篇 / 255 条 E）验收，冻结 ds4** | **E 16.9% < 20%、锚定 86.8% < 90% → 未过线，停线** |
| [人工抽检_20条_E探针_20261223.md](deepdive/人工抽检_20条_E探针_20261223.md) | E 探针 20 条抽检（8 已匹配 + 12 未匹配） | 有效 10 / 疑似 10 / 误报 0；3 条「未匹配」其实有效（判官漏配）|
| [复盘_是不是打转_20261224.md](deepdive/复盘_是不是打转_20261224.md) | 复盘：是不是在打转 | 同考题过拟合 + 判官噪声 ±3；建议 holdout 验收 |
| [同行地图_2025-2026.md](deepdive/同行地图_2025-2026.md) | 同行工作综述（PaperAudit / AblationBench / FLAWS / SPOT / PRISMM / DeepReview / Reviewer2 …） | — |
| [对比_我们的vs同行.md](deepdive/对比_我们的vs同行.md) | 我们的线路与同行线路的对照 | — |

## 三、文献分析（literature/，2026-12-22~23）

审稿质量文献的「方法×任务」地图：458 篇 → 640 篇 → 终版模型（4,716 条 LLM 标签 5 类分类）。

| 文件 | 内容 |
|---|---|
| [00_进展_20261223.md](literature/00_进展_20261223.md) | 起点：50 篇文献分析线停更于 11-27；12-23 重启的进展 |
| [01_规模化地图_池子不对_20261223.md](literature/01_规模化地图_池子不对_20261223.md) | 20k 池 2,032 篇 LLM 精标 → 池子/词表不匹配（否）|
| [02_干净池458_20261223.md](literature/02_干净池458_20261223.md) | 全库标题含 review 6,454 → 筛 1,267 → **458 审稿相关** → 5×5 地图 |
| [03_扩库扩池635种子_20261223.md](literature/03_扩库扩池635种子_20261223.md) | 扩库 9,903、kNN 扩池 3,467（后换分类器）|
| [04_分类器换LinearSVC_20261223.md](literature/04_分类器换LinearSVC_20261223.md) | 监督分类器 5 折 CV（kNN 换成 LinearSVC/LogReg）|
| [05_终版报表_20261223.md](literature/05_终版报表_20261223.md) | **终版**：含「其他」5 类分类 → **640 篇** → 5×5 地图 + 抽样 precision 95% |
| [文献分析_终版报表_20261223.xlsx](literature/文献分析_终版报表_20261223.xlsx) | Excel 报表（7 sheets）|

## 四、研究工具 API / MCP 插件（api/，2026-12-24）

把 10 个研究工具（锚定核验 / E 类推理审查 / 缺消融 / 错误检测 / FLAWS 找错 / 9 类批评分类 / 文献分类 / 文献地图 / novelty_check / anchor_find）
做成 **HTTP API + MCP stdio 插件**：`https://qunzhi.team:8443/research`（key `qunzhi2026`）。

| 文件 | 内容 |
|---|---|
| [api/README.md](api/README.md) | **API 文档**：8 个端点、curl 示例、MCP 配置、边界/可信度 |
| [api/research_api.py](api/research_api.py) | FastAPI 服务（:5030，systemd `qunzhi-research-api`，nginx `/research/`）|
| [api/mcp_research.py](api/mcp_research.py) | MCP stdio 插件（8 个 tool 同名暴露）|
| [api/train_lit_model.py](api/train_lit_model.py) | 文献分类模型训练（TF-IDF + LogReg）|
| [api/qunzhi-research-api.service](api/qunzhi-research-api.service) | systemd 单元 |

## 五、验证器数据集（verifier_dataset/，2026-12-24）

把 18 步里散落的 **candidates / matches / verdicts** 统一成一张表：**11,899 行 × 18 列 / 751 篇 / 去重后 9,713 条**。
一行 = 一条机检候选 + 它的逐字 quote + 它的判定（verdict）→ 可直接训/评一个 **verifier**。

| 线 | 行数 | verdict 1 | verdict 0 | anchor |
|---|---:|---:|---:|---:|
| AblationBench | 5,045 | 876 | 4,169 | 740/777 |
| E（推理型）| 4,622 | 742 | 2,784（+1,096 未判）| 4,342/4,622 = 93.9% |
| PaperAudit | 1,630 | 362 | 1,268 | 1,619/1,630 = 99.3% |
| FLAWS | 602 | — | — | 555/602 = 92.2% |

- [verifier_dataset/README.md](verifier_dataset/README.md) — 列说明 / 覆盖 / 怎么用 / 边界
- [verifier_dataset/verifier_dataset.csv](verifier_dataset/verifier_dataset.csv) — 11,899 行（8.9 MB）
- [verifier_dataset/verifier_dataset_stats.json](verifier_dataset/verifier_dataset_stats.json) — 统计
- [verifier_dataset/build_verifier_dataset.py](verifier_dataset/build_verifier_dataset.py) — 构建脚本

## 六、最终收尾

- [11_总收尾_20261224.md](11_总收尾_20261224.md) — 结项总表：各线状态 / 最终结论 / 撤回项 / 欠账 / 冻结声明。

## 七、边界（别把这些说成更强的结论）

- 深挖系列用的是 **openreview/ICLR 2024 金标**与 **AblationBench test**；均为 **模型/判官**评估，**没有人工复核**（除 IAA 那 30 条）。
- AblationBench 的数字是 **40 篇 / 300 篇 test 子集**；`k=5` 那轮判官临时改用 qwen（GLM 余额不足）。
- 判官是 LLM，不是人类；数字只作**同口径对比**，不能当绝对准确率。
- step0 的 200 条分类是 LLM 分类（glm-5.3/flash），**不是人工**；一致率复判 96.7%（分组）/ 81.7%（逐类）。

## 八、子项目夜间批次（2026-12-25 00:10）

- [12_子项目夜间批次_20261225.md](12_子项目夜间批次_20261225.md) — anchor_find (981 条，anchor_ok 85.9%/88.7%) + novelty_check (40 条) + 空白三分类 (6 格 → 2 A / 4 B)
- 新工具：`POST /novelty/check`、`POST /anchor/find`（API 现 10 个工具；MCP 也有 `qunzhi_novelty_check` / `qunzhi_anchor_find`）
- 云端数据：`api/overnight_results_20261225.json`

## 九、子项目阶段 1 收尾（2026-12-25 00:55）

- [13_子项目_E边界_20261225.md](13_子项目_E边界_20261225.md) — E 审稿员边界：holdout E 16.9%（43/255）、18/35 篇零命中；漏的是提问/局限/泛化/建议类；按 type 命中率 setting 15.2% > assumption 11.4% > logic_gap 5.5%
- [14_子项目_novelty_check真评_20261225.md](14_子项目_novelty_check真评_20261225.md) — 库外 20 条假设：0 条误判 already_done（9 novel / 11 recombination）；库内 40 篇 37 already_done；引用 anchor 93%
- [15_子项目_阶段1汇总_20261225.md](15_子项目_阶段1汇总_20261225.md) — 阶段 1 四项（+ auto_anchor 实测 9/9 补回逐字引文；+ quickstart）
- `api/quickstart.md` — 3 个主推工具 quickstart（anchor_verify / novelty_check / e_review）
- `api/novelty_eval_20261225.json` — novelty 真评原始数据

## 十、阶段 2 · verifier v1（未过线，2026-12-25 00:55）

- [16_阶段2_verifier_v1_结果_20261225.md](16_阶段2_verifier_v1_结果_20261225.md) — E AUC .5068 / AblationBench .5201 / PaperAudit .7450；阈值 .75 → **不过，不进阶段 3**
- 诊断：verdict = 命中金标 ≠ 批评质量；E/AB 文本 + anchor 对 verdict 零信号
- [17_云端状态_20261225.md](17_云端状态_20261225.md) — 云端状态 / 定时 / 下一步
- `verifier_dataset/train_verifier.py`、`verifier_dataset/verifier_metrics_v1.json`、`api/cloud_daily_check.sh`

## 十一、阶段 2 回炉：judge 匹配器（也 FAIL，2026-12-25）

- [18_子项目_judge匹配器_20261225.md](18_子项目_judge匹配器_20261225.md) — pairwise (候选↔金标) 51,213 对：cos AUC .722 / LR .703（holdout .761）；top5 39–52% → 未过 .75
- [19_每日进展_20261225.md](19_每日进展_20261225.md) — 云端 08:00 cron 正常；阶段 2 关闭；计划 v2
- [00_计划_20261225_v2.md](00_计划_20261225_v2.md) — 修订后计划（阶段 2 CLOSED；阶段 2′ gap→假设→查新；阶段 3 不开）
- 数据/脚本：`verifier_dataset/pairwise_matcher.py`、`pairwise_matcher_result.json`

## 十二、阶段 2′ · gap_hypothesis（2026-12-26）

- [20_每日进展_20261226.md](20_每日进展_20261226.md) — `gap_hypothesis` 上线（第 11 个工具）：gap → 假设 → novelty 查新；`生成×其他` n=3 → 2 novel / 1 recombination（27s）
- `api/README.md` 更新到 11 工具；`api/research_api.py`、`api/mcp_research.py`、`api/gap_hypothesis_test_20261226.json`
- `00_计划_20261225_v2.md` 补 12-26 状态

## 十三、阶段 2′ · hypothesis_review（2026-12-26 22:00）

- [21_子项目_hypothesis_review_20261226.md](21_子项目_hypothesis_review_20261226.md) — 第 12 个工具 `POST /hypothesis/review`（假设推理审稿）；`gap_hypothesis` 默认 review=true → gap→假设→审→查新 全链
- 实测 `生成×其他` n=2 → 24.6s → 2 条 recombination + weak（各 3 issues + min_test）
- `api/README.md` 更新到 12 工具；`api/gap_hypothesis_review_test_20261226.json`
- [20_每日进展_20261226.md](20_每日进展_20261226.md) 补 22:00 轮

## 十四、阶段 2′ · 全链 demo（2026-12-27）

- [22_demo_20261227_gap_to_hypothesis.md](22_demo_20261227_gap_to_hypothesis.md) — 空白格「生成×其他」→ 5 条假设 → 5 次审 → 5 次查新（75.1s）：novel 2 / recombination 3；review 5/5 weak；15 条 issue；prior anchor 15/16
- [23_每日进展_20261227.md](23_每日进展_20261227.md)
- `api/demo_20261227_data.json`、`api/demo_run_1227.py`

## 十五、阶段 2′ · revision 实验（2026-12-28）

- [24_子项目_revision_20261228.md](24_子项目_revision_20261228.md) — 第 13 个工具 `POST /hypothesis/revise`；weak issues 回灌 → 再 review → 两轮 5/5 仍全 weak；假设越改越长（~85→~240字）；3/5 查新 recombination→novel（变窄，不可读作变好）
- 结论：revision 不收敛 → `review.verdict` 不能当优化目标（移动球门）→ 不无脑闭环的又一实证
- [25_每日进展_20261228.md](25_每日进展_20261228.md)；`api/revision_20261228_data.json`、脚本、README 13 工具

## 十六、阶段 2′ 总结（2026-12-29）

- [26_阶段2prime_总结_20261229.md](26_阶段2prime_总结_20261229.md) — 阶段 2′ 全貌：2 个 A 格 → 10 条候选假设（novel 5 / recomb 5），review 10/10 weak，issues 30 条，prior anchor 27/28
- [27_每日进展_20261229.md](27_每日进展_20261229.md) — 资源×LLM ×5（65.0s, novel 3）+ verdict caveat 进 API
- `api/demo_20261229_data.json`、`api/demo_run_1229.py`；`00_计划_20261225_v2.md` 加 v3 修订

## 十七、空白来源 2 · gap_extract（2026-12-30）

- [28_子项目_空白来源2_limitations_20261230.md](28_子项目_空白来源2_limitations_20261230.md) — 第 14 个工具 `POST /gap/extract`：30 篇全文 → 97 条作者自述 gap（limitation 64 / future_work 21 / open_question 12）；anchor 84/97 = 86.6%（prompt v1 67.7% → v2 86.6%）
- [29_每日进展_20261230.md](29_每日进展_20261230.md) — 桥接：作者 limitation → gap_hypothesis（n=2, 40s, 2 假设 novel+weak）
- `api/gap_extract_20261230_v2_data.json`、`api/gap_extract_batch_1230.py`、`api/gap_extract_bridge_1230.py`
