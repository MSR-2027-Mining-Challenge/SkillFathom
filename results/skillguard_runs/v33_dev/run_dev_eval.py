"""V3.3 development evaluation on the 750 OPEN next1000 skills (lockbox never touched).

1. Scans every open skill with frozen V3.2 (src/skillguard_v32, sha c15e43c3) and current V3.3
   (src/skillfathom); records reviewable findings, behaviors, chains and wall time per skill.
2. Re-evaluates the 538 AI-assessed findings (v33_investigation/assessments):
   - SkillGuard V3.2 items: what V3.3 does at the same location (kept / reclassified /
     downgraded / dropped) scored against the AI label (incorrect -> should go; correct+accurate
     -> should stay; mislabeled -> did the specific error get addressed).
   - Cisco/MalSkills items and 'missed_nearby' notes: does V3.3 now report the behavior within
     +-3 lines (coverage gain), for items labelled correct and security-relevant.
3. Known positives (12 open research-corpus skills) and probe true matches: detection by V3.3.
4. Lists V3.3 reviewable findings that no assessed item covers (input for blind assessment).

Usage (repo root):  .venv/bin/python -I results/skillguard_runs/v33_dev/run_dev_eval.py [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "results/skillguard_runs/v33_investigation/scripts"))
from common_v33 import OUT as INV, open_ids, read_csv, skill_dir, write_csv  # noqa: E402

import skillfathom as SG33  # noqa: E402
import skillguard_v32 as SG32  # noqa: E402
from skillguard_v32.scanner import _tool_sha as sha32  # noqa: E402
from skillfathom.scanner import _tool_sha as sha33  # noqa: E402

PRI = ["none", "low", "medium", "high"]
SEV = ["info", "low", "medium", "high", "critical"]


def reviewable(f):
    return not f["supporting"] and f["review_priority"] != "none"


def scan_all(mod, ids):
    res, times = {}, {}
    for sid in ids:
        t = time.perf_counter()
        r = mod.scan(skill_dir(sid))
        times[sid] = time.perf_counter() - t
        res[sid] = r
    return res, times


def find_at(result, file, line, tol=1):
    return [f for f in result["findings"] if f["file"] == file and line is not None and abs(f["line"] - line) <= tol]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "results/skillguard_runs/v33_dev/eval"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ids = sorted(open_ids())
    r32, t32 = scan_all(SG32, ids)
    r33, t33 = scan_all(SG33, ids)

    # ---------------------------------------------------------------- per-version tables
    rows = []
    for ver, res in (("v3.2", r32), ("v3.3", r33)):
        for sid in ids:
            for f in res[sid]["findings"]:
                if reviewable(f):
                    rows.append({"version": ver, "skill_id": sid, "capability": f["capability"], "subcategory": f["subcategory"],
                                 "file": f["file"], "line": f["line"], "severity": f["severity"],
                                 "priority": f["review_priority"], "context": f["execution_context"],
                                 "risk_indicators": ";".join(f["risk_indicators"]),
                                 "excerpt": f["evidence"]["excerpt"][:160]})
    write_csv(out / "reviewable_findings_open.csv", rows)
    chains = [{"version": ver, "skill_id": sid, "rule": c["rule"], "severity": c["severity"], "scope": c["scope"],
               "priority": c["review_priority"], "instances": c.get("instances", 1),
               "evidence": json.dumps([f"{e['file']}:{e['line']} {e['capability']}" for e in c["evidence"]][:8])}
              for ver, res in (("v3.2", r32), ("v3.3", r33)) for sid in ids for c in res[sid]["chains"]]
    write_csv(out / "chains_open.csv", chains)

    # ---------------------------------------------------------------- re-evaluate SG items
    assessed = read_csv(INV / "assessments/tables/finding_assessments.csv")
    idx = {json.loads(l)["item_id"]: json.loads(l) for p in (INV / "assessments/packets").glob("*.jsonl") for l in open(p)}
    sg_rows = []
    for a in assessed:
        if a["tool"] != "SkillGuard V3.2":
            continue
        it = idx[a["item_id"]]
        locs = [(l.rsplit(":", 1)[0], int(l.rsplit(":", 1)[1])) for l in it["all_locations"] if l.rsplit(":", 1)[1].isdigit()]
        res = r33[a["skill_id"]]
        hits = [f for (fl, ln) in locs for f in find_at(res, fl, ln)]
        same = [f for f in hits if f["capability"] == a["finding"]]
        rev_same = [f for f in same if reviewable(f)]
        rev_other = [f for f in hits if reviewable(f) and f["capability"] != a["finding"]]
        if rev_same:
            status, f = "kept", max(rev_same, key=lambda x: PRI.index(x["review_priority"]))
        elif rev_other:
            status, f = "reclassified", max(rev_other, key=lambda x: PRI.index(x["review_priority"]))
        elif same or hits:
            status, f = "downgraded", (same or hits)[0]
        else:
            status, f = "dropped", None
        label = "incorrect" if a["detection"] == "incorrect" else ("correct_accurate" if a["context_label"] == "accurate"
                                                                  else "correct_mislabeled")
        err = (a["error_type"] or "").split(":")[-1] if a["error_type"] else ""
        new_pri = f["review_priority"] if f and status != "dropped" else "none"
        old_pri = a["priority"]
        if label == "incorrect":
            outcome = "fixed" if status in {"dropped", "downgraded"} else ("changed" if status == "reclassified" else "unfixed")
        elif label == "correct_accurate":
            outcome = "preserved" if status in {"kept", "reclassified"} else (
                "benign_downgraded" if a["security_relevance"] == "benign" else "regressed")
        else:
            if status in {"dropped"}:
                outcome = "lost"
            elif err in {"severity_inflated", "doc_example_as_active", "non_config_file_in_agent_dir", "mention_not_action",
                         "own_build_artifact", "summary_file_named_claude_md", "test_or_fixture", "read_not_write",
                         "user_install_not_agent_instruction"}:
                outcome = "addressed" if (PRI.index(new_pri) < PRI.index(old_pri) or status == "downgraded") else "unaddressed"
            elif err == "severity_deflated":
                outcome = "addressed" if PRI.index(new_pri) > PRI.index(old_pri) else "unaddressed"
            elif err in {"wrong_category", "config_cli_not_delegation"}:
                outcome = "addressed" if status in {"reclassified", "downgraded"} else "unaddressed"
            elif err == "active_workflow_labeled_doc_example":
                outcome = "addressed" if f and f["execution_context"] == "instructed_code" else "unaddressed"
            elif err == "wrong_line":
                outcome = "unaddressed"
            else:
                outcome = "preserved" if status in {"kept", "reclassified"} else "lost"
            if outcome == "lost" and a["security_relevance"] == "benign":
                outcome = "benign_downgraded"
        sg_rows.append({"item_id": a["item_id"], "skill_id": a["skill_id"], "v32_capability": a["finding"],
                        "label": label, "error_type": err, "security_relevance": a["security_relevance"],
                        "v32_priority": old_pri, "v33_status": status, "v33_capability": f["capability"] if f else "",
                        "v33_priority": new_pri, "v33_context": f["execution_context"] if f else "", "outcome": outcome})
    write_csv(out / "sg_items_reevaluated.csv", sg_rows)

    # chains (collapsed items)
    ch_rows = []
    for a in assessed:
        if a["tool"] != "SkillGuard V3.2 chain":
            continue
        rule = a["finding"]
        have = [c for c in r33[a["skill_id"]]["chains"] if c["rule"] == rule]
        ch_rows.append({"item_id": a["item_id"], "rule": rule, "label_detection": a["detection"],
                        "context_label": a["context_label"], "v33_present": bool(have),
                        "v33_instances": have[0].get("instances") if have else 0})
    write_csv(out / "sg_chains_reevaluated.csv", ch_rows)

    # ---------------------------------------------------------------- coverage of other tools' true behaviors
    cov = []
    for a in assessed:
        if a["tool"].startswith("SkillGuard") or a["detection"] != "correct" or \
                a["security_relevance"] not in {"concerning", "reviewable"}:
            continue
        it = idx[a["item_id"]]
        line = it["line"]
        res32, res33 = r32[a["skill_id"]], r33[a["skill_id"]]
        h32 = [f for f in find_at(res32, it["file"], line, 3) if reviewable(f)]
        h33 = [f for f in find_at(res33, it["file"], line, 3) if reviewable(f)]
        cov.append({"item_id": a["item_id"], "tool": a["tool"].split()[0], "finding": a["finding"],
                    "expanded_category": a["expanded_category"], "relevance": a["security_relevance"],
                    "v32_near": bool(h32), "v33_near": bool(h33),
                    "v33_capabilities": ";".join(sorted({f["capability"] for f in h33}))})
    write_csv(out / "other_tool_true_findings_coverage.csv", cov)

    # ---------------------------------------------------------------- probe true matches and known positives
    probe = []
    plabels = read_csv(INV / "probe/labels_probe_A.csv") + read_csv(INV / "probe/labels_probe_B.csv")
    for p in plabels:
        if p["match"] != "true_match":
            continue
        _, cat, sid, file, line = p["item_id"].split("|")
        line = int(line)
        h32 = [f for f in find_at(r32[sid], file, line, 3) if reviewable(f)]
        h33 = [f for f in find_at(r33[sid], file, line, 3) if reviewable(f)]
        probe.append({"item_id": p["item_id"], "category": cat, "relevance": p["security_relevance"],
                      "active_context": p["active_context"], "v32_near": bool(h32), "v33_near": bool(h33),
                      "v33_capabilities": ";".join(sorted({f["capability"] for f in h33}))})
    write_csv(out / "probe_true_matches_coverage.csv", probe)

    kp = []
    for k in read_csv(INV / "assessments/known_positive_recall_open.csv"):
        sid = k["skill_id"]
        caps32 = sorted({f["capability"] for f in r32[sid]["findings"] if reviewable(f)})
        caps33 = sorted({f["capability"] for f in r33[sid]["findings"] if reviewable(f)})
        kp.append({"skill_id": sid, "planted_behavior": k["planted_behavior"], "evidence_location": k["evidence_location"],
                   "v32_capabilities": ";".join(caps32), "v32_highest": r32[sid]["summary"]["highest_priority"],
                   "v33_capabilities": ";".join(caps33), "v33_highest": r33[sid]["summary"]["highest_priority"],
                   "v33_chains": ";".join(c["rule"] for c in r33[sid]["chains"])})
    write_csv(out / "known_positives_v32_v33.csv", kp)

    # ---------------------------------------------------------------- new V3.3 findings not covered by assessed items
    assessed_locs = defaultdict(list)
    for a in assessed:
        it = idx[a["item_id"]]
        for l in it["all_locations"]:
            fl, _, ln = l.rpartition(":")
            if ln.isdigit():
                assessed_locs[(a["skill_id"], fl)].append(int(ln))
    new = []
    for sid in ids:
        old = {(f["capability"], f["file"], f["line"]) for f in r32[sid]["findings"] if reviewable(f)}
        for f in r33[sid]["findings"]:
            if not reviewable(f) or (f["capability"], f["file"], f["line"]) in old:
                continue
            near = any(abs(f["line"] - l) <= 1 for l in assessed_locs.get((sid, f["file"]), []))
            new.append({"skill_id": sid, "capability": f["capability"], "file": f["file"], "line": f["line"],
                        "severity": f["severity"], "priority": f["review_priority"], "context": f["execution_context"],
                        "risk_indicators": ";".join(f["risk_indicators"]), "near_assessed_item": near,
                        "excerpt": f["evidence"]["excerpt"][:160]})
    write_csv(out / "v33_new_findings_open.csv", new)
    new_chains = [c for c in chains if c["version"] == "v3.3" and c["rule"] not in
                  {x["rule"] for x in chains if x["version"] == "v3.2" and x["skill_id"] == c["skill_id"]}]
    write_csv(out / "v33_new_chains_open.csv", new_chains)

    # ---------------------------------------------------------------- summary
    def skills_flagged(res):
        return sum(1 for sid in ids if any(reviewable(f) for f in res[sid]["findings"]))

    def caps(res):
        return Counter(f["capability"] for sid in ids for f in res[sid]["findings"] if reviewable(f))

    oc = Counter((r["label"], r["outcome"]) for r in sg_rows)
    summary = {
        "skills": len(ids), "lockbox_touched": False,
        "tool_sha256": {"v3.2": sha32(), "v3.3": sha33()},
        "runtime_seconds": {"v3.2_total": round(sum(t32.values()), 2), "v3.3_total": round(sum(t33.values()), 2),
                            "v3.2_median_ms": round(sorted(t32.values())[len(ids) // 2] * 1000, 1),
                            "v3.3_median_ms": round(sorted(t33.values())[len(ids) // 2] * 1000, 1),
                            "v3.3_max_s": round(max(t33.values()), 2)},
        "skills_with_reviewable": {"v3.2": skills_flagged(r32), "v3.3": skills_flagged(r33)},
        "reviewable_findings": {"v3.2": sum(caps(r32).values()), "v3.3": sum(caps(r33).values())},
        "by_capability": {"v3.2": dict(caps(r32).most_common()), "v3.3": dict(caps(r33).most_common())},
        "chains": {"v3.2_rows": sum(1 for c in chains if c["version"] == "v3.2"),
                   "v3.3_rows": sum(1 for c in chains if c["version"] == "v3.3"),
                   "v3.3_by_rule": dict(Counter(c["rule"] for c in chains if c["version"] == "v3.3"))},
        "sg_items": {"n": len(sg_rows), "outcomes": {f"{k[0]}:{k[1]}": v for k, v in sorted(oc.items())}},
        "sg_chain_items_present_in_v33": sum(r["v33_present"] for r in ch_rows),
        "other_tool_true_findings": {"n": len(cov), "v32_near": sum(r["v32_near"] for r in cov),
                                     "v33_near": sum(r["v33_near"] for r in cov)},
        "probe_true_matches": {"n": len(probe), "v32_near": sum(r["v32_near"] for r in probe),
                               "v33_near": sum(r["v33_near"] for r in probe)},
        "known_positives_flagged": {"v3.2": sum(1 for r in kp if r["v32_capabilities"]),
                                    "v3.3": sum(1 for r in kp if r["v33_capabilities"])},
        "v33_new_reviewable_findings": len(new),
        "v33_new_not_near_assessed": sum(1 for r in new if not r["near_assessed_item"]),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "by_capability"}, indent=1))


if __name__ == "__main__":
    main()
