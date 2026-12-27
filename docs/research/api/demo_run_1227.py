# -*- coding: utf-8 -*-
"""12-27 demo：1 个空白格 × 5 条 —— gap → 假设 → 审 → 查新 全链"""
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


if __name__ == "__main__":
    d, t = call("/gap/hypothesis", {"gap": "生成×其他", "n": 5}, timeout=1200)
    print("gap_hypothesis n", d.get("n"), "t", t, "count", d.get("count"))
    for h in d.get("hypotheses", []):
        nv = h.get("novelty") or {}
        rv = h.get("review") or {}
        print("-", h["id"], nv.get("verdict"), "|", rv.get("verdict"), "|", h["claim_zh"][:70])
    json.dump({"elapsed": t, **d}, open(r"C:\比赛\_demo_20261227_data.json", "w", encoding="utf-8"), ensure_ascii=False)
