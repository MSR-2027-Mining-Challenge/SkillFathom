"""Aggregate AI-assisted labels (assessments/labels/*.csv) with the item index.

Writes assessments/tables/:
  finding_assessments.csv        item index + labels (one row per assessed finding)
  tool_summary.csv               per tool: n, correct / incorrect, context accurate, relevance; raw and
                                 sampling-weighted shares (weights = rule/category size / sampled)
  by_finding.csv                 per tool x rule/capability
  by_overlap.csv                 per tool x overlap class (exclusive vs shared locations)
  error_types.csv                per tool x error type
  missed_behaviors.csv           all non-empty missed_nearby notes with expanded_category
Labels are single-rater AI assessments (provisional, not human-validated).
"""
from __future__ import annotations

import glob
from collections import Counter, defaultdict

from common_v33 import OUT, read_csv, write_csv

idx = {r["item_id"]: r for r in read_csv(OUT / "assessments/item_index.csv")}
rows = []
for p in sorted(glob.glob(str(OUT / "assessments/labels/*.csv"))):
    for r in read_csv(p):
        if r["item_id"] not in idx:
            raise SystemExit(f"unknown item {r['item_id']} in {p}")
        rows.append({**idx[r["item_id"]], **r, "label_file": p.rsplit("/", 1)[-1]})
missing = set(idx) - {r["item_id"] for r in rows}
print("labelled", len(rows), "missing", len(missing))
T = OUT / "assessments/tables"
write_csv(T / "finding_assessments.csv", rows)


def tool(r):
    t = r["tool"]
    return "SkillGuard V3.2 chain" if "chain" in t else t.split()[0]


def summarise(group_rows):
    n = len(group_rows)
    w = sum(float(r["weight"]) for r in group_rows)
    def share(pred, weighted):
        if weighted:
            return round(sum(float(r["weight"]) for r in group_rows if pred(r)) / w, 3) if w else ""
        return round(sum(1 for r in group_rows if pred(r)) / n, 3) if n else ""
    correct = lambda r: r["detection"] == "correct"
    good = lambda r: r["detection"] == "correct" and r["context_label"] == "accurate"
    sec = lambda r: r["security_relevance"] in ("concerning", "reviewable")
    conc = lambda r: r["security_relevance"] == "concerning"
    return {"n": n,
            "correct": sum(map(correct, group_rows)), "incorrect": sum(r["detection"] == "incorrect" for r in group_rows),
            "uncertain": sum(r["detection"] == "uncertain" for r in group_rows),
            "correct_and_accurate": sum(map(good, group_rows)),
            "concerning": sum(map(conc, group_rows)), "reviewable_or_concerning": sum(map(sec, group_rows)),
            "share_correct": share(correct, False), "share_correct_accurate": share(good, False),
            "share_security_relevant": share(sec, False),
            "wshare_correct": share(correct, True), "wshare_correct_accurate": share(good, True),
            "wshare_security_relevant": share(sec, True)}


by_tool = defaultdict(list)
for r in rows:
    by_tool[tool(r)].append(r)
write_csv(T / "tool_summary.csv", [{"tool": t, **summarise(g)} for t, g in sorted(by_tool.items())])

g2 = defaultdict(list)
for r in rows:
    g2[(tool(r), r["finding"])].append(r)
out = []
for (t, f), g in sorted(g2.items()):
    e = Counter(x["error_type"].split(":")[0] for x in g if x["error_type"])
    out.append({"tool": t, "finding": f, **summarise(g), "top_errors": "; ".join(f"{k}={v}" for k, v in e.most_common(3)),
                "sampling": g[0]["stratum_sample"]})
write_csv(T / "by_finding.csv", out)

g3 = defaultdict(list)
for r in rows:
    g3[(tool(r), r["overlap_class"])].append(r)
write_csv(T / "by_overlap.csv", [{"tool": t, "overlap_class": c, **summarise(g)} for (t, c), g in sorted(g3.items())])

et = Counter((tool(r), r["error_type"].split(":")[0]) for r in rows if r["error_type"])
write_csv(T / "error_types.csv", [{"tool": t, "error_type": e, "items": n} for (t, e), n in sorted(et.items(), key=lambda x: (x[0][0], -x[1]))])

mb = [{"tool": tool(r), "skill_id": r["skill_id"], "item_id": r["item_id"], "file": r["file"],
       "expanded_category": r["expanded_category"], "missed_nearby": r["missed_nearby"]}
      for r in rows if r["missed_nearby"].strip() and r["missed_nearby"].strip().lower() not in ("none", "n/a", "-")]
write_csv(T / "missed_behaviors.csv", mb)
for t, g in sorted(by_tool.items()):
    s = summarise(g)
    print(f"{t:22s} n={s['n']:4d} correct={s['share_correct']} w={s['wshare_correct']} correct+accurate={s['share_correct_accurate']} w={s['wshare_correct_accurate']} secrel={s['share_security_relevant']}")
print("missed notes:", len(mb))
