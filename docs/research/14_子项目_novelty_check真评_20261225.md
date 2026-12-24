# 子项目：novelty_check 真评（2026-12-25）

> 数据：`/home/ubuntu/research_api/overnight/novelty_eval_20261225.json`、`overnight_results.json`
> 前一版只做了"库内 title+abstract"的平凡自检（37/40 already_done）。这一版拿 **库外 claim** 测。

## 设计

1. **生成 20 条库外假设**：从 640 篇地图的两个 A 类空白格（「生成×其他」10 条 +「资源×LLM」10 条），用 deepseek（T=0.7）生成为**可证伪的研究假设**：`claim_zh` + `claim_en`。
2. 用 `POST /novelty/check`（claim=claim_en，context=gap）逐条查新 → verdict。
3. **对照**：库内 40 篇（title+abstract 当 claim）的结果（overnight_results.json）。

## 结果

| 输入 | n | already_done | recombination | novel | unclear |
|---|---:|---:|---:|---:|---:|
| **库内对照**（40 篇真实论文）| 40 | **37** | 2 | 0 | 1 |
| **库外假设**（20 条空白格假设）| 20 | **0** | **11** | **9** | 0 |

- **误判 already_done = 0 / 20** ✅
- 库内 40 条：37 判 already_done（92.5%）→ **能认出已知**
- 库外 20 条：0 判 already_done，11 判 recombination、9 判 novel → **没把新想法说成"已做过"**
- prior_art 共 **55** 条引用，**anchor_ok 51/55 = 93%**（quote 是摘要逐字子串）

## 例子

| 假设（claim_en 节选）| verdict |
|---|---|
| "An edit-operation template library mined from paper revision histories generates review-comment drafts…" | **novel** |
| "A representation of review comments as question-evidence-suggestion triples in a graph…" | recombination（图结构评审已有；三元组图是新组合）|
| "Rule-based numerical consistency checks between body text and experiment tables…" | recombination（数值检查/表格-文本错误已有先例）|
| "A temporal review-trajectory dataset pairing paper version evolution with round-by-round review comments…" | recombination（多轮评审演化 + 评论-编辑配对已有）|
| "A reviewer-metadata-annotated review dataset stratified by reviewer expertise…" | recombination（DeepReview / MMReview 等相关）|

recombination 给出的 prior art 看起来**对题**（GraphReview、AutoRev、GAPMAP、DeepReview、MMReview、PremiseCheck…），quote 多数逐字可回原文。

## 边界

- **同一个 deepseek 既生成假设、又判 novelty** → 自洽、不是独立金标；
- "库外"= **不在 640 篇审稿质量语料构建的地图里**（908k 库仍可能有类似工作）→ `novel` 的那 9 条没做外部人工核验；
- 20 条样本小；假设本身由"空白格"生成（构造上就偏新）。
- 只测了"会不会误判 already_done"，**没测"该判 already_done 的是否漏"**（库内 40 条中 2 条 recombination + 1 unclear 算漏）。

## 结论

**novelty_check 的第一版可用**：
- 对已知的（库内）能认出来（92.5% already_done）；
- 对 20 条依据空白格生成的新假设 **0 条误判 already_done**（9 novel + 11 recombination）；
- 引用 93% 逐字可锚定。

**下一步**：`novelty_check` 可以进入"给候选 idea 查新"的常规环节；真要做评测要引入**人工或跨模型**的判断。
