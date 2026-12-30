# -*- coding: utf-8 -*-
"""2026-12-30：把 gap_extract 抽到的「作者自述 gap」接进 gap_hypothesis（来源 2 → 假设）"""
import json
import time
import urllib.request

BASE = "https://qunzhi.team:8443/research"
KEY = "qunzhi2026"


def call(path, data=None, timeout=1200):
    url = BASE + path + ("&" if "?" in path else "?") + "key=" + KEY
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode()), round(time.time() - t0, 1)


gap = "作者自述 limitation（来自论文 ax_2610.01471）：评审能力与模型身份混杂，上下文与模型独立性的交互无法识别，需因子设计。请针对这个空白提出可证伪的假设。"
d, t = call("/gap/hypothesis", {"gap": gap, "n": 2}, timeout=1200)
print("gap_hypothesis(free-text gap) n", d.get("n"), "t", t)
for h in d.get("hypotheses", []):
    nv = h.get("novelty") or {}
    rv = h.get("review") or {}
    print("-", h["id"], nv.get("verdict"), "|", rv.get("verdict"), "|", h["claim_zh"][:90])
json.dump({"elapsed": t, **d}, open(r"C:\比赛\_gap_extract_bridge_20261230.json", "w", encoding="utf-8"), ensure_ascii=False)
