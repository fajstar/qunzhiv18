# 群智研究工具 · Quickstart（3 个主推工具）

> Base：`https://qunzhi.team:8443/research` ｜ key：`qunzhi2026`（`?key=` 或 `X-API-Key`）
> 全部 10 个工具见 `GET /tools`；边界/可信度见 `GET /meta`。
> （本机到 443 会被 reset → 用 8443；443 同路径也在。）

## ① `anchor_verify` — 逐字锚定核验（确定性，不花 LLM）

**用途**：别人 AI 的产出里，有一句「引文」——它真的逐字出现在原文里吗？

```bash
curl -s -X POST "https://qunzhi.team:8443/research/anchor/verify?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"text":"The proposed method achieves 91.2% accuracy on the benchmark.","quotes":["achieves 91.2% accuracy","achieves 95% accuracy"]}'
```
→ `{"ok":true,"results":[{"quote":"achieves 91.2% accuracy","anchor_ok":true},…],"n_ok":1,"total":2,"anchor_rate":0.5}`

- 匹配规则：去空白 + 折大小写后的子串（`re.sub(r"\s+","",s).lower()`）。
- 跨 3 个 benchmark 验证过 92–99%（见 `/meta`）。

## ② `novelty_check` — 这个想法新吗？（检索 + LLM）

**用途**：AI 提出的候选 idea → 在 908k 论文库检索 prior art → 判「已做过 / 重组 / 新」+ 逐字引用。

```bash
curl -s -X POST "https://qunzhi.team:8443/research/novelty/check?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"claim":"A rule-based system that checks numerical consistency between paper body text and experiment tables.","context":"automated peer review","top_k":8}'
```
→ `{"verdict":"recombination","summary":"…","prior_art":[{"pid":"…","title":"…","year":2025,"relation":"related","quote":"…","anchor_ok":true,"why":"…"}],"n_retrieved":8}`

- verdict ∈ `already_done | recombination | novel | unclear`
- `prior_art[].quote` 都是摘要的**逐字**子串（`anchor_ok`）。
- 实测：库内 40 篇 37/40 判 already_done；库外 20 条空白格假设 0 条误判 already_done（9 novel / 11 recombination）；引用 93% anchor_ok。

## ③ `e_review` — 推理型（E 类）审稿员

**用途**：给论文全文 → 找「假设未证 / 结论过强 / 设置不匹配 / 定义不一致 / 证明缺步」类问题，**每条带逐字 quote**。

```bash
curl -s -X POST "https://qunzhi.team:8443/research/e_review?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"title":"…","fulltext":"（论文全文，截前 45000 字符）","max_issues":8}'
```
→ `{"issues":[{"type":"overclaim","claim":"…","claim_quote":"…","premise_quote":"…","why":"…","check":"…","anchor_claim":true,"anchor_premise":true}],"n":8,"anchor_claim_rate":0.97}`

- 加 `"auto_anchor": true`：对 `anchor_claim=false` 的 issue 自动用 `anchor_find` 找逐字引文（回填 `found_quote` / `found_anchor_ok`）。实测 35 篇 278 条里 9 条 anchor 失败 → 9/9 自动补回逐字 quote。
- 可选：`samples` 1–3（多采样并集），`temperature`。

**边界（先读再信）**：holdout E 覆盖 **16.9%**（43/255）、18/35 篇零命中 → 只当 "second-opinion checklist"，**不是全检、不是分数**。详见 `_子项目_E边界_20261225.md`。

## 一段最小 Python

```python
import json, urllib.request

BASE = "https://qunzhi.team:8443/research"
KEY = "qunzhi2026"

def call(path, payload=None):
    req = urllib.request.Request(f"{BASE}{path}?key={KEY}",
        data=json.dumps(payload).encode() if payload else None,
        headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=600).read())

print(call("/anchor/verify", {"text": "Some text here.", "quotes": ["text here", "nope"]}))
print(call("/novelty/check", {"claim": "Rule-based numerical consistency checks for paper tables."}))
```

## MCP（给 Claude / Cursor / DSH 等）

```json
{"mcpServers": {"qunzhi-research": {
  "command": "/home/ubuntu/qunzhi/venv/bin/python",
  "args": ["/home/ubuntu/research_api/mcp_research.py"],
  "env": {"QUNZHI_RESEARCH_BASE": "http://127.0.0.1:5030", "QUNZHI_RESEARCH_KEY": "qunzhi2026"}}}}
```
tool 名：`qunzhi_anchor_verify` / `qunzhi_novelty_check` / `qunzhi_e_review` …（共 10 个，见 `tools/list`）。

## 注意

- **限速**：LLM 类接口 12 次/分钟/IP（外网）；`anchor_verify`、`lit_*` 不限；本机/内网不限。
- LLM 后端：deepseek-chat（qwen / GLM 欠费）。
- 判官都是 **LLM**，不是人工金标。
