"""Combine AI labels into V3.2-vs-V3.3 development metrics on the 750 open skills.

V3.2 items: the 188 reviewable behaviors + 10 chain groups assessed in v33_investigation (census).
V3.3 items: (a) assessed V3.2 items that V3.3 still reports (kept/reclassified), with their original label,
            (b) V3.3 findings/chains V3.2 did not report, labelled blind in v33_dev/assessment (matched by
                skill/capability/file/line), (c) any V3.3 item without a label (reported as unlabeled).
Items are behaviors (V3.2) or findings (V3.3 new); counts are item-level. Labels: AI-assisted, provisional.
Development data: the same open skills informed V3.3 changes, so these are NOT held-out estimates.
"""
import csv
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
INV = REPO / "results/skillguard_runs/v33_investigation"
DEV = REPO / "results/skillguard_runs/v33_dev"


def rows(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def stats(labels):
    n = len(labels)
    c = sum(l["detection"] == "correct" for l in labels)
    a = sum(l["detection"] == "correct" and l["context_label"] == "accurate" for l in labels)
    r = sum(l["security_relevance"] in ("concerning", "reviewable") for l in labels)
    k = sum(l["security_relevance"] == "concerning" for l in labels)
    pct = lambda x: round(100 * x / n, 1) if n else None
    return {"n": n, "correct": c, "correct_pct": pct(c), "correct_accurate": a, "correct_accurate_pct": pct(a),
            "relevant": r, "relevant_pct": pct(r), "concerning": k}


def main():
    assessed = {r["item_id"]: r for r in rows(INV / "assessments/tables/finding_assessments.csv")}
    v32_items = [r for r in assessed.values() if r["tool"].startswith("SkillGuard")]
    re_items = {r["item_id"]: r for r in rows(DEV / "eval/sg_items_reevaluated.csv")}
    re_chains = {r["item_id"]: r for r in rows(DEV / "eval/sg_chains_reevaluated.csv")}
    new_labels = {}
    for p in sorted((DEV / "assessment/labels").glob("*.csv")):
        for r in rows(p):
            new_labels[r["item_id"]] = r
    new_findings = rows(DEV / "eval/v33_new_findings_open.csv")
    new_chains = rows(DEV / "eval/v33_new_chains_open.csv")

    v33_old = [assessed[i] for i, r in re_items.items() if r["v33_status"] in {"kept", "reclassified"}] + \
              [assessed[i] for i, r in re_chains.items() if r["v33_present"] == "True"]
    v33_new, unlabeled = [], []
    for f in new_findings:
        key = f"SG33|{f['skill_id']}|{f['capability']}|{f['file']}|{f['line']}"
        (v33_new if key in new_labels else unlabeled).append(new_labels.get(key, {"item_id": key}))
    for c in new_chains:
        key = f"SG33CHAIN|{c['skill_id']}|{c['rule']}"
        (v33_new if key in new_labels else unlabeled).append(new_labels.get(key, {"item_id": key}))
    removed_after_labelling = [k for k in new_labels if k not in {x["item_id"] for x in v33_new}]

    by_cap = {}
    for l in v33_new:
        cap = l["item_id"].split("|")[2]
        by_cap.setdefault(cap, []).append(l)
    out = {
        "v3.2_assessed_items": stats(v32_items),
        "v3.3_items_kept_from_v3.2": stats(v33_old),
        "v3.3_new_items_labelled": stats(v33_new),
        "v3.3_all_labelled_items": stats(v33_old + v33_new),
        "v3.3_new_items_unlabelled": len(unlabeled),
        "new_labels_for_items_removed_by_later_fixes": len(removed_after_labelling),
        "removed_after_labelling_detection": dict(Counter(new_labels[k]["detection"] for k in removed_after_labelling)),
        "v3.3_new_by_capability": {k: stats(v) for k, v in sorted(by_cap.items())},
        "note": "AI-assisted labels on development data (not held-out); item units differ (V3.2 behaviors, V3.3 new findings).",
    }
    (DEV / "eval/final_metrics.json").write_text(json.dumps(out, indent=2) + "\n")
    for k in ("v3.2_assessed_items", "v3.3_items_kept_from_v3.2", "v3.3_new_items_labelled", "v3.3_all_labelled_items"):
        print(k, out[k])
    print("unlabelled new:", len(unlabeled), [u["item_id"] for u in unlabeled][:12])
    print("removed after labelling:", len(removed_after_labelling), out["removed_after_labelling_detection"])


if __name__ == "__main__":
    main()
