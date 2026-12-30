#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mcp_research.py · 群智研究工具 MCP server（stdio）

让别人的 AI 工作流（Claude Desktop / Cursor / DSH / 自研 agent）直接调用群智 2026-12 的研究工具。
协议：MCP over stdio（JSON-RPC 2.0，一行一条消息）。
全部转调本地 HTTP API：http://127.0.0.1:5030 （或 https://qunzhi.team/research）

配置示例：
{
  "mcpServers": {
    "qunzhi-research": {
      "command": "/home/ubuntu/qunzhi/venv/bin/python",
      "args": ["/home/ubuntu/research_api/mcp_research.py"],
      "env": {"QUNZHI_RESEARCH_BASE": "http://127.0.0.1:5030", "QUNZHI_RESEARCH_KEY": "qunzhi2026"}
    }
  }
}
"""
import json
import os
import sys
import urllib.parse
import urllib.request

BASE = os.environ.get("QUNZHI_RESEARCH_BASE", "http://127.0.0.1:5030").rstrip("/")
KEY = os.environ.get("QUNZHI_RESEARCH_KEY", "qunzhi2026")

TOOLS = [
    {"name": "qunzhi_anchor_verify",
     "description": "逐字锚定核验：给原文 + 引文列表，判断每条引文是否逐字出现在原文里（空白无关）。确定性、不花 LLM。",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string", "description": "原文（论文全文/段落）"},
         "quotes": {"type": "array", "items": {"type": "string"}, "description": "要核验的引文列表"}},
         "required": ["text", "quotes"]}},
    {"name": "qunzhi_e_review",
     "description": "推理型（E 类）审查：找假设/逻辑跳跃/过度断言/定义/设置 类问题，每条带 claim_quote（逐字）+ premise_quote + why + check。研究预览（holdout E 覆盖 16.9%）。",
     "inputSchema": {"type": "object", "properties": {
         "title": {"type": "string"}, "fulltext": {"type": "string", "description": "论文全文（截前 45000 字符）"},
         "max_issues": {"type": "integer", "default": 8},
         "auto_anchor": {"type": "boolean", "default": False, "description": "对 anchor_claim=False 的 issue 用 anchor_find 自动找逐字引文"}},
         "required": ["fulltext"]}},
    {"name": "qunzhi_ablation_plan",
     "description": "缺消融建议（AblationBench 官方 planner prompt）：给论文全文+摘要，输出 ≤k 条应补的消融（name/ablated_part/action/replacement）。",
     "inputSchema": {"type": "object", "properties": {
         "title": {"type": "string"}, "abstract": {"type": "string"},
         "fulltext": {"type": "string"}, "num_ablations": {"type": "integer", "default": 5}},
         "required": ["fulltext"]}},
    {"name": "qunzhi_error_detect",
     "description": "论文错误检测（PaperAudit 8 类 prompt）：给一段文本 → JSON 数组 {error_location,error_type,error_explanation}。",
     "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}},
    {"name": "qunzhi_flaws_identify",
     "description": "FLAWS 找错+定位（官方 identification prompt）：给 LaTeX/全文 → ≤10 条 :error_text: 摘录。",
     "inputSchema": {"type": "object", "properties": {"fulltext": {"type": "string"}}, "required": ["fulltext"]}},
    {"name": "qunzhi_classify_issue",
     "description": "审稿批评 9 类分类（IAA codebook）：T1/T2/A/B/C/D/E/J/O。给一组审稿意见条目 → 每条一个 code。",
     "inputSchema": {"type": "object", "properties": {
         "issues": {"type": "array", "items": {"type": "string"}}}, "required": ["issues"]}},
    {"name": "qunzhi_lit_classify",
     "description": "文献 task×method 5 类分类（TF-IDF+LogReg 本地模型）：给标题+摘要 → task5/method5 + 概率。",
     "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "abstract": {"type": "string"}}}},
    {"name": "qunzhi_lit_map",
     "description": "审稿质量文献 5×5 地图（642 篇）：task×method 计数、空白格、软计数。",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "qunzhi_novelty_check",
     "description": "新颖性查重：claim/idea → 908k 论文库检索 prior art → 判 already_done / recombination / novel + 逐字 quote + anchor_ok。",
     "inputSchema": {"type": "object", "properties": {
         "claim": {"type": "string", "description": "候选主张/想法"},
         "context": {"type": "string", "description": "可选上下文（标题/领域）"},
         "top_k": {"type": "integer", "default": 8}},
         "required": ["claim"]}},
    {"name": "qunzhi_anchor_find",
     "description": "找引文：claim + 原文 → 逐字引文（≤top_n 条）+ anchor_ok 校验。",
     "inputSchema": {"type": "object", "properties": {
         "claim": {"type": "string"}, "text": {"type": "string"},
         "top_n": {"type": "integer", "default": 3}},
         "required": ["claim", "text"]}},
    {"name": "qunzhi_gap_hypothesis",
     "description": "空白→假设→审→查新：给空白格（如 生成×其他）→ n 条可证伪假设（claim_zh/claim_en）+ 每条 novelty verdict + review（推理审稿）。",
     "inputSchema": {"type": "object", "properties": {
         "gap": {"type": "string", "description": "如 生成×其他"},
         "n": {"type": "integer", "default": 5},
         "check_novelty": {"type": "boolean", "default": True},
         "review": {"type": "boolean", "default": True}},
         "required": ["gap"]}},
    {"name": "qunzhi_hypothesis_review",
     "description": "假设推理审稿：给一条假设 → verdict(sound/weak/flawed) + ≤3 条 issues + min_test（最小实验）。",
     "inputSchema": {"type": "object", "properties": {
         "claim": {"type": "string"}, "claim_en": {"type": "string"},
         "gap": {"type": "string"}},
         "required": ["claim"]}},
    {"name": "qunzhi_hypothesis_revise",
     "description": "假设修订：给假设 + 审稿 issues → 修订版 claim_zh/claim_en + changes。",
     "inputSchema": {"type": "object", "properties": {
         "claim": {"type": "string"}, "claim_en": {"type": "string"},
         "gap": {"type": "string"}, "issues": {"type": "array", "items": {"type": "object"}}},
         "required": ["claim"]}},
    {"name": "qunzhi_gap_extract",
     "description": "从论文全文的 limitations / future work 抽「作者自述 gap」：gap_zh + 逐字 quote + kind + anchor_ok。",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string", "description": "论文全文"},
         "title": {"type": "string"}, "max_gaps": {"type": "integer", "default": 4}},
         "required": ["text"]}},
]


def http_json(path: str, data: dict | None = None, timeout: int = 600) -> dict:
    url = BASE + path
    sep = "&" if "?" in url else "?"
    url = url + sep + "key=" + urllib.parse.quote(KEY)
    body = None
    headers = {"Accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _txt(d) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(d, ensure_ascii=False)[:14000]}]}


def call_tool(name: str, args: dict) -> dict:
    if name == "qunzhi_anchor_verify":
        d = http_json("/anchor/verify", {"text": str(args.get("text", "")), "quotes": args.get("quotes") or []}, timeout=120)
        return _txt(d)
    if name == "qunzhi_e_review":
        d = http_json("/e_review", {"title": args.get("title", ""), "fulltext": str(args.get("fulltext", "")),
                                    "max_issues": int(args.get("max_issues") or 8),
                                    "auto_anchor": bool(args.get("auto_anchor") or False)}, timeout=900)
        return _txt(d)
    if name == "qunzhi_ablation_plan":
        d = http_json("/ablation/plan", {"title": args.get("title", ""), "abstract": args.get("abstract", ""),
                                         "fulltext": str(args.get("fulltext", "")),
                                         "num_ablations": int(args.get("num_ablations") or 5)}, timeout=900)
        return _txt(d)
    if name == "qunzhi_error_detect":
        d = http_json("/errors/detect", {"title": args.get("title", ""), "text": str(args.get("text", ""))}, timeout=900)
        return _txt(d)
    if name == "qunzhi_flaws_identify":
        d = http_json("/flaws/identify", {"fulltext": str(args.get("fulltext", ""))}, timeout=900)
        return _txt(d)
    if name == "qunzhi_classify_issue":
        d = http_json("/classify/issue", {"issues": args.get("issues") or []}, timeout=600)
        return _txt(d)
    if name == "qunzhi_lit_classify":
        d = http_json("/lit/classify", {"title": args.get("title", ""), "abstract": args.get("abstract", "")}, timeout=120)
        return _txt(d)
    if name == "qunzhi_lit_map":
        d = http_json("/lit/map", None, timeout=120)
        return _txt(d)
    if name == "qunzhi_novelty_check":
        d = http_json("/novelty/check", {"claim": str(args.get("claim", "")),
                                         "context": args.get("context", ""),
                                         "top_k": int(args.get("top_k") or 8)}, timeout=900)
        return _txt(d)
    if name == "qunzhi_anchor_find":
        d = http_json("/anchor/find", {"claim": str(args.get("claim", "")),
                                       "text": str(args.get("text", "")),
                                       "top_n": int(args.get("top_n") or 3)}, timeout=900)
        return _txt(d)
    if name == "qunzhi_gap_hypothesis":
        d = http_json("/gap/hypothesis", {"gap": str(args.get("gap", "")),
                                          "n": int(args.get("n") or 5),
                                          "check_novelty": bool(args.get("check_novelty", True)),
                                          "review": bool(args.get("review", True))}, timeout=1800)
        return _txt(d)
    if name == "qunzhi_hypothesis_review":
        d = http_json("/hypothesis/review", {"claim": str(args.get("claim", "")),
                                             "claim_en": str(args.get("claim_en", "")),
                                             "gap": str(args.get("gap", ""))}, timeout=600)
        return _txt(d)
    if name == "qunzhi_hypothesis_revise":
        d = http_json("/hypothesis/revise", {"claim": str(args.get("claim", "")),
                                             "claim_en": str(args.get("claim_en", "")),
                                             "gap": str(args.get("gap", "")),
                                             "issues": args.get("issues") or []}, timeout=600)
        return _txt(d)
    if name == "qunzhi_gap_extract":
        d = http_json("/gap/extract", {"text": str(args.get("text", "")),
                                       "title": str(args.get("title", "")),
                                       "max_gaps": int(args.get("max_gaps") or 4)}, timeout=900)
        return _txt(d)
    raise ValueError(f"unknown tool: {name}")


def handle(msg: dict):
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
            "serverInfo": {"name": "qunzhi-research", "version": "1.0.0"}}}
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            return {"jsonrpc": "2.0", "id": mid, "result": call_tool(params.get("name", ""), params.get("arguments") or {})}
        except Exception as e:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"content": [{"type": "text", "text": f"错误：{type(e).__name__}: {e}"}], "isError": True}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        out = handle(msg)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
