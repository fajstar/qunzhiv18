#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 2：本地 verifier —— (claim, evidence_quote, anchor) → verdict（sklearn）

数据：/home/ubuntu/research_api/verifier/verifier_dataset.csv（11,899 行）
只取 verdict ∈ {0,1} 的行（去掉 FLAWS 的 602 未判 + E holdout 单采样 1,096）
按 paper 分组 5-fold（GroupKFold）→ 每线一个 LogisticRegression(TF-IDF + anchor 数值)
报：OOF AUC / PR-AUC / F1（阈值 0.5 与 best）
验收：CV AUC ≥ 0.75
输出：/home/ubuntu/research_api/verifier/verifier_metrics.json + 报告 md + 模型 joblib
"""
import csv
import json
import os
import re
import time

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from sklearn.model_selection import GroupKFold

D = "/home/ubuntu/research_api/verifier"
CSV = os.path.join(D, "verifier_dataset.csv")
OUT = os.path.join(D, "verifier_metrics.json")
REPORT = os.path.join(D, "VERIFIER_RESULT.md")


def nz(s):
    return re.sub(r"\s+", "", s or "").lower()


def load_rows():
    rows = []
    with open(CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["verdict"] not in ("0", "1"):
                continue
            rows.append(r)
    return rows


def dedupe(rows):
    seen = set()
    out = []
    conflicts = 0
    lab = {}
    for r in rows:
        k = (r["line"], r["paper_id"], nz(r["evidence_quote"])[:200], nz(r["claim"])[:200])
        if k in lab and lab[k] != r["verdict"]:
            conflicts += 1
        lab.setdefault(k, r["verdict"])
    for r in rows:
        k = (r["line"], r["paper_id"], nz(r["evidence_quote"])[:200], nz(r["claim"])[:200])
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out, conflicts


def featurize(train_txt, test_txt, train_num, test_num):
    vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, max_features=60000,
                          sublinear_tf=True, token_pattern=r"[a-zA-Z][a-zA-Z0-9\-]+")
    Xtr = vec.fit_transform(train_txt)
    Xte = vec.transform(test_txt)
    return hstack([Xtr, csr_matrix(train_num)]), hstack([Xte, csr_matrix(test_num)])


def num_feats(rows):
    out = []
    for r in rows:
        a = r.get("anchor_ok", "")
        p = r.get("anchor_premise_ok", "")
        out.append([1.0 if a == "1" else 0.0, 1.0 if a == "0" else 0.0,
                    1.0 if p == "1" else 0.0, 1.0 if p == "0" else 0.0])
    return out


def eval_line(rows, C=4.0):
    groups = np.array([r["paper_id"] for r in rows])
    y = np.array([1 if r["verdict"] == "1" else 0 for r in rows])
    texts = [(r["claim"] or "") + " || " + (r["evidence_quote"] or "") for r in rows]
    nums = num_feats(rows)
    n_splits = min(5, len(set(groups)))
    gkf = GroupKFold(n_splits=n_splits)
    oof = np.zeros(len(rows))
    for tr, te in gkf.split(np.zeros(len(rows)), y, groups):
        Xtr, Xte = featurize([texts[i] for i in tr], [texts[i] for i in te],
                             [nums[i] for i in tr], [nums[i] for i in te])
        clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced")
        clf.fit(Xtr, y[tr])
        oof[te] = clf.predict_proba(Xte)[:, 1]
    auc = roc_auc_score(y, oof) if len(set(y)) > 1 else float("nan")
    ap = average_precision_score(y, oof) if len(set(y)) > 1 else float("nan")
    f1_05 = f1_score(y, (oof >= 0.5).astype(int), zero_division=0)
    best_f1, best_th = 0.0, 0.5
    for th in np.linspace(0.05, 0.95, 19):
        f = f1_score(y, (oof >= th).astype(int), zero_division=0)
        if f > best_f1:
            best_f1, best_th = f, th
    return {"n": int(len(rows)), "pos": int(y.sum()), "neg": int(len(y) - y.sum()),
            "auc": round(float(auc), 4), "pr_auc": round(float(ap), 4),
            "f1@0.5": round(float(f1_05), 4), "best_f1": round(float(best_f1), 4), "best_th": round(float(best_th), 2),
            "base_rate": round(float(y.mean()), 3), "n_groups": int(len(set(groups)))}


def main():
    t0 = time.time()
    rows = load_rows()
    ded, conflicts = dedupe(rows)
    print("rows", len(rows), "dedup", len(ded), "conflicts", conflicts, flush=True)

    res = {"rows_raw": len(rows), "rows_dedup": len(ded), "conflict_dup_labels": conflicts, "by_line": {}}
    for line in ["E", "AblationBench", "PaperAudit"]:
        sub = [r for r in ded if r["line"] == line]
        m = eval_line(sub)
        res["by_line"][line] = m
        print("==", line, m, flush=True)

    # overall (pooled) with line one-hot? simple: compute micro by pooling oof is complex; skip.
    aucs = [v["auc"] for v in res["by_line"].values() if v["auc"] == v["auc"]]
    res["mean_auc"] = round(float(np.mean(aucs)), 4) if aucs else None
    res["min_auc"] = round(float(np.min(aucs)), 4) if aucs else None
    res["pass_0.75"] = bool(aucs and min(aucs) >= 0.75)
    res["elapsed_s"] = round(time.time() - t0, 1)

    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    lines = ["# 本地 verifier v1 结果（阶段 2）", "",
             "数据：`verifier/verifier_dataset.csv`（去重后 %d 行；原 %d）。按 paper 分组 5-fold GroupKFold。" %
             (len(ded), len(rows)), "",
             "| line | n | pos | AUC | PR-AUC | F1@0.5 | best F1 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for k, v in res["by_line"].items():
        lines.append("| %s | %d | %d | **%.4f** | %.4f | %.4f | %.4f @%.2f |" %
                     (k, v["n"], v["pos"], v["auc"], v["pr_auc"], v["f1@0.5"], v["best_f1"], v["best_th"]))
    lines += ["", "- mean AUC **%.4f**；min AUC %.4f；**pass(≥0.75)：%s**" % (res["mean_auc"], res["min_auc"], res["pass_0.75"]),
              "- 冲突重复标签：%d（同 claim/quote 在不同 generator 下 verdict 不同 → 去重保留首个）" % conflicts,
              "- 用时 %.1fs" % res["elapsed_s"]]
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("PASS", res["pass_0.75"], "elapsed", res["elapsed_s"], flush=True)


if __name__ == "__main__":
    main()
