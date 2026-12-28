# -*- coding: utf-8 -*-
"""12-28 workshop 第二轮：再 revise 一次 → 再 review，看 verdict 会不会变 sound（带限速+逐条落盘）"""
import json
import time
import urllib.error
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
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                print("429, sleep 35", flush=True)
                time.sleep(35)
                continue
            raise
    raise RuntimeError("too many retries")


PATH = r"C:\比赛\_revision_20261228_data.json"
d = json.load(open(PATH, encoding="utf-8"))
gap = d.get("gap", "生成×其他")
rows = d["rows"]

for r in rows:
    if r.get("round2"):
        continue
    cur = r["revised"]
    cur_issues = r["after"].get("issues") or []
    rev = call("/hypothesis/revise", {"claim": cur["claim_zh"], "claim_en": cur["claim_en"],
                                      "gap": gap, "issues": cur_issues})
    time.sleep(6)
    rv2 = call("/hypothesis/review", {"claim": rev["claim_zh"], "claim_en": rev["claim_en"], "gap": gap})
    r["round2"] = {"revised": rev, "after": {"review_verdict": rv2.get("verdict"), "issues": rv2.get("issues"),
                                              "min_test": rv2.get("min_test")}}
    json.dump(d, open(PATH, "w", encoding="utf-8"), ensure_ascii=False)
    print("#%d  round1 %s -> round2 %s" % (r["id"], r["after"].get("review_verdict"), rv2.get("verdict")), flush=True)
    time.sleep(10)

print("saved; round2 done:", sum(1 for r in rows if r.get("round2")), "/", len(rows))
