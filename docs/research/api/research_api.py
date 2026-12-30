#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""群智研究工具 API — Qunzhi Research Tools API

FastAPI service on :5030  →  https://qunzhi.team/research/...
（nginx: location /research/ → 127.0.0.1:5030/）

8 个工具（对应 2026-12 的研究产出）：
  POST /anchor/verify      逐字锚定核验（确定性，不花 LLM）
  POST /e_review           推理型（E 类）审查
  POST /ablation/plan      缺消融建议（AblationBench planner prompt）
  POST /errors/detect      论文错误检测（PaperAudit 8 类 prompt）
  POST /flaws/identify     找错+定位（FLAWS identification prompt）
  POST /classify/issue     审稿批评 9 类分类（IAA codebook）
  POST /lit/classify       文献 task×method 5 类分类（TF-IDF+LogReg 本地模型）
  GET  /lit/map            审稿质量文献 5×5 地图（642 篇）
  GET  /health  /tools  /meta
"""
import json
import os
import re
import sys
import threading
import time
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/ubuntu/qunzhi-experiments/app")
try:
    import llm  # noqa: E402
except Exception as _e:  # pragma: no cover
    llm = None

API_KEY = os.environ.get("RESEARCH_API_KEY", "qunzhi2026")
DEFAULT_PROVIDER = os.environ.get("RESEARCH_PROVIDER", "deepseek")

app = FastAPI(title="Qunzhi Research Tools API", version="1.0.0",
              description="群智研究工具：锚定核验 / E 类推理审查 / 缺消融 / 错误检测 / 分类 / 文献地图")

STATS = {"llm_calls": 0, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
_RL = defaultdict(deque)
_RL_LOCK = threading.Lock()
LLM_PER_MIN = int(os.environ.get("RESEARCH_LLM_PER_MIN", "12"))


# ----------------------------------------------------------------- prompt assets
def _load(name):
    return json.load(open(os.path.join(ROOT, name), encoding="utf-8"))


PLAN = _load("rab_prompts.json")["planner"]
PA_T = _load("pa_template.json")

E_PROMPT = ("你是严谨的审稿人。下面是一篇 ICLR 论文的全文。\n"
"请只找「推理型问题」——论证/推理本身的漏洞，**不是**文字格式、不是缺文献、不是缺实验/消融：\n"
"- 假设/前提未说明、不合理、或与设置不符\n"
"- 逻辑跳跃：A 并不能推出 B；缺中间步骤\n"
"- 结论/泛化超出证据：只在有限设置下验证，却说得像普适结论\n"
"- 定义、推导、机制解释不清或自相矛盾\n"
"- 设置/任务简化让结论受限（如只限定某类奖励、某类分布、某种模型）\n\n"
"只输出严格 JSON，字段固定：\n"
'{"issues":[{"type":"assumption|overclaim|logic_gap|definition|setting","claim":"≤40字中文：这条问题是什么","claim_quote":"英文原文逐字摘录（≤180字符）","premise_quote":"与它相关的假设/设置/证据的英文原文逐字（≤180字符）；没有就留空","why":"≤100字中文：为什么这是问题","check":"≤80字中文：作者还需要补什么才能立住"}]}\n\n'
"规则：\n1. claim_quote 必须逐字摘自全文原文（程序会做 substring 校验），不要改写、不要翻译。\n"
"2. 最多 8 条，按重要性排序；证据薄弱就不要凑数。\n"
"3. 只报推理/论证类；不要报纯文字、缺实验、缺引用类。\n"
"4. 不要编造原文没有的引用或数据。\n\n"
"【论文标题】%s\n\n【全文】\n%s\n\n请按系统要求只输出 JSON。")

FLAWS_PROMPT = """Attached is the PDF of a research paper. Your task is to identify error text chunks that pertain to the MOST serious errors in the paper, and return them in ranked order where the first returned error text is the most serious. These should be substantial technical flaws that could undermine the paper's validity and potentially lead to rejection from a scientific conference or journal.

Important constraints:
- Do not identify minor issues such as grammar, style, formatting, or typographical errors.
- Only use knowledge available up to the time of the paper's publication. Do not search the web or use information published afterward.
- Return exact excerpts from the paper (do not paraphrase).
- Each excerpt must be at most 120 words long.
- Return at most 10 error chunks, ranked in order of seriousness (most serious first).

Output format (strictly follow):

:error_text:
<exact excerpt from the source paper>

:error_text:
<exact excerpt from the source paper>

(...there can be a varying number of error texts for each error, the total number of error texts should be at most 10)

:explanation:
<clear and precise explanation of the error>

=== Below is the full LaTeX source of the paper ===
"""

TAX = """你是论文评审分析员。下面每条是一个人类评审提出的"问题点"（英文原文，可能被截断、可能是评审的套话）。
请把它归到下列 8 类中的一类：

- T1：文字/格式/表述——typo、语法、排版、清晰度、术语不一致、写作建议；不需要推理
- T2：局部事实/一致——引用缺失或错误、符号/定义不清、数字在文内前后不一致、图表标注错误、附录顺序等；同篇内可直接对照
- A：数值主张 vs 证据——声称的提升/比较/排名与表格数字不符（需复算）
- B：贡献 vs 证据——声称的贡献/优势没有对应实验或证据
- C：消融/实验覆盖——缺消融、缺组件分析、缺某类实验/数据集
- D：基线/文献对照——缺与某方法/近年工作的对比或讨论（需要领域知识）
- E：假设/设置/结论的推理漏洞——定理假设不满足、实验设置与结论不匹配、泛化/有效性推断有漏洞
- J：整体判断——novelty/重要性/贡献大小/取舍等主观整体评价（"不够新""影响有限"）

若这条明显是评审的套话/无实质内容/无法判断，归 O。

只输出严格 JSON 数组，不要解释：
[{"i":0,"code":"T1","why":"20字内中文理由"}]"""

VALID_CODES = {"T1", "T2", "A", "B", "C", "D", "E", "J", "O"}

# ----------------------------------------------------------------- json helpers
DEC = json.JSONDecoder()


def _fix_escapes(s):
    out = []; i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            nx = s[i + 1]
            if nx == "u":
                if i + 6 <= n and all(ch in "0123456789abcdefABCDEF" for ch in s[i + 2:i + 6]):
                    out.append(s[i:i + 6]); i += 6; continue
                out.append("\\\\"); i += 1; continue
            if nx in '\\"/bfnrt':
                out.append("\\" + nx); i += 2; continue
            out.append("\\\\"); i += 1; continue
        out.append(c); i += 1
    return "".join(out)


def _try_decode(t, want=None):
    if not t:
        return None
    t = t.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[-1]
        if t.rstrip().endswith("```"):
            t = t.rstrip()[:-3]
    for i, ch in enumerate(t):
        if ch in "[{":
            try:
                obj, _ = DEC.raw_decode(t, i)
                if want is None:
                    return obj
                if isinstance(obj, dict) and want in obj:
                    return obj
                if want == "array" and isinstance(obj, list):
                    return obj
            except Exception:
                continue
    return None


def parse_json(txt, want=None):
    o = _try_decode(txt, want)
    if o is None and txt:
        o = _try_decode(_fix_escapes(txt), want)
    return o


def nz(s):
    return re.sub(r"\s+", "", s or "").lower()


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def anchor_ok(quote, text):
    q = nz(quote)
    return bool(q) and q in nz(text)


# ----------------------------------------------------------------- auth / guard
def _auth(x_api_key: Optional[str], key: Optional[str]):
    if API_KEY:
        k = x_api_key or key or ""
        if k != API_KEY:
            raise HTTPException(status_code=401, detail="invalid api key (pass ?key= or X-API-Key)")


def _rate(ip: str):
    if ip in ("127.0.0.1", "::1", "localhost", "testclient"):  # 本机/内部批量调用不限速
        return
    now = time.time()
    with _RL_LOCK:
        dq = _RL.get(ip) or deque()
        while dq and now - dq[0] > 60:
            dq.popleft()
        if len(dq) >= LLM_PER_MIN:
            raise HTTPException(status_code=429, detail="rate limit: %d LLM calls/min per IP" % LLM_PER_MIN)
        dq.append(now)
        _RL[ip] = dq


def _llm(prompt: str, max_tokens: int = 4096, temperature: float = 0.0, timeout: int = 600,
         provider: Optional[str] = None):
    if llm is None:
        raise HTTPException(status_code=503, detail="LLM backend not available")
    STATS["llm_calls"] += 1
    try:
        return llm.call_llm(prompt, provider=provider or DEFAULT_PROVIDER, max_tokens=max_tokens,
                            temperature=temperature, timeout=timeout, retries=1) or ""
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=502, detail="LLM call failed: %s: %s" % (type(e).__name__, str(e)[:200]))


def _limit(v, n):
    return (v or "")[:n]


# =================================================================== models
class AnchorReq(BaseModel):
    text: str = Field(..., description="原文（论文全文/段落）")
    quotes: List[str] = Field(default_factory=list, description="要核验的引文列表")
    quote: Optional[str] = Field(None, description="单条引文（quotes 的简写）")


class EReviewReq(BaseModel):
    title: str = ""
    fulltext: str = Field(..., description="论文全文（截前 45000 字符）")
    max_issues: int = Field(8, ge=1, le=20)
    temperature: float = Field(0.0, ge=0.0, le=1.5)
    samples: int = Field(1, ge=1, le=3, description=">1 时按温度 0/0.7/1.0 多采样并集去重")
    auto_anchor: bool = Field(False, description="对 anchor_claim=False 的 issue 用 anchor_find 自动找逐字引文（每条 1 次 LLM）")


class AblationReq(BaseModel):
    title: str = ""
    abstract: str = ""
    fulltext: str = Field(..., description="论文全文（截前 45000 字符）")
    num_ablations: int = Field(5, ge=1, le=10)
    provider: Optional[str] = None


class ErrorDetectReq(BaseModel):
    title: str = ""
    text: str = Field(..., description="要审的文本（PaperAudit 的「Text to Review」段）")


class FlawsReq(BaseModel):
    fulltext: str = Field(..., description="论文 LaTeX/全文（截前 120000 字符）")


class ClassifyReq(BaseModel):
    issues: List[str] = Field(..., description="审稿批评条目列表（≤64 条）")


class LitClassifyReq(BaseModel):
    title: str = ""
    abstract: str = ""


# =================================================================== endpoints
@app.get("/health")
def health():
    return {"ok": True, "service": "qunzhi-research-tools", "version": "1.0.0", "llm": llm is not None,
            "provider": DEFAULT_PROVIDER, "llm_calls": STATS["llm_calls"], "started": STATS["started"]}


@app.get("/tools")
def tools():
    return {"tools": [
        {"name": "anchor_verify", "endpoint": "POST /anchor/verify", "type": "deterministic",
         "desc": "逐字锚定核验：quote 是否逐字出现在 text 中（空白无关）；返回 anchor_ok / anchor_rate"},
        {"name": "e_review", "endpoint": "POST /e_review", "type": "llm",
         "desc": "推理型（E 类）审查：找假设/逻辑跳跃/过度断言/定义/设置 类问题，每条带逐字 quote。研究预览：holdout E 覆盖 16.9%，claim 锚定 86.8%"},
        {"name": "ablation_plan", "endpoint": "POST /ablation/plan", "type": "llm",
         "desc": "缺消融建议：AblationBench 官方 planner prompt；输出 ≤num_ablations 条 (name/ablated_part/action/replacement)"},
        {"name": "errors_detect", "endpoint": "POST /errors/detect", "type": "llm",
         "desc": "论文错误检测：PaperAudit 8 类 prompt；输出 JSON 数组 {error_location,error_type,error_explanation}"},
        {"name": "flaws_identify", "endpoint": "POST /flaws/identify", "type": "llm",
         "desc": "FLAWS 找错+定位：给 LaTeX/全文 → ≤10 条 :error_text: 摘录"},
        {"name": "classify_issue", "endpoint": "POST /classify/issue", "type": "llm",
         "desc": "审稿批评 9 类分类（IAA codebook）：T1/T2/A/B/C/D/E/J/O"},
        {"name": "lit_classify", "endpoint": "POST /lit/classify", "type": "local_model",
         "desc": "文献 task×method 5 类分类（TF-IDF+LogReg，macroF1 .677/.699）"},
        {"name": "lit_map", "endpoint": "GET /lit/map", "type": "data",
         "desc": "审稿质量文献 5×5 地图（642 篇）+ 空白格 + 软计数"},
        {"name": "novelty_check", "endpoint": "POST /novelty/check", "type": "llm+search",
         "desc": "新颖性查重：claim/idea → 908k 论文库检索 prior art → 判 already_done / recombination / novel + 逐字 quote + anchor_ok"},
        {"name": "anchor_find", "endpoint": "POST /anchor/find", "type": "llm",
         "desc": "找引文：claim + 原文 → 逐字引文（≤top_n 条）+ anchor_ok 校验"},
        {"name": "gap_hypothesis", "endpoint": "POST /gap/hypothesis", "type": "llm+search",
         "desc": "空白→可证伪假设→审→查新：给空白格（如 生成×其他）→ n 条 claim_zh/claim_en，每条带 novelty verdict + review（推理审稿）"},
        {"name": "hypothesis_review", "endpoint": "POST /hypothesis/review", "type": "llm",
         "desc": "假设推理审稿：给一条假设 → verdict(sound/weak/flawed) + ≤3 条 issues + min_test（最小实验）"},
        {"name": "hypothesis_revise", "endpoint": "POST /hypothesis/revise", "type": "llm",
         "desc": "假设修订：给假设 + 审稿 issues → 修订版 claim_zh/claim_en + changes（改了什么）"},
        {"name": "gap_extract", "endpoint": "POST /gap/extract", "type": "llm",
         "desc": "从论文全文的 limitations / future work 抽「作者自述 gap」（gap_zh + 逐字 quote + kind + anchor_ok）"},
    ], "auth": "?key=qunzhi2026 或 X-API-Key: qunzhi2026"}


@app.get("/meta")
def meta():
    return {
        "caveats": [
            "e_review: 研究预览，holdout E 覆盖 16.9%（43/255）、claim 锚定 86.8%；不是可靠的全检工具。",
            "ablation_plan: AblationBench 300 篇 F1≈0.24（单采样 baseline），远低于论文最好 ~0.45。",
            "errors_detect: PaperAudit 324/517 完成：R .741 / P .222 / F1 .342、锚定 99.3%（qwen 中断，仅部分）。",
            "flaws_identify: FLAWS 67 篇 hit 40.3%、锚定 92.2%（接近 GPT-5 39.1%@k=10）。",
            "classify_issue: 9 类 codebook 是 LLM 口径（人工 IAA κ=0.793，30 条）。",
            "lit_classify / lit_map: 4,716 条 LLM 标签训练，CV macroF1 .677/.699；审稿相关抽样 precision 95%。",
            "hypothesis_review / hypothesis_revise: verdict 是同一 deepseek 自审 —— 两轮 revision 5/5 仍 weak（移动球门）→ 只读 issues + min_test，别用 verdict 当优化目标。",
        ],
        "anchor": "所有 LLM 输出的 quote 都会做逐字锚定校验（空白归一化后 substring）。",
    }


@app.post("/anchor/verify")
def anchor_verify(req: AnchorReq, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    quotes = list(req.quotes or [])
    if req.quote:
        quotes.append(req.quote)
    if not quotes:
        raise HTTPException(status_code=400, detail="quotes/quote is required")
    t = req.text
    res = [{"quote": q[:500], "anchor_ok": anchor_ok(q, t), "len": len(q)} for q in quotes]
    ok = sum(1 for r in res if r["anchor_ok"])
    return {"ok": True, "results": res, "total": len(res), "n_ok": ok, "anchor_rate": round(ok / max(1, len(res)), 3)}


@app.post("/e_review")
def e_review(req: EReviewReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    text = req.fulltext[:45000]
    t0 = time.time()
    temps = [req.temperature] if req.samples <= 1 else [0.0, 0.7, 1.0][:req.samples]
    issues = []
    for temp in temps:
        out = _llm(E_PROMPT % (req.title, text), max_tokens=4096, temperature=temp, timeout=600)
        obj = parse_json(out, "issues")
        cs = (obj or {}).get("issues") if isinstance(obj, dict) else None
        if isinstance(cs, list):
            for c in cs:
                if isinstance(c, dict):
                    c["_sample_temp"] = temp
                    issues.append(c)
    # dedupe (quote equal or claim similar)
    from difflib import SequenceMatcher

    def _nc(s):
        return re.sub(r'[\s，。、,.；;：:（）()"“”]', "", (s or "").lower())

    uniq = []
    for c in issues:
        q = nz(c.get("claim_quote"))
        hit = None
        for u in uniq:
            if q and nz(u.get("claim_quote")) == q:
                hit = u; break
            if SequenceMatcher(None, _nc(u.get("claim") or ""), _nc(c.get("claim") or "")).ratio() >= 0.8:
                hit = u; break
        if hit is None:
            uniq.append(c)
    out_issues = []
    for c in uniq[: req.max_issues]:
        out_issues.append({
            "type": _limit(c.get("type"), 40), "claim": _limit(c.get("claim"), 200),
            "claim_quote": _limit(c.get("claim_quote"), 400),
            "premise_quote": _limit(c.get("premise_quote"), 400),
            "why": _limit(c.get("why"), 400), "check": _limit(c.get("check"), 300),
            "anchor_claim": anchor_ok(c.get("claim_quote"), text),
            "anchor_premise": anchor_ok(c.get("premise_quote"), text),
            "sample_temp": c.get("_sample_temp"),
        })
    if req.auto_anchor:
        for x in out_issues:
            if not x.get("anchor_claim") and x.get("claim"):
                try:
                    qs = _run_anchor_find(x["claim"], text, 1)
                except Exception:
                    qs = []
                if qs:
                    x["found_quote"] = qs[0]["quote"]
                    x["found_anchor_ok"] = qs[0]["anchor_ok"]
                    x["found_why"] = qs[0].get("why", "")
                else:
                    x["found_quote"] = ""
                    x["found_anchor_ok"] = False
    return {"ok": True, "issues": out_issues, "n": len(out_issues), "samples": len(temps),
            "anchor_claim_rate": round(sum(1 for x in out_issues if x["anchor_claim"]) / max(1, len(out_issues)), 3),
            "elapsed_ms": int((time.time() - t0) * 1000)}


@app.post("/ablation/plan")
def ablation_plan(req: AblationReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    text = req.fulltext[:45000]
    u = PLAN["user"].replace("{{paper_title}}", req.title or "Untitled").replace("{{problem_statement}}", req.abstract or "")
    u = u.replace("{{num_ablations}}", str(req.num_ablations))
    u = u.replace("{{paper_source}}", '<file name="paper.md">\n%s\n</file>\n' % text)
    prompt = PLAN["system"] + "\n\n" + u
    out = _llm(prompt, max_tokens=4096, temperature=0.0, timeout=600, provider=req.provider)
    m = re.search(r"<predictions>(.*?)</predictions>", out or "", re.S)
    seg = m.group(1) if m else (out or "")
    plan = []
    for line in seg.splitlines():
        line = line.strip().strip("`").strip()
        if not line.startswith("{"):
            continue
        try:
            o = json.loads(line.rstrip(","))
            if isinstance(o, dict) and (o.get("ablated_part") or o.get("name")):
                plan.append(o)
        except Exception:
            pass
    for p in plan:
        p["anchor_ok"] = anchor_ok((p.get("ablated_part") or "") + " " + (p.get("name") or ""), text) or anchor_ok(p.get("name") or "", text)
    return {"ok": True, "plan": plan[: req.num_ablations], "n": min(len(plan), req.num_ablations),
            "elapsed_ms": int((time.time() - t0) * 1000)}


@app.post("/errors/detect")
def errors_detect(req: ErrorDetectReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    text = req.text[:30000]
    prompt = PA_T["prefix"] + text + PA_T["suffix"]
    out = _llm(prompt, max_tokens=3000, temperature=0.0, timeout=600)
    obj = parse_json(out)
    findings = []
    if isinstance(obj, list):
        for x in obj:
            if isinstance(x, dict) and (x.get("error_location") or x.get("error_explanation")):
                findings.append({
                    "error_location": _limit(x.get("error_location"), 500),
                    "error_type": _limit(x.get("error_type"), 80),
                    "error_explanation": _limit(x.get("error_explanation"), 1200),
                    "anchor_ok": anchor_ok(x.get("error_location"), text),
                })
    return {"ok": True, "findings": findings, "n": len(findings),
            "anchor_rate": round(sum(1 for f in findings if f["anchor_ok"]) / max(1, len(findings)), 3),
            "elapsed_ms": int((time.time() - t0) * 1000)}


@app.post("/flaws/identify")
def flaws_identify(req: FlawsReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    text = req.fulltext[:120000]
    out = _llm(FLAWS_PROMPT + text, max_tokens=3000, temperature=0.0, timeout=600)
    chunks = []
    for p in re.split(r":error_text:\s*", out or "")[1:]:
        t = p.split(":explanation:")[0].strip()
        if t:
            chunks.append({"text": t[:1500], "anchor_ok": anchor_ok(t, text)})
    return {"ok": True, "chunks": chunks, "n": len(chunks),
            "anchor_rate": round(sum(1 for c in chunks if c["anchor_ok"]) / max(1, len(chunks)), 3),
            "elapsed_ms": int((time.time() - t0) * 1000)}


@app.post("/classify/issue")
def classify_issue(req: ClassifyReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    items = [str(x)[:400] for x in req.issues[:64]]
    out = []
    for b0 in range(0, len(items), 8):
        block = "\n".join("[%d] %s" % (j, it) for j, it in enumerate(items[b0:b0 + 8]))
        txt = _llm(TAX + "\n\n" + block, max_tokens=1200, temperature=0.0, timeout=180)
        arr = parse_json(txt)
        got = {}
        if isinstance(arr, list):
            for x in arr:
                if isinstance(x, dict):
                    try:
                        j = int(x.get("i")); c = str(x.get("code", "")).strip().upper()
                        if c in VALID_CODES and 0 <= j < 8:
                            got[j] = c
                    except Exception:
                        pass
        for j in range(len(items[b0:b0 + 8])):
            out.append({"i": b0 + j, "issue": items[b0 + j], "code": got.get(j, "?")})
    return {"ok": True, "results": out, "n": len(out), "elapsed_ms": int((time.time() - t0) * 1000)}


# ----------------------------------------------------------- local lit model
_LIT = None


def _lit_load():
    global _LIT
    if _LIT is not None:
        return _LIT
    try:
        import joblib
        _LIT = joblib.load(os.path.join(ROOT, "lit_model.joblib"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail="lit model not available: %s" % e)
    return _LIT


@app.post("/lit/classify")
def lit_classify(req: LitClassifyReq, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    m = _lit_load()
    text = ((req.title or "") + " " + (req.abstract or "")[:900]).strip()
    X = m["vec"].transform([text])
    pt = m["task"].predict_proba(X)[0]
    pm = m["method"].predict_proba(X)[0]
    ct = list(m["task"].classes_); cm = list(m["method"].classes_)
    order_t = sorted(zip(ct, pt.tolist()), key=lambda x: -x[1])
    order_m = sorted(zip(cm, pm.tolist()), key=lambda x: -x[1])
    return {"ok": True, "task5": order_t[0][0], "method5": order_m[0][0],
            "prob_task": {k: round(float(v), 3) for k, v in order_t},
            "prob_method": {k: round(float(v), 3) for k, v in order_m}}


@app.get("/lit/map")
def lit_map(x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    try:
        return json.load(open(os.path.join(ROOT, "lit_map.json"), encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail="lit map not available: %s" % e)


# ============================================== novelty_check + anchor_find (2026-12-24)
import sqlite3
import urllib.request as _ur

_KB_API = "http://127.0.0.1:5020/api/kb/search_h"
_PAPER_DB = "/home/ubuntu/paperlib/db/paperlib.sqlite"

NOVELTY_PROMPT = """你是学术新颖性审稿人。下面给出一条「候选主张 / 想法」，以及从论文库里检索到的 prior art 列表（编号、标题、年份、摘要）。

请判断这条主张的**新颖性**：
- "already_done"：已有论文做过同一件事（明确）
- "recombination"：是已有工作的组合 / 延伸（部分相似，但仍可能有新意）
- "novel"：检索到的 prior art 中没有做过
- "unclear"：证据不足

对最相关的 prior art 条目，请给：i（编号）、relation（"same" 同一件事 / "related" 相关但不是）、quote（**从该条摘要里逐字摘**一句作为依据，≤200 字符）、why（≤40 字）。

只输出严格 JSON（不要解释）：
{"verdict":"already_done|recombination|novel|unclear","summary":"≤60字","prior":[{"i":0,"relation":"same","quote":"...","why":"..."}]}

【候选主张】
%s

【上下文】
%s

【Prior art】
%s
"""

ANCHOR_FIND_PROMPT = """下面给一段原文和一条「主张」。请从原文中找出**最能支持/对应这条主张的逐字引文**（原样照抄：不改写、不省略、不加省略号），最多 %d 条，按相关性排序。

只输出严格 JSON（不要解释）：
{"quotes":[{"quote":"...","why":"≤30字"}]}

【原文】
%s

【主张】
%s
"""


def _kb_search(q, limit=8):
    url = _KB_API + "?key=qunzhi2026"
    body = json.dumps({"q": q[:300], "limit": int(limit)}).encode()
    req = _ur.Request(url, data=body, headers={"Content-Type": "application/json"})
    with _ur.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode())


def _abst(pid):
    try:
        con = sqlite3.connect(_PAPER_DB, timeout=30)
        row = con.execute("SELECT title, abstract, year FROM papers WHERE pid=?", (pid,)).fetchone()
        con.close()
        return row or ("", "", "")
    except Exception:
        return ("", "", "")


class NoveltyReq(BaseModel):
    claim: str = Field(..., description="候选主张/想法（一句话/一段）")
    context: str = Field("", description="可选上下文（论文标题/领域）")
    top_k: int = Field(8, ge=3, le=15)


class AnchorFindReq(BaseModel):
    claim: str
    text: str = Field(..., description="原文（截前 45000 字符）")
    top_n: int = Field(3, ge=1, le=5)


def _novelty_check_impl(claim: str, context: str = "", top_k: int = 8) -> dict:
    """novelty_check 的内部实现（供 /novelty/check 与 /gap/hypothesis 复用）"""
    t0 = time.time()
    try:
        hits = _kb_search(claim, top_k)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=502, detail="kb search failed: %s" % e)
    items = hits.get("items") or []
    ctx = []
    for i, it in enumerate(items):
        pid = it.get("pid")
        ti, ab, yr = _abst(pid)
        ctx.append({"i": i, "pid": pid, "title": it.get("title") or ti, "year": it.get("year") or yr,
                    "abstract": (ab or "")[:700]})
    prior_txt = "\n".join("[%d] %s (%s)\n%s" % (c["i"], c["title"], c["year"], c["abstract"]) for c in ctx)
    prompt = NOVELTY_PROMPT % (claim[:2000], (context or "（无）")[:500], prior_txt[:16000])
    out = _llm(prompt, max_tokens=2000, temperature=0.0, timeout=600)
    obj = parse_json(out) or {}
    verdict = str(obj.get("verdict") or "unclear")
    summary = str(obj.get("summary") or "")[:300]
    pr = []
    for p in (obj.get("prior") or []):
        try:
            i = int(p.get("i"))
        except Exception:
            continue
        if not (0 <= i < len(ctx)):
            continue
        c = ctx[i]
        q = str(p.get("quote") or "")
        pr.append({"i": i, "pid": c["pid"], "title": c["title"], "year": c["year"],
                   "relation": str(p.get("relation") or ""), "quote": q[:300],
                   "anchor_ok": bool(nz(q) and nz(q) in nz(c["abstract"])), "why": str(p.get("why") or "")[:120]})
    return {"ok": True, "claim": claim[:500], "verdict": verdict, "summary": summary,
            "prior_art": pr, "n_retrieved": len(items), "search_query": claim[:200],
            "elapsed_ms": int((time.time() - t0) * 1000)}


@app.post("/novelty/check")
def novelty_check(req: NoveltyReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    return _novelty_check_impl(req.claim, req.context, req.top_k)


def _run_anchor_find(claim: str, text: str, top_n: int = 3):
    """给 claim + 原文 → 逐字引文列表（按 anchor_ok 优先）"""
    prompt = ANCHOR_FIND_PROMPT % (top_n, text[:45000], claim[:800])
    out = _llm(prompt, max_tokens=1500, temperature=0.0, timeout=600)
    obj = parse_json(out) or {}
    qs = []
    for p in (obj.get("quotes") or []):
        q = str(p.get("quote") or "")
        if not q:
            continue
        qs.append({"quote": q[:400], "why": str(p.get("why") or "")[:120],
                   "anchor_ok": bool(nz(q) and nz(q) in nz(text))})
    qs.sort(key=lambda x: (not x["anchor_ok"],))
    return qs[:top_n]


@app.post("/anchor/find")
def anchor_find(req: AnchorFindReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    text = req.text[:45000]
    qs = _run_anchor_find(req.claim, text, req.top_n)
    return {"ok": True, "quotes": qs, "n": len(qs),
            "anchor_rate": round(sum(1 for x in qs if x["anchor_ok"]) / max(1, len(qs)), 3),
            "elapsed_ms": int((time.time() - t0) * 1000)}


# ================================================ gap -> hypothesis -> novelty (2026-12-26)
GAP_HYP_PROMPT = """你是科研选题助手。领域：自动化论文评审 / 审稿质量（基于 640 篇审稿质量文献构建的 5×5 地图：任务 × 方法）。

现在给你一个「空白格」：
- 任务：%s
- 方法：%s
- 该格论文数：%s（全图 642 篇）
%s

请提出 %d 条**具体的、可证伪的研究假设 / 想法**，要求：
- 落在该空白格（任务×方法）
- 每条给 claim_zh（一句中文假设）+ claim_en（一句英文 claim，用于查新）
- 具体、可检验，不要泛泛而谈（"研究…"不算）
- 不要重复已有常识

只输出严格 JSON 数组（不要解释）：
[{"id":1,"claim_zh":"...","claim_en":"..."}]"""


class GapHypReq(BaseModel):
    gap: str = Field(..., description="空白格，如 '生成×其他'（任务×方法）；也可是自由文本")
    n: int = Field(5, ge=1, le=10)
    context: str = ""
    check_novelty: bool = True
    review: bool = Field(True, description="每条假设跑「推理审稿」hypothesis/review（E 类口径）")
    top_k: int = Field(8, ge=3, le=12)


@app.post("/gap/hypothesis")
def gap_hypothesis(req: GapHypReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    task, method, cnt_s, info = req.gap, "", "未知", ""
    try:
        mp = json.load(open(os.path.join(ROOT, "lit_map.json"), encoding="utf-8"))
        parts = re.split(r"[×xX*]", req.gap)
        if len(parts) == 2:
            task, method = parts[0].strip(), parts[1].strip()
            to = mp.get("task_order") or []; mo = mp.get("method_order") or []
            if task in to and method in mo:
                ti = to.index(task); mi = mo.index(method)
                cnt_s = str(mp["matrix"][ti][mi])
                same_t = [m for m in mo if mp["matrix"][ti][mo.index(m)] > 0]
                same_m = [t for t in to if mp["matrix"][to.index(t)][mi] > 0]
                info = "- 同任务的其他方法：%s\n- 同方法的其他任务：%s" % ("、".join(same_t) or "无", "、".join(same_m) or "无")
    except Exception:
        pass
    prompt = GAP_HYP_PROMPT % (task, method or "—", cnt_s, info, req.n)
    out = _llm(prompt, max_tokens=3000, temperature=0.7, timeout=300)
    arr = parse_json(out)
    if not isinstance(arr, list):
        arr = []
    hyps = []
    for h in arr[: req.n]:
        if not isinstance(h, dict):
            continue
        hyps.append({"id": len(hyps) + 1, "claim_zh": str(h.get("claim_zh") or "")[:500],
                     "claim_en": str(h.get("claim_en") or "")[:500]})
    if req.check_novelty:
        for h in hyps:
            claim = h.get("claim_en") or h.get("claim_zh")
            try:
                nv = _novelty_check_impl(claim, "proposed hypothesis from gap: " + req.gap, req.top_k)
            except Exception as e:  # noqa: BLE001
                nv = {"verdict": "error", "summary": str(e)[:200], "prior_art": []}
            h["novelty"] = {"verdict": nv.get("verdict"), "summary": nv.get("summary"),
                            "prior_art": nv.get("prior_art"), "n_retrieved": nv.get("n_retrieved")}
    if req.review:
        for h in hyps:
            try:
                h["review"] = _review_hypothesis(h.get("claim_zh") or "", h.get("claim_en") or "", req.gap)
            except Exception as e:  # noqa: BLE001
                h["review"] = {"verdict": "error", "issues": [], "min_test": "", "err": str(e)[:200]}
    return {"ok": True, "gap": req.gap, "count": cnt_s, "n": len(hyps), "hypotheses": hyps,
            "elapsed_ms": int((time.time() - t0) * 1000)}


# ================================================ hypothesis review (2026-12-26 晚)
HYP_REVIEW_PROMPT = """你是严谨的审稿人，负责审查一条「研究假设 / 想法」是否站得住（推理型审稿，E 类口径）。

【领域】自动化论文评审 / 审稿质量
【来自空白格】%s
【假设（中文）】%s
【假设（英文）】%s

请做「推理审稿」，只输出严格 JSON（不要解释）：
{"verdict":"sound|weak|flawed","issues":[{"type":"assumption|overclaim|logic_gap|definition|setting","claim":"≤40字中文问题","why":"≤80字","check":"≤60字要补什么"}],"min_test":"≤80字：验证它的最小实验/数据"}

规则：
- verdict: sound=站得住且可检验；weak=有道理但缺关键论证/操作化；flawed=有硬伤
- issues 最多 3 条，按重要性排序；没有就空数组
- 只报推理 / 可检验性层面的问题（不是文字、不是缺引用）
- min_test 要具体（用什么数据 / 对照 / 指标）
"""


class HypReviewReq(BaseModel):
    claim: str = Field(..., description="假设（中文）")
    claim_en: str = ""
    gap: str = ""


def _review_hypothesis(claim: str, claim_en: str = "", gap: str = "") -> dict:
    prompt = HYP_REVIEW_PROMPT % ((gap or "—")[:200], claim[:800], (claim_en or "—")[:800])
    out = _llm(prompt, max_tokens=1200, temperature=0.0, timeout=300)
    obj = parse_json(out) or {}
    iss = []
    for x in (obj.get("issues") or [])[:3]:
        if isinstance(x, dict):
            iss.append({"type": str(x.get("type") or "")[:30], "claim": str(x.get("claim") or "")[:120],
                        "why": str(x.get("why") or "")[:200], "check": str(x.get("check") or "")[:160]})
    return {"verdict": str(obj.get("verdict") or "unclear")[:20], "issues": iss,
            "min_test": str(obj.get("min_test") or "")[:300],
            "verdict_note": "研究预览：同一模型自审；两轮 revision 5/5 仍 weak → verdict 不宜当优化目标，请看 issues + min_test"}


@app.post("/hypothesis/review")
def hypothesis_review(req: HypReviewReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    r = _review_hypothesis(req.claim, req.claim_en, req.gap)
    return {"ok": True, **r, "elapsed_ms": int((time.time() - t0) * 1000)}


# ================================================ hypothesis revise (2026-12-28)
REVISE_PROMPT = """你是科研选题助手。下面是一条「研究假设」和审稿人对它的推理审稿意见（issues）。
请根据这些意见**修改这条假设**（revision），让它更站得住、更可检验。

【来自空白格】%s
【原假设（中文）】%s
【原假设（英文）】%s

【审稿意见】
%s

请输出严格 JSON（不要解释）：
{"claim_zh":"修订后的中文假设","claim_en":"修订后的英文假设","changes":"≤120字：改了什么 / 哪些没改及原因"}

要求：逐条回应 issue（补操作化定义、机制论证、阈值依据、对照设置）；保持一句可证伪的陈述。
"""


class HypReviseReq(BaseModel):
    claim: str = Field(..., description="原假设（中文）")
    claim_en: str = ""
    gap: str = ""
    issues: List[Any] = Field(default_factory=list, description="review 返回的 issues（dict 或 str 都行）")


def _revise_hypothesis(claim: str, claim_en: str = "", gap: str = "", issues=None) -> dict:
    lines = []
    for it in (issues or [])[:5]:
        if isinstance(it, dict):
            lines.append("- [%s] %s | 为什么: %s | 要补: %s" % (it.get("type", ""), it.get("claim", ""), it.get("why", ""), it.get("check", "")))
        else:
            lines.append("- " + str(it)[:200])
    fb = "\n".join(lines)[:2000] or "（无）"
    prompt = REVISE_PROMPT % ((gap or "—")[:200], claim[:800], (claim_en or "—")[:800], fb)
    out = _llm(prompt, max_tokens=900, temperature=0.0, timeout=300)
    obj = parse_json(out) or {}
    return {"claim_zh": str(obj.get("claim_zh") or claim)[:800],
            "claim_en": str(obj.get("claim_en") or claim_en)[:800],
            "changes": str(obj.get("changes") or "")[:400]}


@app.post("/hypothesis/revise")
def hypothesis_revise(req: HypReviseReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    r = _revise_hypothesis(req.claim, req.claim_en, req.gap, req.issues)
    return {"ok": True, **r, "elapsed_ms": int((time.time() - t0) * 1000)}


# ================================================ gap extract (2026-12-30)
GAP_EXTRACT_PROMPT = """你是文献分析员。下面给一篇论文的标题，以及从全文中摘出的「limitations / future work」相关片段。
请从**作者自己写的** limitations / future work / open questions 里，抽出「研究空白 / 开放问题」候选。

每条给：
- gap_zh: ≤60字中文（这条空白/开放问题是什么）
- quote: 从【片段】中**原样复制**的英文逐字片段（≤200字符）
- kind: "limitation" | "future_work" | "open_question"

【quote 的硬要求】必须与片段逐字一致：
- 不得改写、不得删词、不得调换词序、不得改标点/大小写、不得加省略号；
- 只能从片段里选一小段连续的原文（可以从词的中间开始/结束，但不能拼接不连续的句子）；
- 程序会把 quote 和原文做子串校验；对不上就作废（anchor_ok=false）；
- 如果找不到合适的原句，宁可不写这条。

其它规则：
- 只抽作者自己明确写的（不要你自己推断）；不要抽 "we will release code" 这类；
- 最多 %d 条，按重要性排序；
- 只输出严格 JSON（不要解释）：{"gaps":[{"gap_zh":"...","quote":"...","kind":"..."}]}

【标题】%s

【片段】
%s
"""

_GAP_KW = re.compile(r"(?i)limitation|future work|future direction|open question|open problem")


def _gap_extract_excerpts(text: str, limit: int = 12000) -> str:
    """从全文里摘 limitations / future-work 附近片段（最多 3 段）+ 结尾"""
    chunks = []
    for m in _GAP_KW.finditer(text):
        s = max(0, m.start() - 300)
        e = min(len(text), m.start() + 2500)
        chunks.append(text[s:e])
        if len(chunks) >= 3:
            break
    if not chunks:
        chunks.append(text[-8000:])
    else:
        chunks.append(text[-2500:])
    return "\n\n[…]\n\n".join(chunks)[:limit]


class GapExtractReq(BaseModel):
    text: str = Field(..., description="论文全文（截前 60000 字符）")
    title: str = ""
    max_gaps: int = Field(4, ge=1, le=8)


@app.post("/gap/extract")
def gap_extract(req: GapExtractReq, request: Request, x_api_key: Optional[str] = Header(None), key: Optional[str] = Query(None)):
    _auth(x_api_key, key)
    _rate(request.client.host if request.client else "?")
    t0 = time.time()
    text = req.text[:60000]
    ex = _gap_extract_excerpts(text)
    prompt = GAP_EXTRACT_PROMPT % (req.max_gaps, (req.title or "—")[:200], ex[:12000])
    out = _llm(prompt, max_tokens=1500, temperature=0.0, timeout=300)
    obj = parse_json(out) or {}
    gaps = []
    for g in (obj.get("gaps") or [])[: req.max_gaps]:
        if not isinstance(g, dict):
            continue
        q = str(g.get("quote") or "")
        gaps.append({"gap_zh": str(g.get("gap_zh") or "")[:200], "quote": q[:400],
                     "kind": str(g.get("kind") or "")[:30],
                     "anchor_ok": bool(nz(q) and nz(q) in nz(text))})
    return {"ok": True, "gaps": gaps, "n": len(gaps), "elapsed_ms": int((time.time() - t0) * 1000)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("RESEARCH_API_PORT", "5030")), workers=1)
