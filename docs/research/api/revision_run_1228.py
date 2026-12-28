# -*- coding: utf-8 -*-
"""12-28 revision 实验：weak issues → revise → 再 review（+ 再查新）"""
import json
import time
import urllib.request

BASE = "https://qunzhi.team:8443/research"
KEY = "qunzhi2026"


def call(path, data=None, timeout=900):
    url = BASE + path + ("&" if "?" in path else "?") + "key=" + KEY
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode()), round(time.time() - t0, 1)


d = json.load(open(r"C:\比赛\_demo_20261227_data.json", encoding="utf-8"))
gap = d.get("gap", "生成×其他")
hs = d["hypotheses"]

out = {"gap": gap, "n": len(hs), "rows": []}
t0 = time.time()
for h in hs:
    rv = h.get("review") or {}
    rev, t1 = call("/hypothesis/revise", {"claim": h["claim_zh"], "claim_en": h["claim_en"],
                                          "gap": gap, "issues": rv.get("issues") or []})
    rv2, t2 = call("/hypothesis/review", {"claim": rev["claim_zh"], "claim_en": rev["claim_en"], "gap": gap})
    nv2, t3 = call("/novelty/check", {"claim": rev["claim_en"] or rev["claim_zh"],
                                      "context": "revised hypothesis from gap: " + gap, "top_k": 8})
    row = {"id": h["id"], "before": {"claim_zh": h["claim_zh"], "claim_en": h["claim_en"],
                                     "review_verdict": rv.get("verdict"), "issues": rv.get("issues"),
                                     "min_test": rv.get("min_test")},
           "revised": {"claim_zh": rev["claim_zh"], "claim_en": rev["claim_en"], "changes": rev.get("changes")},
           "after": {"review_verdict": rv2.get("verdict"), "issues": rv2.get("issues"), "min_test": rv2.get("min_test")},
           "novelty_before": (h.get("novelty") or {}).get("verdict"),
           "novelty_after": nv2.get("verdict")}
    out["rows"].append(row)
    print("#%d  %s -> %s | novelty %s -> %s | changes: %s" % (
        h["id"], rv.get("verdict"), rv2.get("verdict"), row["novelty_before"], nv2.get("verdict"),
        (rev.get("changes") or "")[:80]), flush=True)

out["elapsed"] = round(time.time() - t0, 1)
json.dump(out, open(r"C:\比赛\_revision_20261228_data.json", "w", encoding="utf-8"), ensure_ascii=False)
print("done", out["elapsed"], "s")
