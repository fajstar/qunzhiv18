# 群智研究工具 API / MCP 插件（2026-12-24）

> 把 2026-12 的研究产出（锚定核验 / E 类推理审查 / 缺消融 / 错误检测 / 分类 / 文献地图）统一成
> **一个 HTTP API + 一个 MCP stdio 插件**，让别人的 AI 工作流直接调用。

- **Base URL**：`https://qunzhi.team:8443/research`（443 同路径：`https://qunzhi.team/research`）
- **鉴权**：`?key=qunzhi2026` 或请求头 `X-API-Key: qunzhi2026`
- **服务**：`/home/ubuntu/research_api`（FastAPI :5030，systemd `qunzhi-research-api`，nginx `location /research/` → 127.0.0.1:5030）
- **限速**：LLM 类接口 12 次/分钟/IP（`RESEARCH_LLM_PER_MIN`）；`/anchor/verify`、`/lit/*` 不限
- **文档**：`GET /research/tools`（工具清单）、`GET /research/meta`（边界/可信度说明）

## 一、14 个工具

| 工具 | 端点 | 类型 | 一句话 |
|---|---|---|---|
| `anchor_verify` | `POST /anchor/verify` | 确定性（不花钱）| 逐字锚定核验：quote 是否逐字出现在 text 里（空白无关）→ anchor_ok / anchor_rate |
| `e_review` | `POST /e_review` | LLM | **推理型（E 类）审查**：假设/逻辑跳跃/过度断言/定义/设置 → 每条带逐字 claim_quote + premise_quote + why + check |
| `ablation_plan` | `POST /ablation/plan` | LLM | **缺消融建议**（AblationBench 官方 planner prompt）→ ≤k 条 name/ablated_part/action/replacement |
| `errors_detect` | `POST /errors/detect` | LLM | **论文错误检测**（PaperAudit 8 类 prompt）→ JSON 数组 {error_location,error_type,error_explanation} |
| `flaws_identify` | `POST /flaws/identify` | LLM | **FLAWS 找错+定位**（官方 identification prompt）→ ≤10 条 :error_text: 摘录 |
| `classify_issue` | `POST /classify/issue` | LLM | **审稿批评 9 类分类**（IAA codebook）：T1/T2/A/B/C/D/E/J/O |
| `lit_classify` | `POST /lit/classify` | 本地模型 | 文献 task×method 5 类分类（TF-IDF + LogReg；macroF1 .677/.699）|
| `lit_map` | `GET /lit/map` | 数据 | 审稿质量文献 **5×5 地图**（642 篇）+ 空白格 + 软计数 |
| `novelty_check` | `POST /novelty/check` | LLM+检索 | **新颖性查重**：claim/idea → 908k 库检索 prior art → 判 already_done / recombination / novel / unclear + 逐字 quote + anchor_ok |
| `anchor_find` | `POST /anchor/find` | LLM | **找引文**：claim + 原文 → 逐字引文（≤top_n 条）+ anchor_ok 校验 |
| `gap_hypothesis` | `POST /gap/hypothesis` | LLM+检索 | **空白→假设→查新**：给空白格（如 生成×其他）→ n 条可证伪假设（claim_zh/claim_en）+ 每条 novelty verdict |
| `hypothesis_review` | `POST /hypothesis/review` | LLM | **假设推理审稿**：给一条假设 → verdict(sound/weak/flawed) + ≤3 条 issues + min_test（最小实验）|
| `hypothesis_revise` | `POST /hypothesis/revise` | LLM | **假设修订**：给假设 + 审稿 issues → 修订版 claim_zh/claim_en + changes（改了什么）|
| `gap_extract` | `POST /gap/extract` | LLM | **作者自述 gap**：论文全文 → limitations / future work → gap_zh + 逐字 quote + kind + anchor_ok |

### 1.1 anchor_verify（确定性）

```bash
curl -s -X POST "https://qunzhi.team:8443/research/anchor/verify?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world. This is a test.","quotes":["Hello world","not here"]}'
# -> {"ok":true,"results":[{"quote":"Hello world","anchor_ok":true},...],"n_ok":1,"total":2,"anchor_rate":0.5}
```

### 1.2 e_review（推理型 E 类审查）

```bash
curl -s -X POST "https://qunzhi.team:8443/research/e_review?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"title":"...","fulltext":"（论文全文，截前 45000 字符）","max_issues":8}'
```
返回：`{"ok":true,"issues":[{"type":"overclaim","claim":"...","claim_quote":"...","premise_quote":"...","why":"...","check":"...","anchor_claim":true,"anchor_premise":true}],"n":3,"anchor_claim_rate":1.0}`
可选 `samples`（1–3，按温度 0/0.7/1.0 多采样并集去重）、`temperature`。
`auto_anchor: true`：对 `anchor_claim=false` 的 issue 自动用 `anchor_find` 找逐字引文（回填 `found_quote` / `found_anchor_ok`）——实测 35 篇 278 条里 9 条 anchor 失败 → **9/9 补回逐字 quote**。

### 1.3 ablation_plan

```bash
curl -s -X POST "https://qunzhi.team:8443/research/ablation/plan?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"title":"...","abstract":"...","fulltext":"...","num_ablations":5}'
```
返回 `plan`（≤5 条）+ `anchor_ok`。

### 1.4 errors_detect

```bash
curl -s -X POST "https://qunzhi.team:8443/research/errors/detect?key=qunzhi2026" \
  -H "Content-Type: application/json" -d '{"text":"（要审的文本）"}'
```
返回 `findings`（error_location/error_type/error_explanation/anchor_ok）。

### 1.5 flaws_identify

```bash
curl -s -X POST "https://qunzhi.team:8443/research/flaws/identify?key=qunzhi2026" \
  -H "Content-Type: application/json" -d '{"fulltext":"（论文 LaTeX/全文）"}'
```
返回 `chunks`（text/anchor_ok）。

### 1.6 classify_issue

```bash
curl -s -X POST "https://qunzhi.team:8443/research/classify/issue?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"issues":["The paper assumes ...","The notation is not intuitive ..."]}'
# -> {"results":[{"i":0,"issue":"...","code":"E"}, ...]}
```

### 1.7 lit_classify

```bash
curl -s -X POST "https://qunzhi.team:8443/research/lit/classify?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"title":"Peer review generation with LLMs","abstract":"We generate review comments."}'
# -> {"task5":"生成","method5":"LLM","prob_task":{...},"prob_method":{...}}
```

### 1.8 lit_map

```bash
curl -s "https://qunzhi.team:8443/research/lit/map?key=qunzhi2026"
# -> {"n_review_related":642,"task_order":["生成","分析","决策","资源"],"method_order":["LLM","数据实证","系统分析","综述","其他"],
#     "matrix":[[55,6,28,0,1],[67,161,35,0,12],[16,38,56,12,73],[1,59,4,18,0]],"gaps":[...],"soft_task":{...}}
```

### 1.9 novelty_check（2026-12-24 晚加）

```bash
curl -s -X POST "https://qunzhi.team:8443/research/novelty/check?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"claim":"A multi-agent framework where planner, retriever and specialist agents detect errors in scientific papers with evidence.","context":"scientific error detection","top_k":8}'
# -> {"verdict":"recombination","summary":"...","prior_art":[{"pid":"...","title":"...","year":2025,"relation":"related","quote":"...","anchor_ok":true,"why":"..."}],"n_retrieved":8}
```
verdict ∈ `already_done | recombination | novel | unclear`；prior_art 的 quote 都过 anchor_ok（是摘要的逐字子串）。

### 1.10 anchor_find（2026-12-24 晚加）

```bash
curl -s -X POST "https://qunzhi.team:8443/research/anchor/find?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"claim":"（中文/英文 claim）","text":"（原文，截前 45000 字符）","top_n":3}'
# -> {"quotes":[{"quote":"...verbatim...","why":"...","anchor_ok":true}],"n":3,"anchor_rate":1.0}
```
实测：981 条 claim（dev 199 + holdout 782）→ **anchor_ok 85.9% / 88.7%**（能给出一条逐字引文）。

### 1.11 gap_hypothesis（2026-12-26 加）—— 空白 → 假设 → 查新

```bash
curl -s -X POST "https://qunzhi.team:8443/research/gap/hypothesis?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"gap":"生成×其他","n":3,"check_novelty":true}'
```
→ `{"ok":true,"gap":"生成×其他","count":"1","n":3,"hypotheses":[
     {"id":1,"claim_zh":"…","claim_en":"…","novelty":{"verdict":"novel","summary":"…","prior_art":[…]}}
   ]}`
- gap 形如 `任务×方法`（会去 lit_map 查该格计数、邻近格）；`check_novelty=false` 可只生成不查新；`n` 1–10。
- 实测：`生成×其他` n=3 → 27s，2 novel / 1 recombination。


### 1.12 hypothesis_review（2026-12-26 晚加）—— 假设的「推理审稿」

**用途**：`gap_hypothesis` 生成的假设，过一遍 E 类口径的推理审稿（可检验性/假设/过强断言/定义不清/设置）。

```bash
curl -s -X POST "https://qunzhi.team:8443/research/hypothesis/review?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"claim":"（假设中文）","claim_en":"…","gap":"生成×其他"}'
```
→ `{"verdict":"sound|weak|flawed","issues":[{"type":"definition","claim":"…","why":"…","check":"…"}],"min_test":"≤80字：最小实验"}`

- `gap_hypothesis` 的 `review` 参数（**默认 true**）→ 每条假设自动带 `review` 字段；`review=false` 可跳过。
- 实测：`生成×其他` n=2 → 24.6s，2 条都是 `novelty=recombination` + `review=weak`（各 3 条 issues + min_test）。
- ⚠️ **verdict 不可靠**：同一 deepseek 自审；两轮 revision 5/5 仍 weak（移动球门）→ 看 `issues` + `min_test`，别用 verdict 当优化目标。返回里有 `verdict_note` 说明。


### 1.13 hypothesis_revise（2026-12-28 加）—— 把 weak issues 回灌成修订版

```bash
curl -s -X POST "https://qunzhi.team:8443/research/hypothesis/revise?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"claim":"…","claim_en":"…","gap":"生成×其他","issues":[{"type":"definition","claim":"…","why":"…","check":"…"}]}'
```
→ `{"claim_zh":"修订版","claim_en":"…","changes":"≤120字：改了什么"}`

- 配合 `hypothesis_review` 做 revision：`review → revise → review …`（实测 2 轮都还是 weak，见 `_子项目_revision_20261228.md`）
- MCP：`qunzhi_hypothesis_revise`


### 1.14 gap_extract（2026-12-30 加）—— 空白来源 2：作者自述 gap

```bash
curl -s -X POST "https://qunzhi.team:8443/research/gap/extract?key=qunzhi2026" \
  -H "Content-Type: application/json" \
  -d '{"text":"（论文全文，截前 60000 字符）","title":"…","max_gaps":4}'
```
→ `{"gaps":[{"gap_zh":"…","quote":"…verbatim…","kind":"limitation|future_work|open_question","anchor_ok":true}],"n":4}`

- 内部：自动摘 limitations / future work 附近片段（≤12000 字）→ LLM 抽 gap → quote 对全文 anchor 校验
- 实测 30 篇：97 条 gap（limitation 64 / future_work 21 / open_question 12）；**anchor 84/97 = 86.6%**
- 这是「作者自述」的 gap，**不是**「没人做过」；与 640 篇地图的「组合空白」互补
- MCP：`qunzhi_gap_extract`

## 二、MCP 插件（stdio）

`/home/ubuntu/research_api/mcp_research.py` —— 14 个工具同名暴露为 MCP tools
（`qunzhi_anchor_verify`、`qunzhi_e_review`、`qunzhi_ablation_plan`、`qunzhi_error_detect`、
`qunzhi_flaws_identify`、`qunzhi_classify_issue`、`qunzhi_lit_classify`、`qunzhi_lit_map`、
`qunzhi_novelty_check`、`qunzhi_anchor_find`、`qunzhi_gap_hypothesis`、`qunzhi_hypothesis_review`、`qunzhi_hypothesis_revise`、`qunzhi_gap_extract`）。

**在 Claude Desktop / Cursor / DSH 等 MCP 客户端里配置**：

```json
{
  "mcpServers": {
    "qunzhi-research": {
      "command": "/home/ubuntu/qunzhi/venv/bin/python",
      "args": ["/home/ubuntu/research_api/mcp_research.py"],
      "env": {"QUNZHI_RESEARCH_BASE": "http://127.0.0.1:5030", "QUNZHI_RESEARCH_KEY": "qunzhi2026"}
    }
  }
}
```
（在服务器上跑用 `127.0.0.1:5030`；从外面连用 `https://qunzhi.team:8443/research`。）
协议：MCP over stdio（JSON-RPC 2.0，一行一条）；已实测 `initialize` / `tools/list` / `tools/call`。

> 另有旧的 v18 产品类 MCP（`/home/ubuntu/paperlib/base/mcp_server.py`：检索 / 论文详情 / v18 自检 等）
> —— 两套可以同一个客户端里都配上：产品工具 + 研究工具。

## 三、边界 / 可信度（`GET /research/meta`）

| 工具 | 实测水平 | 别把它当什么 |
|---|---|---|
| `anchor_verify` | 确定性，AblationBench 97% / FLAWS 92% / PaperAudit 99% | 它只查「是不是逐字在原文本里」，不判对错 |
| `e_review` | holdout E 覆盖 **16.9%**（43/255）、claim 锚定 86.8% | 研究预览，不是全检；会漏很多 |
| `ablation_plan` | AblationBench 300 篇 F1≈0.24（单采样 baseline）| 论文最好 ~0.45；建议要人看 |
| `errors_detect` | PaperAudit 324/517：R .741 / P .222 / F1 .342、锚定 99.3% | 只有部分（qwen 中断）；P 低 |
| `flaws_identify` | FLAWS 67 篇 hit 40.3%、锚定 92.2% | 与 GPT-5 39.1%@k=10 同量级 |
| `classify_issue` | 9 类 codebook（人工 IAA κ=0.793，30 条）| LLM 自标；边界类不稳 |
| `lit_classify` / `lit_map` | 4,716 条 LLM 标签；CV macroF1 .677/.699；审稿相关抽样 precision 95% | 审稿相关 ≈640 篇；「空白」只说明没人做，不说明值得做 |

## 四、运维

```bash
sudo systemctl status qunzhi-research-api        # 服务状态
sudo journalctl -u qunzhi-research-api -n 50     # 日志
sudo systemctl restart qunzhi-research-api       # 重启
curl -s http://127.0.0.1:5030/health
# 文件：/home/ubuntu/research_api/{research_api.py,mcp_research.py,lit_model.joblib,lit_map.json,
#       rab_prompts.json,pa_template.json,train_lit_model.py}
# nginx: /etc/nginx/sites-available/qunzhi.team → location /research/ → http://127.0.0.1:5030/
#        备份 qunzhi.team.bak_research_20261224
```

## 五、一句话的用法

- **别的 AI 工作流**：配 MCP（`qunzhi-research`）→ 直接调 14 个工具；
- **或直接打 HTTP**：`https://qunzhi.team:8443/research/<path>?key=qunzhi2026`；
- **先看 `/tools` 和 `/meta`** 再决定用它做什么。
