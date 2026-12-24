#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""训练并保存文献分类模型（TF-IDF + LogReg(task/method)）→ /home/ubuntu/research_api/lit_model.joblib
   同时生成 lit_map.json（642 篇审稿相关的 5×5 地图 / 空白 / 软计数）
"""
import json
import os
from collections import Counter

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

LIT = "/home/ubuntu/qunzhi/app/exp/lit"
OUT = "/home/ubuntu/research_api"
os.makedirs(OUT, exist_ok=True)

raw = json.load(open(LIT + "/review_pool_raw.json", encoding="utf-8"))
exp = json.load(open(LIT + "/review_pool_expand.json", encoding="utf-8"))
lab = {}
lab.update(json.load(open(LIT + "/llm_labels_pool_v2.json", encoding="utf-8")))
lab.update(json.load(open(LIT + "/llm_labels_pool_v3.json", encoding="utf-8")))

docs = {}
for x in raw + exp:
    if x["pid"] not in docs:
        docs[x["pid"]] = ((x.get("title") or "") + " " + (x.get("abstract") or "")[:900]).strip()
pids = list(docs)
vec = TfidfVectorizer(lowercase=True, token_pattern=r"[a-z][a-z\-]{2,}", max_df=0.6, sublinear_tf=True)
X = vec.fit_transform([docs[p] for p in pids])
print("X", X.shape, "labeled", len(lab))

seed_pids = [p for p in pids if p in lab]
si = [pids.index(p) for p in seed_pids]
Xs = X[si]
yt = np.array([lab[p]["task5"] for p in seed_pids])
ym = np.array([lab[p]["method5"] for p in seed_pids])

ct = LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced").fit(Xs, yt)
cm = LogisticRegression(C=4.0, max_iter=3000, class_weight="balanced").fit(Xs, ym)
joblib.dump({"vec": vec, "task": ct, "method": cm}, OUT + "/lit_model.joblib")
print("saved lit_model.joblib")

# ---- map from the saved final model probabilities (lit_final_model.json)
mf = json.load(open(LIT + "/lit_final_model.json", encoding="utf-8"))
fp = mf["pids"]; pct = mf["task_classes"]; pcm = mf["method_classes"]
pt = np.array(mf["p_task"]); pm = np.array(mf["p_method"])
argt = np.array([pct[i] for i in np.argmax(pt, axis=1)])
argm = np.array([pcm[i] for i in np.argmax(pm, axis=1)])
rel = np.where(argt != "其他")[0]
tasks = ["生成", "分析", "决策", "资源"]; meths = ["LLM", "数据实证", "系统分析", "综述", "其他"]
mat = Counter(zip(argt[rel], argm[rel]))

matrix = [[int(mat.get((t, m), 0)) for m in meths] for t in tasks]
row_sum = [sum(r) for r in matrix]; col_sum = [sum(matrix[i][j] for i in range(len(tasks))) for j in range(len(meths))]
ti = {c: i for i, c in enumerate(pct)}; mi = {c: i for i, c in enumerate(pcm)}

soft_task = {t: round(float(pt[rel, ti[t]].sum()), 1) for t in tasks}
soft_method = {m: round(float(pm[rel, mi[m]].sum()), 1) for m in meths}

gaps = []
for i, t in enumerate(tasks):
    for j, m in enumerate(meths):
        if matrix[i][j] == 0:
            gaps.append({"task": t, "method": m, "count": 0})
        elif matrix[i][j] <= 4:
            gaps.append({"task": t, "method": m, "count": matrix[i][j], "sparse": True})

out = {"n_review_related": int(len(rel)), "n_corpus": len(pids), "n_labeled": len(lab),
       "task_order": tasks, "method_order": meths,
       "matrix": matrix, "row_sum": row_sum, "col_sum": col_sum, "total": int(len(rel)),
       "gaps": gaps, "soft_task": soft_task, "soft_method": soft_method,
       "note": "642 = argmax task5≠其他（其中 640 是 LLM 标签种子）。来源：4,716 条 LLM 标签训练的 5 类 LogReg(C=4,balanced)+CalibratedClassifierCV。",
       "source": "qunzhi research / 文献分析 2026-12-23"}
json.dump(out, open(OUT + "/lit_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved lit_map.json", out["n_review_related"], "total", out["total"])
print("matrix", matrix)
