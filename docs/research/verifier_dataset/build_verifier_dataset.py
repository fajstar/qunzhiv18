# -*- coding: utf-8 -*-
"""把 18 步散落的 candidates / matches / verdicts 统一成一张「验证器数据集」表。

输出：C:\\比赛\\_验证器数据集\\verifier_dataset.csv / .jsonl
列：id, line, step, split, paper_id, paper_title, item_type,
    claim, evidence_quote, anchor_ok, premise_quote, anchor_premise_ok,
    verdict, verdict_basis, gold_text, gold_is_e, generator, meta
verdict: 1 = 命中/匹配/判对；0 = 未命中；空 = 未判
"""
import csv
import json
import os
import re
from collections import Counter

BASE = r"C:\比赛"
OUT = os.path.join(BASE, "_验证器数据集")
os.makedirs(OUT, exist_ok=True)


def jload(rel):
    return json.load(open(os.path.join(BASE, rel), encoding="utf-8"))


def nz(s):
    return re.sub(r"\s+", "", s or "").lower()


# ---------------- E-line gold (dev 25 + holdout 35)
dev_ev = {r["pid"]: r for r in jload(r"_深挖_步14_数据\e_eval.json")}
hold_ev = {r["pid"]: r for r in jload(r"_深挖_步18_数据\e18_eval_holdout.json")}

# ---------------- E-line sources: (step, split, generator, cands_path, match_path, kind)
E_SRC = [
    ("14", "dev", "deepseek-v1-t0", r"_深挖_步14_数据\e_state_e2.json", r"_深挖_步14_数据\e_match_e3.json", "state"),
    ("14b", "dev", "qwen-v1", r"_深挖_步14b_数据\e_state_e_qwen.json", r"_深挖_步14b_数据\e_match_qwen.json", "state"),
    ("15", "dev", "v18-baseline", r"_深挖_步15_数据\e_baseline_candidates.json", r"_深挖_步15_数据\e_baseline_match.json", "list"),
    ("15", "dev", "union-ds+qwen", r"_深挖_步15_数据\e_union_candidates.json", r"_深挖_步15_数据\e_union_match.json", "list"),
    ("16", "dev", "deepseek-v2", r"_深挖_步16_数据\e_state_e_v2_ds.json", r"_深挖_步16_数据\e_v2ds_match.json", "state"),
    ("17", "dev", "deepseek-v1-t0.7", r"_深挖_步17_数据\e_state_v1k2.json", r"_深挖_步17_数据\e_v1k2_match.json", "state"),
    ("17", "dev", "deepseek-v1-t1.0", r"_深挖_步17_数据\e_state_v1k3.json", r"_深挖_步17_数据\e_v1k3_match.json", "state"),
    ("17", "dev", "deepseek-v3gap", r"_深挖_步17_数据\e_state_v3gap.json", r"_深挖_步17_数据\e_v3gap_match.json", "state"),
    ("17", "dev", "ds3-union", r"_深挖_步17_数据\e_union_ds3_candidates.json", r"_深挖_步17_数据\e_union_ds3_match.json", "list"),
    ("17", "dev", "ds4-union", r"_深挖_步17_数据\e_union_ds4_candidates.json", r"_深挖_步17_数据\e_union_ds4_match.json", "list"),
    ("18", "holdout", "deepseek-v1-t0", r"_深挖_步18_数据\e18_h_state_v1_t0.json", None, "state"),
    ("18", "holdout", "deepseek-v1-t0.7", r"_深挖_步18_数据\e18_h_state_v1_t07.json", None, "state"),
    ("18", "holdout", "deepseek-v1-t1.0", r"_深挖_步18_数据\e18_h_state_v1_t10.json", None, "state"),
    ("18", "holdout", "deepseek-v3gap", r"_深挖_步18_数据\e18_h_state_v3gap.json", None, "state"),
    ("18", "holdout", "ds4-union", r"_深挖_步18_数据\e18_h_union_ds4_candidates.json", r"_深挖_步18_数据\e18_h_union_ds4_match.json", "list"),
]

rows = []
warn = []


def add(line, **kw):
    rows.append(dict(line=line, **kw))


for step, split, gen, cp, mp, kind in E_SRC:
    cs_all = jload(cp)
    if kind == "state":
        cs_all = {p: (v.get("cands") or []) for p, v in cs_all.items()}
    mt = jload(mp) if mp else {}
    ev = dev_ev if split == "dev" else hold_ev
    for pid, cs in cs_all.items():
        rec = ev.get(pid)
        if rec is None:
            warn.append("no ev for %s %s" % (step, pid))
            continue
        allg = rec.get("all_gold") or []
        eg = rec.get("e_gold") or []
        eg_n = set(nz(x) for x in eg)
        pairs = (mt.get(pid) or {}).get("pairs") or [] if mp else []
        o2h = {}
        for o, h in pairs:
            o2h.setdefault(int(o), int(h))
        for i, c in enumerate(cs):
            h = o2h.get(i)
            if mp is None:
                verdict = ""
            else:
                verdict = "1" if h is not None else "0"
            gold_text = allg[h] if (h is not None and 0 <= h < len(allg)) else ""
            is_e = ""
            if h is not None and 0 <= h < len(allg):
                is_e = "1" if nz(allg[h]) in eg_n else "0"
            aq = c.get("claim_quote") or ""
            pq = c.get("premise_quote") or ""
            a_ok = "1" if nz(aq) and nz(aq) in nz(rec.get("fulltext") or "") else "0"
            p_ok = "1" if nz(pq) and nz(pq) in nz(rec.get("fulltext") or "") else "0"
            extra = {k: c.get(k) for k in ("why", "check", "gap", "src", "anchor_claim", "anchor_premise") if c.get(k) not in (None, "", [])}
            add("E", step=step, split=split, paper_id=pid, paper_title=rec.get("title", ""),
                item_type=c.get("type", ""), claim=c.get("claim", ""), evidence_quote=aq,
                anchor_ok=a_ok, premise_quote=pq, anchor_premise_ok=p_ok,
                verdict=verdict, verdict_basis=("gold_match:deepseek" if mp else ""),
                gold_text=gold_text, gold_is_e=is_e, generator=gen,
                meta=json.dumps(extra, ensure_ascii=False))
    print("E", step, split, gen, sum(len(v) for v in cs_all.values()), "rows so far", len(rows))

# ---------------- AblationBench
ab_meta = {r["name"]: r for r in jload(r"_深挖_步9_数据\rab_cloud_meta300.json")}
ab_meta40 = {r["name"]: r for r in jload(r"_深挖_步8_数据\rab_cloud_meta40.json")}
AB_SRC = [
    ("7", "test40", "deepseek-planner", r"_深挖_步7_数据\rab_cloud_state40.json", "state"),
    ("8", "test40", "glm-planner", r"_深挖_步8_数据\rab_state_glm.json", "state"),
    ("8", "test40", "qwen-planner", r"_深挖_步8_数据\rab_state_qwen.json", "state"),
    ("9", "test300", "qwen-planner", r"_深挖_步9_数据\cloud_state_qwen300.json", "state"),
    ("12", "test40", "union-top5", r"_深挖_步12_数据\cloud_state_rerank.json", "rerank"),
    ("13", "test300", "union-top5", r"_深挖_步13_数据\cloud_state_rerank300.json", "rerank"),
]

for step, split, gen, path, kind in AB_SRC:
    d = jload(path)
    for name, rec in d.items():
        title = (ab_meta.get(name) or ab_meta40.get(name) or {}).get("title", "")
        if kind == "state":
            plan = rec.get("plan") or []
            flags = rec.get("flags") or []
            an = {a.get("name"): a for a in (rec.get("anchors") or []) if isinstance(a, dict)}
            for i, p in enumerate(plan):
                a = an.get(p.get("name")) or {}
                ev = a.get("evidence") or ""
                add("AblationBench", step=step, split=split, paper_id=name, paper_title=title,
                    item_type="", claim=(p.get("name") or "") + " || " + (p.get("ablated_part") or ""),
                    evidence_quote=ev, anchor_ok=("1" if a.get("anchor_ok") else ("0" if ev else "")),
                    premise_quote="", anchor_premise_ok="", verdict=("1" if i < len(flags) and flags[i] else "0"),
                    verdict_basis="judge:LM", gold_text="", gold_is_e="", generator=gen,
                    meta=json.dumps({k: p.get(k) for k in ("name", "ablated_part", "action", "replacement") if p.get(k)}, ensure_ascii=False))
        else:  # rerank state: union candidates with flags_union
            union = rec.get("union") or []
            fu = rec.get("flags_union") or []
            scores = rec.get("scores") or []
            base_names = {x.get("name") for x in (rec.get("samples") or [[]])[0]}
            ranked_names = {x.get("name") for x in (rec.get("ranked") or [])}
            for i, p in enumerate(union):
                add("AblationBench", step=step, split=split, paper_id=name, paper_title=title,
                    item_type="", claim=(p.get("name") or "") + " || " + (p.get("ablated_part") or ""),
                    evidence_quote="", anchor_ok="", premise_quote="", anchor_premise_ok="",
                    verdict=("1" if i < len(fu) and fu[i] else "0"),
                    verdict_basis="judge:LM", gold_text="", gold_is_e="", generator=gen,
                    meta=json.dumps({"name": p.get("name"), "ablated_part": (p.get("ablated_part") or "")[:300],
                                     "action": p.get("action"), "score": scores[i] if i < len(scores) else None,
                                     "in_base": p.get("name") in base_names,
                                     "in_rerank": p.get("name") in ranked_names}, ensure_ascii=False))
    print("Ab", step, split, gen, "rows so far", len(rows))

# ---------------- FLAWS
fl = jload(r"_深挖_步13_数据\cloud_flaws_state.json")
for pid, rec in fl.items():
    chunks = rec.get("chunks") or []
    anchors = rec.get("anchors") or []
    verdict = rec.get("verdict") or {}
    for i, c in enumerate(chunks):
        a = anchors[i] if i < len(anchors) else {}
        add("FLAWS", step="13", split="FLAWS-GEMINI-NON_ML", paper_id=pid, paper_title="",
            item_type="error_chunk", claim=c[:600] if isinstance(c, str) else str(c)[:600],
            evidence_quote=c if isinstance(c, str) else str(c), anchor_ok=("1" if a.get("ok") else "0"),
            premise_quote="", anchor_premise_ok="", verdict="", verdict_basis="",
            gold_text="", gold_is_e="", generator="deepseek",
            meta=json.dumps({"fuzzy": a.get("fuzzy"), "paper_correct": verdict.get("correct", 0),
                             "paper_hit": 1 if verdict.get("correct", 0) > 0 else 0}, ensure_ascii=False))
print("FLAWS rows", len(rows))

# ---------------- PaperAudit
pa = jload(r".tmp\cloud_pa_state2.json")
pa_pay = jload(r".tmp\pa_payload.json")
pa_gt = {str(x["i"]): x["gt"] for x in pa_pay}
n_pa = 0
for k, rec in pa.items():
    if rec.get("matches") is None:
        continue
    fs = rec.get("findings") or []
    anchors = rec.get("anchors") or []
    ms = rec.get("matches") or []
    gts = pa_gt.get(k, [])
    matched_pred = {}
    for m in ms:
        if not isinstance(m, dict) or not m.get("matched"):
            continue
        gi = m.get("gt_index")
        gtxt = gts[gi - 1]["error_location"] if isinstance(gi, int) and 0 <= gi - 1 < len(gts) else ""
        for x in (m.get("matched_pred_indices") or []):
            if isinstance(x, int):
                matched_pred.setdefault(x, gtxt)
    for j, f in enumerate(fs):
        a = anchors[j] if j < len(anchors) else {}
        idx1 = j + 1
        hit = idx1 in matched_pred
        add("PaperAudit", step="13", split="PaperAudit-517", paper_id=k, paper_title="",
            item_type=f.get("error_type", ""), claim=f.get("error_explanation", "")[:500],
            evidence_quote=f.get("error_location", ""), anchor_ok=("1" if a.get("anchor_ok") else "0"),
            premise_quote="", anchor_premise_ok="", verdict=("1" if hit else "0"),
            verdict_basis="judge:deepseek-match", gold_text=(matched_pred.get(idx1) or "")[:400],
            gold_is_e="", generator="deepseek",
            meta=json.dumps({"error_type": f.get("error_type"), "anchor_retried": a.get("retried")}, ensure_ascii=False))
    n_pa += 1
print("PA complete records", n_pa, "rows", len(rows))

# ---------------- write
cols = ["id", "line", "step", "split", "paper_id", "paper_title", "item_type",
        "claim", "evidence_quote", "anchor_ok", "premise_quote", "anchor_premise_ok",
        "verdict", "verdict_basis", "gold_text", "gold_is_e", "generator", "meta"]
for i, r in enumerate(rows):
    r["id"] = "VD%06d" % (i + 1)
    for c in cols:
        r.setdefault(c, "")

csvp = os.path.join(OUT, "verifier_dataset.csv")
with open(csvp, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in cols})
with open(os.path.join(OUT, "verifier_dataset.jsonl"), "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps({c: r.get(c, "") for c in cols}, ensure_ascii=False) + "\n")

print("\nTOTAL", len(rows))
print("by line:", Counter(r["line"] for r in rows).most_common())
print("by generator:", Counter(r["generator"] for r in rows).most_common(12))
print("verdict:", Counter((r["line"], r["verdict"]) for r in rows).most_common(20))
print("anchor:", Counter((r["line"], r["anchor_ok"]) for r in rows).most_common(20))
print("warn:", len(warn), warn[:5])
print("size MB", round(os.path.getsize(csvp) / 1024 / 1024, 2))
