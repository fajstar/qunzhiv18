# -*- coding: utf-8 -*-
"""阶段 2 回炉：pairwise 匹配器 —— (候选, 金标) → 是否同一问题？

背景：verifier v1（claim+quote → verdict）AUC≈0.51：因为 verdict=命中金标 ≠ 质量。
真正可学的任务可能是「判定候选与某条金标是否同一问题」（judge 的本地替代）。

数据：E 线 dev 25 篇（ds4-union 556 条）+ holdout 35 篇（ds4-union 782 条），
      每篇：候选 × 该篇全部金标 的全笛卡尔积 → 正例 = match pairs，负例 = 其余。
评估：GroupKFold（按 paper）OOF AUC / PR-AUC；特征 = TF-IDF cos + 词重叠 + 长度 + anchor。
"""
import json
import math
import os
import re
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold

B = r"C:\比赛"
OUT = os.path.join(B, "_验证器数据集", "pairwise_matcher_result.json")


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def nz(s):
    return re.sub(r"\s+", "", s or "").lower()


def toks(s):
    return set(re.findall(r"[a-z0-9]+", (s or "").lower()))


def build():
    sets = [
        ("dev", jload(rf"{B}\_深挖_步14_数据\e_eval.json"),
         jload(rf"{B}\_深挖_步17_数据\e_union_ds4_candidates.json"),
         jload(rf"{B}\_深挖_步17_数据\e_union_ds4_match.json")),
        ("holdout", jload(rf"{B}\_深挖_步18_数据\e18_eval_holdout.json"),
         jload(rf"{B}\_深挖_步18_数据\e18_h_union_ds4_candidates.json"),
         jload(rf"{B}\_深挖_步18_数据\e18_h_union_ds4_match.json")),
    ]
    pairs = []
    for split, ev, uc, mt in sets:
        for rec in ev:
            pid = rec["pid"]
            cs = uc.get(pid) or []
            gs = rec.get("all_gold") or []
            m = set(tuple(x) for x in (mt.get(pid, {}).get("pairs") or []))
            for o, c in enumerate(cs):
                ctext = (c.get("claim") or "") + " " + (c.get("claim_quote") or "")
                for h, g in enumerate(gs):
                    pairs.append({
                        "split": split, "pid": pid, "o": o, "h": h,
                        "y": 1 if (o, h) in m else 0,
                        "c": ctext.strip(), "claim": c.get("claim") or "", "quote": c.get("claim_quote") or "",
                        "g": g, "anchor": 1 if c.get("anchor_claim") else 0,
                        "anchor_premise": 1 if c.get("anchor_premise") else 0,
                    })
    return pairs


def main():
    t0 = time.time()
    pairs = build()
    y = np.array([p["y"] for p in pairs])
    groups = np.array([p["pid"] for p in pairs])
    print("pairs", len(pairs), "pos", int(y.sum()), "neg", int(len(y) - y.sum()),
          "papers", len(set(groups)), flush=True)

    vec = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                          token_pattern=r"[a-zA-Z][a-zA-Z0-9\-]+", max_features=80000)
    corpus = [p["c"] for p in pairs] + [p["g"] for p in pairs]
    vec.fit(corpus)
    Xc = vec.transform([p["c"] for p in pairs])
    Xg = vec.transform([p["g"] for p in pairs])
    cos = np.asarray(Xc.multiply(Xg).sum(axis=1)).ravel()
    Xq = vec.transform([p["quote"] for p in pairs])
    cosq = np.asarray(Xq.multiply(Xg).sum(axis=1)).ravel()

    jac = np.array([len(toks(p["c"]) & toks(p["g"])) / max(1, len(toks(p["c"]) | toks(p["g"]))) for p in pairs])
    lr = np.array([min(len(p["c"]), len(p["g"])) / max(1, max(len(p["c"]), len(p["g"]))) for p in pairs])

    F = np.column_stack([cos, cosq, jac, lr,
                         np.array([p["anchor"] for p in pairs], float),
                         np.array([p["anchor_premise"] for p in pairs], float)])

    print("cos-only AUC %.4f" % roc_auc_score(y, cos), flush=True)
    print("cosq-only AUC %.4f" % roc_auc_score(y, cosq), flush=True)
    print("jac-only AUC %.4f" % roc_auc_score(y, jac), flush=True)

    gkf = GroupKFold(n_splits=5)
    oof = np.zeros(len(pairs))
    for tr, te in gkf.split(F, y, groups):
        clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced")
        clf.fit(F[tr], y[tr])
        oof[te] = clf.predict_proba(F[te])[:, 1]
    auc = roc_auc_score(y, oof)
    ap = average_precision_score(y, oof)
    print("pairwise LR OOF AUC %.4f  PR-AUC %.4f  (%.0fs)" % (auc, ap, time.time() - t0), flush=True)

    # also: per split
    for sp in ["dev", "holdout"]:
        m = np.array([p["split"] == sp for p in pairs])
        print(" ", sp, "n", int(m.sum()), "pos", int(y[m].sum()), "AUC %.4f" % roc_auc_score(y[m], oof[m]), flush=True)
    # baseline: rank by cos only per paper? just report
    # feature coefs
    clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(F, y)
    print("coefs", dict(zip(["cos", "cosq", "jac", "lenratio", "anchor", "anchor_premise"],
                            [round(float(x), 2) for x in clf.coef_[0]])), flush=True)

    res = {"n_pairs": len(pairs), "pos": int(y.sum()), "papers": int(len(set(groups))),
           "auc_cos_only": round(float(roc_auc_score(y, cos)), 4),
           "auc_cosq_only": round(float(roc_auc_score(y, cosq)), 4),
           "auc_jaccard_only": round(float(roc_auc_score(y, jac)), 4),
           "auc_pairwise_lr": round(float(auc), 4), "pr_auc_pairwise_lr": round(float(ap), 4),
           "coefs": dict(zip(["cos", "cosq", "jac", "lenratio", "anchor", "anchor_premise"],
                             [round(float(x), 3) for x in clf.coef_[0]])),
           "elapsed_s": round(time.time() - t0, 1)}
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
