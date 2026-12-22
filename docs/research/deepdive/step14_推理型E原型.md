# 步14：推理型——E 类（假设/设置/结论推理）审查原型（2026-12-23）

> 依据：步0（2,274 条人类问题点分类：推理型 57.5%）、步1–13 的深挖线结果。
> 本轮聚焦 **E 类（假设/设置/结论推理，占 20%，40/200）**——这是 57.5% 里最大、也是之前完全没做过的一类。
> 数据/状态：`/home/ubuntu/rtype/`（云端）｜本地：`_深挖_步14_数据/`、`C:\记忆功能\_tmp\e_scores.json`

## 一、为什么挑 E

| 推理型子类 | 步0 占比 | 之前进展 | 本轮 |
|---|---:|---|---|
| E 假设/设置/结论推理 | 20.0%（40） | **没做过** | 本轮原型 |
| C 消融/实验覆盖 | 15.0%（30） | AblationBench：300 篇 F1 0.242、recall 0.50、锚定 97% | — |
| B 贡献↔证据 | 11.5%（23） | 步1 清单比对 0 命中（证伪）；QCL 特征基线部分覆盖 | — |
| D 基线/文献 | 8.0%（16） | PwC 对照 0 命中（判死）；QCL 邻居法 24 命中 | — |
| A 数值主张 | 3.0%（6） | 未做 | — |

## 二、方法（原型）

- **输入**：步0 分类里 `code=E` 的 **25 篇论文**（E 金标 40 条；全文截前 45,000 字符）。
- **生成器**：deepseek-chat（temperature 0）——qwen 在 4 万字长 system prompt 下不稳定（返回 summary/其它 schema），换 deepseek 后稳定。
- **Prompt**：只找推理型漏洞（假设/逻辑跳跃/结论超证据/定义推导不清/设置限制）；schema 固定：
  `type, claim, claim_quote, premise_quote, why, check`；≤8 条/篇。
- **锚定**：`claim_quote` / `premise_quote` 空白归一化后是否为全文的逐字子串（程序校验）。
- **匹配**：LLM judge（deepseek）逐篇把候选与**该篇全部人类金标**（all_gold，平均 ~47 条/篇）配对（「同一问题」才配，中英改述允许）。
- **注意**：judge 与生成器同源（deepseek），可能有同源偏差；结论是**原型级**，不是最终数字。

## 三、结果（25 篇 / 40 条 E 金标）

| 指标 | 值 |
|---|---:|
| 候选总数 | **199**（约 8 条/篇） |
| claim_quote 逐字锚定 | **184/199 = 92.5%** |
| premise_quote 锚定 | 170/199 = 85.4% |
| 候选 ↔ 任一人类金标 匹配 | **43/199 = 21.6%** |
| 覆盖任一金标 | 68/1,163 = 5.8% |
| **E 金标覆盖** | **5/40 = 12.5%** |

**5 条 E 命中（示例）**

| 篇 | 人类 E 金标 | 我们的候选（类型） |
|---|---|---|
| tiKHRTqaUD | 只限定正负奖励似乎太窄 | “混合符号奖励”定义过窄，仅指独立正负项，限制结论适用范围（definition） |
| Xlayxj2fWp | 关心的是“文本是否来自某 LLM”，不是 5–10 个具体模型 | 模型溯源结论超出证据（overclaim） |
| u3dHl287oB | 遗忘上界很特定于线性回归任务 | 仅两任务、线性、无正则设置，结论被表述为普适（setting） |
| hr4HTShC6l | 方法需要“without shortcuts dataset”来检测捷径 | 方法依赖已知 OOD 测试集，与“检测训练数据捷径”的定位不符（setting） |
| UXALv0lJZS | 不相关分块假设是强简化，语音里未必成立 | 上界仅适用于顺序处理不相关分块，限制结论普适性（setting） |

## 四、踩坑（都已解）

1. **两个 e_probe 进程同时写一个 state** → 互相覆盖（日志 21/25 但 state 只有 5 篇）。→ 单进程顺序跑。
2. `pkill -f e_probe.py` 把自己的 bash 也匹配杀掉（命令行含同串）→ 用 `[e]_probe.py`，且 kill 与 nohup 分两次 exec。
3. qwen 长 prompt 输出 schema 漂移（summary/其它抽取 schema）→ 换 deepseek（5–6s/篇）。
4. **JSON 非法转义**（LaTeX `\%`、`\left`、`\prime`）：2 篇解析失败 → 逐字符扫描器修非法转义后救回（**不能**用 regex 粗暴替换，会把合法 `\\` 变 3 个反斜杠）。
5. 匹配用 qwen 太慢（3 分钟才 1/23）→ 换 deepseek（1 分钟 23 篇）。

## 五、怎么读 / 局限

- 12.5% 的 E 覆盖**不高**，不能说“推理型问题解决了”。
- 没有在同一批 25 篇上跑旧引擎（v18）做对照 → 目前无法说“比旧的好多少”。**下一步第一件事**。
- judge 同源（deepseek 生成 + deepseek 判）→ 可能高估；应换 qwen/glm 复核。
- E 金标很宽（有的像“I am fine with simple experiments…”这种主观取舍），prompt 只能抓形式化的推理漏洞。
- 只有 25 篇 / 40 条 E，覆盖面小；还没做人工抽检。

## 六、下一步

1. **同口径 baseline**：这 25 篇跑 v18/现有引擎，算 E 覆盖率 → 才能判断 12.5% 是否提升。
2. **prompt v2**：`claim → premise → gap` 三段式；强制 claim_quote 必锚；试 k=5 采样 union。
3. 扩到 B/D/A（B 贡献↔证据、D 文献基线、A 数值复算）。
4. 人工抽检 ≥20 条（判有用/误报）。
5. 把 E 审查接进产品（证明审查 / 新版工作台）——通过门控（锚点必须逐字命中，否则不给结论）。

## 附：qwen 为什么慢（2026-12-23 实测）

- 模型：qwen3.8-flash（dashscope），llm.call_llm 默认 **thinking 开**（只有 QWEN_THINKING=0 才关）。
- 同一 E 任务 prompt（4.5 万字全文，prompt_tokens ≈ 10,250）：
  - thinking **开**：75.0s，completion_tokens **7663**（思考 token 也计入）
  - thinking **关**：15.6s，completion_tokens **1273**，schema 正常
- 简单总结（3 万字，prompt≈7900 tok）：thinking 开 6.2s / completion 431；关 2.4s / completion 145。
- 短问答（1+1）：1s（47 completion tokens）→ 说明不是 qwen 本身慢，是长 prompt + thinking。
- 结论：**结构化抽取任务应 QWEN_THINKING=0（约 5 倍速）或用 deepseek（本篇 5–6s）**；step14 E 探针因此用的 deepseek。
