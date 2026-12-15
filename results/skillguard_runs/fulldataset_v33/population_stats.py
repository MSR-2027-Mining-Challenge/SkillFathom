"""Structured statistics for every evaluated population, in one schema, for a LaTeX macro generator.

Populations are kept strictly apart; nothing is pooled. Each record: id, population, numerator, denominator, pct,
ci_low, ci_high, ci_method, value, unit, weighting, analyzer, source, note.
  census13k     official 13,000-skill sample, frozen V3.3.0 census (fullsample_v33/stats.json)
  full          full GitSkills release, primary population (fulldataset_v33/analysis/stats.json, headline subset)
  main1000      Cisco skill-scanner 2.3.1 on the first stratified 1,000 (main1000 consolidated tables)
  next1000      Cisco / MalSkills / SkillGuard V3.2 on the second stratified 1,000 (next1000 prevalence.csv)
  heldout250    held-out lockbox alert evaluation (heldout_v33/tables/tool_comparison.csv)
  exploratory78 read-only exploratory review of 78 purposively selected skills (exploratory/assessments_all.csv)
Output: analysis/population_stats.json and .csv. Reads only committed/derived result files.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/population_stats.py
"""
from __future__ import annotations

import csv
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from common import HERE, REPO  # noqa: E402

RUNS = REPO / "results/skillguard_runs"
V33 = "SkillGuard V3.3.0 (SkillFathom), sha256 e40dc4dd…"
OUT = []


def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(REPO))


def add(pop, sid, num=None, den=None, pct=None, lo=None, hi=None, ci="", value=None, unit="skill", weighting="none",
        analyzer=V33, source="", note=""):
    if pct is None and num is not None and den:
        pct = 100 * num / den
    OUT.append({"id": f"{pop}.{sid}", "population": pop, "numerator": num, "denominator": den,
                "pct": None if pct is None else round(float(pct), 3), "ci_low": lo, "ci_high": hi, "ci_method": ci,
                "value": value, "unit": unit, "weighting": weighting, "analyzer": analyzer, "source": source,
                "note": note})


def census():
    p = RUNS / "fullsample_v33/stats.json"
    d = json.loads(p.read_text())
    add("census13k", "skills_primary", d["frame"]["primary_population"], d["frame"]["representatives"], source=rel(p),
        note="eligible and not in the 13k research-corpus list (12 repositories)")
    for k in ["any_reviewable", "any_agent_specific", "any_general", "any_chain", "high_priority"]:
        r = d[k]
        add("census13k", k, r["k"], r["n"], r["pct"], r["cluster_lo"], r["cluster_hi"], "repository-cluster bootstrap",
            source=rel(p))
    add("census13k", "occurrence_weighted_any", pct=d["occurrence_weighted_any_pct"], weighting="occurrences",
        source=rel(p))
    add("census13k", "repos_with_flagged_skill", pct=d["repos_with_flagged_skill_pct"], unit="repository",
        weighting="repository-level", source=rel(p))
    for s, r in d["by_stratum"].items():
        add("census13k", f"any_reviewable.{s}", r["k"], r["n"], r["pct"], r["wilson_lo"], r["wilson_hi"], "Wilson",
            source=rel(p))


def full():
    p = HERE / "analysis/stats.json"
    recs = {r["id"]: r for r in json.loads(p.read_text())["records"]}
    keep = ["pop.primary.skills", "prev.any_reviewable", "prev.agent_specific", "prev.general", "prev.chain",
            "prev.high_priority", "prev.beyond_preapproval", "prev.skillmd_only_flag",
            "prev.any_reviewable.w_occurrences", "prev.any_reviewable.w_repository",
            "prev.any_reviewable.repo_level"] + [k for k in recs if k.startswith("cat.")]
    for k in keep:
        r = recs[k]
        add("full", k, r["numerator"], r["denominator"], r["pct"], r["ci_low"], r["ci_high"], r["ci_method"] or "",
            unit=r["unit"], weighting=r["weighting"], source=rel(p), note="see analysis/stats.json for all records")


def main1000():
    p = next(iter(glob.glob(str(RUNS / "main1000/consolidated/*/tables/cisco_by_configuration.csv"))))
    d = pd.read_csv(p)
    d = d[d.measure.str.startswith("Cisco security finding: ")]
    for r in d.itertuples():
        cfg = r.measure.split(": ", 1)[1].replace(" | ", "_").replace(" ", "_").lower()
        lo, hi = json.loads(r.weighted_ci95)
        add("main1000", f"cisco_flagged.{cfg}", int(r.skills_flagged), int(r.n_skills), r.weighted_pct, lo, hi,
            "stratified normal approximation", weighting="design weights (stratified sample)",
            analyzer="Cisco skill-scanner 2.3.1", source=rel(Path(p)),
            note="skills with all 4 scans complete; numerator/denominator unweighted, pct weighted")


def next1000():
    p = RUNS / "next1000/analysis/2026-11-23_040133/prevalence.csv"
    d = pd.read_csv(p)
    d = d[d.subset == "excluding research-corpus repositories"]
    names = {"cisco_core_full_behavioral": "Cisco skill-scanner 2.3.1", "cisco_core_skillmd_default":
             "Cisco skill-scanner 2.3.1", "cisco_atr_any": "Cisco ATR rules", "cisco_atr_rules_any": "Cisco ATR rules",
             "malskills_malicious": "MalSkills", "malskills_any_sso": "MalSkills",
             "skillguard_v31_any": "SkillGuard V3.1", "skillguard_v32_reviewable": "SkillGuard V3.2",
             "skillguard_v32_high": "SkillGuard V3.2", "skillguard_v32_agent_specific": "SkillGuard V3.2"}
    for r in d.itertuples():
        lo, hi = json.loads(r.weighted_ci95)
        add("next1000", r.measure, int(r.skills_flagged), int(r.n), r.weighted_pct, lo, hi,
            "stratified normal approximation", weighting="design weights (stratified sample)",
            analyzer=names.get(r.measure, r.measure), source=rel(p),
            note="excluding research-corpus repositories; numerator/denominator unweighted, pct weighted")


def heldout():
    p = RUNS / "heldout_v33/tables/tool_comparison.csv"
    ci = pd.read_csv(RUNS / "heldout_v33/tables/tool_comparison_ci.csv").set_index("tool")
    keymap = {"SkillGuard V3.1": "skillguard_v3.1", "SkillGuard V3.2": "skillguard_v3.2",
              "SkillGuard V3.3": "skillguard_v3.3", "Cisco skill-scanner": "cisco", "Cisco": "cisco",
              "MalSkills": "malskills"}
    for r in pd.read_csv(p).itertuples():
        t = keymap.get(r.tool) or next((v for k, v in [("cisco", "cisco"), ("malskills", "malskills")]
                                        if r.tool.lower().startswith(k)), r.tool.lower())
        c = ci.loc[t] if t in ci.index else None
        for m, col in [("alert_correct", "correct_pct"), ("alert_correct_accurate", "correct_accurate_pct"),
                       ("alert_security_relevant", "relevant_pct")]:
            lo = hi = None
            if c is not None:
                lo, hi = (float(x) for x in str(c[col.replace("_pct", "_ci95")]).split("-"))
            add("heldout250", f"{t}.{m}", den=int(r.alerts_assessed), pct=getattr(r, col), lo=lo, hi=hi,
                ci="skill-cluster bootstrap" if lo is not None else "", unit="assessed alert",
                weighting="inverse sampling probability", analyzer=r.tool, source=rel(p))
        k, n = (int(x) for x in str(r.recall_found).split("/"))
        add("heldout250", f"{t}.recall_audited_behaviors", k, n, unit="audited behavior", analyzer=r.tool,
            source=rel(p), note="behaviors found by an independent read of 30 skills (recall audit)")
        add("heldout250", f"{t}.median_ms_per_skill", value=float(r.median_ms_per_skill), unit="skill",
            analyzer=r.tool, source=rel(p))


def exploratory():
    p = HERE / "exploratory/assessments_all.csv"
    d = pd.read_csv(p)
    n = len(d)
    note = "purposive selection by stratum (exploratory/candidates.csv); not a prevalence estimate"
    for v, k in d.security_relevance.value_counts().items():
        add("exploratory78", f"relevance.{v}", int(k), n, unit="reviewed skill", source=rel(p), note=note)
    for v, k in d.skillfathom_detected.astype(str).value_counts().items():
        add("exploratory78", f"skillfathom_detected.{v}", int(k), n, unit="reviewed skill", source=rel(p), note=note)
    gap = d.potential_detection_gap.astype(str).eq("True")
    add("exploratory78", "potential_detection_gap", int(gap.sum()), n, unit="reviewed skill", source=rel(p), note=note)
    e = d[d.stratum == "E_unflagged"]
    add("exploratory78", "E_unflagged.missed_reviewable", int(e.security_relevance.isin(["reviewable",
        "concerning"]).sum()), len(e), unit="random unflagged skill", source=rel(p),
        note="simple random sample of unflagged primary skills: false-negative indication, n small")


def main():
    census()
    full()
    main1000()
    next1000()
    heldout()
    exploratory()
    out = HERE / "analysis"
    (out / "population_stats.json").write_text(json.dumps({"records": OUT}, indent=1) + "\n")
    with (out / "population_stats.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(OUT[0].keys()))
        w.writeheader()
        w.writerows(OUT)
    print(len(OUT), "records")


if __name__ == "__main__":
    main()
