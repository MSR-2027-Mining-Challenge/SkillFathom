"""Reproduction check: the adapted batch pipeline on the 13,000-skill sample vs the committed census (fullsample_v33).

Compares, per skill, every field the census stored: flag, counts, highest priority, capability/category/subcategory
sets, supporting signals, chain rules, coverage counts and files written; and the multisets of reviewable findings and
chains. Writes fulldataset_v33/validation/sample_reproduction.json (+ a CSV of any differing skills).
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/compare_sample.py [--scan data/full/scans/sample13k_repro]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from common import FULL, HERE, REPO, SENSITIVE_CAPS  # noqa: E402

OLD = REPO / "results/skillguard_runs/fullsample_v33/data"
csv.field_size_limit(10 ** 9)


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", default=str(FULL / "scans/sample13k_repro"))
    a = ap.parse_args()
    scan = Path(a.scan)
    con = duckdb.connect()
    skills = con.sql(f"select * from read_parquet('{scan}/batches/*/skills.parquet')").df()
    fnd = con.sql(f"select * from read_parquet('{scan}/batches/*/findings.parquet') where reviewable").df()
    chn = con.sql(f"select * from read_parquet('{scan}/batches/*/chains.parquet')").df()
    keymap = dict(zip(skills.skill_key, skills.skill_id))
    old = {r["skill_id"]: r for r in rcsv(OLD / "per_skill.csv")}
    newf, newc = defaultdict(Counter), defaultdict(Counter)
    for r in fnd.itertuples():
        sens = r.capability in SENSITIVE_CAPS
        newf[keymap[r.skill_key]][(r.capability, r.category, r.subcategory, r.severity, r.confidence, r.review_priority,
                                   r.execution_context, r.risk_indicators, "" if sens else r.file,
                                   "" if sens else str(r.line))] += 1
    for r in chn.itertuples():
        newc[keymap[r.skill_key]][(r.rule, r.subcategory, r.severity, r.scope, r.review_priority, str(r.instances))] += 1
    oldf, oldc = defaultdict(Counter), defaultdict(Counter)
    for r in rcsv(OLD / "findings.csv"):
        oldf[r["skill_id"]][(r["capability"], r["category"], r["subcategory"], r["severity"], r["confidence"],
                             r["priority"], r["context"], r["risk_indicators"], r["file"], r["line"])] += 1
    for r in rcsv(OLD / "chains.csv"):
        oldc[r["skill_id"]][(r["rule"], r["subcategory"], r["severity"], r["scope"], r["priority"], r["instances"])] += 1
    fields = [("reviewable_findings", "n_reviewable"), ("flagged", "flagged"), ("highest_priority", "highest_priority"),
              ("high_findings", "n_high"), ("capabilities", "capabilities"), ("categories", "categories"),
              ("subcategories", "subcategories"), ("context_signals", "context_signals"), ("chains", "chain_rules"),
              ("files_analyzed", "files_analyzed"), ("files_not_analyzed", "files_not_analyzed"),
              ("files_written", "files_written"), ("paths_refused", "paths_refused")]
    diffs = []
    field_diff = Counter()
    for s in skills.itertuples():
        o = old.get(s.skill_id)
        if o is None:
            diffs.append({"skill_id": s.skill_id, "what": "missing_in_census"})
            continue
        bad = []
        for of, nf in fields:
            nv = getattr(s, nf)
            nv = str(int(nv)) if isinstance(nv, (bool,)) or (hasattr(nv, "dtype") and nv.dtype == bool) else str(nv)
            if nf == "flagged":
                nv = "1" if getattr(s, nf) else "0"
            if nv in ("nan", "None"):
                nv = ""
            if str(o[of]) != nv:
                bad.append(of)
        if newf[s.skill_id] != oldf[s.skill_id]:
            bad.append("findings_multiset")
        if newc[s.skill_id] != oldc[s.skill_id]:
            bad.append("chains_multiset")
        if s.status != "ok":
            bad.append("status:" + s.status)
        field_diff.update(bad)
        if bad:
            diffs.append({"skill_id": s.skill_id, "what": ";".join(bad)})
    res = {"census": str(OLD.relative_to(REPO)), "scan": str(scan.relative_to(REPO)), "skills_scanned": len(skills),
           "skills_in_census": len(old), "status_counts": dict(Counter(skills.status)),
           "skills_identical": len(skills) - len(diffs), "skills_differing": len(diffs),
           "differences_by_field": dict(field_diff),
           "reviewable_findings": {"new": int(len(fnd)), "census": sum(sum(c.values()) for c in oldf.values())},
           "chains": {"new": int(len(chn)), "census": sum(sum(c.values()) for c in oldc.values())},
           "flagged": {"new": int(skills.flagged.sum()), "census": sum(r["flagged"] == "1" for r in old.values())}}
    out = HERE / "validation"
    out.mkdir(exist_ok=True)
    (out / "sample_reproduction.json").write_text(json.dumps(res, indent=1) + "\n")
    with (out / "sample_reproduction_diffs.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=["skill_id", "what"])
        w.writeheader()
        w.writerows(diffs)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
