#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-30 空白来源 2 实验：从 640 篇审稿质量文献中有全文的 419 篇里抽 30 篇,
   /gap/extract 抽「作者自述 limitations / future work」→ gap 候选（带逐字 quote）
"""
import json
import os
import random
import sqlite3
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT = "/home/ubuntu/research_api/overnight/gap_extract_20261230.json"
API = "http://127.0.0.1:5030"
KEY = "qunzhi2026"
N = 30

raw = json.load(open("/home/ubuntu/qunzhi/app/exp/lit/review_pool_raw.json", encoding="utf-8"))
exp = json.load(open("/home/ubuntu/qunzhi/app/exp/lit/review_pool_expand.json", encoding="utf-8"))
lk = {}
lk.update(json.load(open("/home/ubuntu/qunzhi/app/exp/lit/llm_labels_pool_v2.json", encoding="utf-8")))
lk.update(json.load(open("/home/ubuntu/qunzhi/app/exp/lit/llm_labels_pool_v3.json", encoding="utf-8")))
title = {}
for x in raw + exp:
    title.setdefault(x["pid"], x.get("title") or "")
rel = [p for p, v in lk.items() if v.get("task5") != "其他"]

con = sqlite3.connect("/home/ubuntu/paperlib/db/paperlib.sqlite")
ft = {}
for p in rel:
    r = con.execute("select z from fulltext_z where pid=?", (p,)).fetchone()
    if r and r[0]:
        ft[p] = r[0]
print("related", len(rel), "with fulltext", len(ft), flush=True)

random.seed(20261230)
sample = random.sample(sorted(ft), N)


def call(path, data, timeout=600):
    url = API + path + "?key=" + KEY
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def do(pid):
    try:
        t = zlib.decompress(ft[pid]).decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        return pid, {"err": "decompress: %s" % e}
    try:
        d = call("/gap/extract", {"text": t[:60000], "title": title.get(pid, ""), "max_gaps": 4})
    except Exception as e:  # noqa: BLE001
        return pid, {"err": str(e)[:200]}
    d["pid"] = pid
    d["title"] = title.get(pid, "")
    d["text_len"] = len(t)
    return pid, d


if os.path.exists(OUT):
    res = json.load(open(OUT, encoding="utf-8"))
else:
    res = {"sample": sample, "items": {}}
res.setdefault("items", {})
res["n_sample"] = len(sample)

t0 = time.time()
todo = [p for p in sample if p not in res["items"] or "err" in res["items"][p]]
print("todo", len(todo), flush=True)
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = [ex.submit(do, p) for p in todo]
    for f in as_completed(futs):
        pid, r = f.result()
        res["items"][pid] = r
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("done %.0fs" % (time.time() - t0), flush=True)

from collections import Counter
n = len(res["items"])
ng = sum(len((v.get("gaps") or [])) for v in res["items"].values() if "err" not in v)
anc = sum(1 for v in res["items"].values() for g in (v.get("gaps") or []) if g.get("anchor_ok"))
print("papers", n, "gaps", ng, "anchor", anc, flush=True)
print(Counter(g.get("kind") for v in res["items"].values() for g in (v.get("gaps") or [])).most_common(), flush=True)
