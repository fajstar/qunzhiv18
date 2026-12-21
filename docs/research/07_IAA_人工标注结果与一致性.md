# 人工第二标注结果与一致性（IAA，30 条）

> 2026-12-21 ｜ 输入：`论文_IAA_30条_人工标注工作表—2026.12.21.docx`（作者 chengcheng liu；30/30 已填、无非法/空标签，备注列全空）
> 对照：`_研究_IAA_30条_我的标注.json`（先前独立 AI 标注，`my_label`）
> 原始统计：`_研究_原始结果/m1_iaa_human.json` ｜ 人工标签表：`_研究_IAA_30条_人工标注_20261221.csv`

## 1. 主结果

| 指标 | 值 |
|---|---|
| 条数 n | 30 |
| 一致 | **25 / 30 = 83.3%**（Wilson 95% CI 66.4–92.7%） |
| Cohen's κ | **0.793**（bootstrap 95% CI 0.621–0.955） |
| 解读（Landis & Koch） | 较强（substantial） |

**人工标注者分布**：UNK 7、CMP 7、PRS 7、MTH 5、NOV 3、OVC 1、EXP/STA/ETH 0（共 30）。
**先前 AI 标注分布**：CMP 8、MTH 7、UNK 5、PRS 5、NOV 4、OVC 1。

## 2. 与其它对照放在一起

| 对比 | 一致 | 一致率 | Cohen's κ |
|---|---|---|---|
| **人工（2026-12-21）vs 先前 AI 标注** | **25/30** | **83.3%** | **0.793** |
| deepseek-chat vs 先前 AI 标注（此前） | 27/30 | 90.0% | 0.876 |
| qwen-max vs 先前 AI 标注（此前） | 25/30 | 83.3% | 0.796 |
| 先前 AI 标注 vs 原系统标签 old_cls | 16/30 | 53.3% | 0.408 |
| **人工 vs 原系统标签 old_cls** | **13/30** | **43.3%** | **0.320** |

读法：按**书面 codebook** 独立标，人工能复现 AI 标注到 κ≈0.79——和第二个 LLM 的 0.796 几乎一样，低于 deepseek 的 0.876；而两者对“原系统标签”的一致性都低（κ 0.41 / 0.32）。这与主结论方向一致：**不稳定的主要是原标签，不是标注程序**。但 n=30，CI 很宽（0.62–0.96），只能作为“可复现性检查”，不能当总体准确率。

## 3. 逐类（one-vs-rest κ，n=30，普通 κ 对稀有类不稳定，仅参考）

| 类别 | 人工 | AI | 都标 | κ |
|---|---|---|---|---|
| CMP | 7 | 8 | 7 | 0.911 |
| NOV | 3 | 4 | 3 | 0.839 |
| PRS | 7 | 5 | 5 | 0.793 |
| MTH | 5 | 7 | 5 | 0.793 |
| UNK | 7 | 5 | 5 | 0.793 |
| OVC | 1 | 1 | 0 | −0.035（n=1，无意义） |

（EXP/STA/ETH 两方都没有标。）

## 4. 五处分歧（全部）

| # | 原句（节选） | 人工 | AI | 点评 |
|---|---|---|---|---|
| 2 | "While this comparison is relevant, it is insufficient to establish the superiority of the proposed methods." | OVC | CMP | 按 9 步优先序，OVC(4) 排在 CMP(6) 前；且句子重点在“不足以证明更优”，**人工的 OVC 更符合自己的规则**。 |
| 20 | "For example, in the proof of Lemma B.1, $q=q(X)$ in your $\mathbb{P}_x(\cdot)$" | UNK | MTH | 这是一个**残缺片段**（从长句截出）→ 规则 1 说残缺片段填 UNK。**人工的 UNK 更符合规则**。 |
| 21 | "Many of the claims listed as main contributions are in the appendix." | PRS | OVC | 说贡献放在附录 = 位置/结构；人工 PRS 合理。AI 读成“主张—证据不匹配”(OVC) 也说得通，边界。 |
| 22 | "…absence of discussion resolving possible metrics and identifying which are best to use in practice." | PRS | MTH | “缺少讨论”既非明确技术定义也不纯写作；人工 PRS、AI MTH 都属边界。 |
| 23 | "The proposed method shares certain similarity with GRAN, while being novel for adapting diffusion process inside." | UNK | NOV | 句子是“相似 + 有新意”的混合评价，不算要求改什么；人工 UNK 合理。AI 按“similar→新颖性”归 NOV，偏了。 |

**小结**：5 条里 2 条（#2、#20）人工按书面规则看更对，AI 标注违反了优先序/残缺片段规则；3 条（#21–23）是真实的分类边界。**这是有用的错误分析**：可以在 codebook 里补两条硬规则（OVC 优先于 CMP；不完整引用一律 UNK），并承认 #21–23 的模糊性。

## 5. 这组数字能说什么、不能说什么

**能说**：给定同一份书面定义，一个不知道 AI 标签的真人，把 30 条复现到 κ=0.793；人工与 LLM 的 κ 量级一致（0.79 vs 0.80）。

**不能说**：
- 不能说“998 条标签已被人工验证”——只人工标了 30 条抽样；
- 不能说“准确率 83.3%”——这是与 AI 标注的一致率，不是相对“真值”的准确率；
- n=30 的 CI 很宽（κ 0.62–0.96），且 OVC 只有 1 条，逐类 κ 不稳定；
- 人工标注者是否/何时见过先前提示：docx 无备注 → 未知；
- 不能把差异解释为“人工错了”或“AI 错了”——除 #2/#20 明显违规则外，其余是定义边界问题。

## 6. 已完成 / 建议

- [x] 人工第二标注（30/30）
- [x] 一致性统计 + 逐条分歧 + 原始 JSON
- [ ] 若要发论文：把 #2/#20 类规则补进 codebook；扩大人工样本（≥100，覆盖 EXP/STA/ETH）；在 §3.2/§7/§8 更新“human coder missing”的表述
