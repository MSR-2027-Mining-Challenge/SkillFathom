"""Verify the saved statistics before macros are generated.

Checks (each yields ok / documented / error):
  A  arithmetic: stored pct equals 100 * numerator / denominator (to the stored precision)
  B  every confidence interval contains its point estimate
  C  denominators: primary-population proportions use the primary population size
  D  partitions: subsets that must add up do add up
  E  analysis tables agree with stats.json
  F  population_stats.json agrees with each experiment's own result files
  G  report claims: numbers quoted in the written reports match the data
  K  known definitional discrepancies, each explained (status "documented")
Nothing is corrected silently: an unexplained mismatch is an "error" and the script exits with status 1.

Usage (repository root): .venv/bin/python -I results/skillguard_runs/paper/verify_stats.py
Writes results/skillguard_runs/paper/VERIFICATION_REPORT.md and verification.json.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperlib import HERE, Sources, as_int, num, parse_ci, round_half_up  # noqa: E402
from macro_specs import CENSUS, FD, HELD, MAIN, NEXT, POP, STATS, TAB  # noqa: E402


@dataclass
class Check:
    group: str
    id: str
    status: str          # ok | documented | error
    detail: str


class Verifier:
    def __init__(self, S: Sources):
        self.S = S
        self.checks: list[Check] = []

    def add(self, group, cid, ok, detail, documented=None):
        status = "ok" if ok else ("documented" if documented else "error")
        self.checks.append(Check(group, cid, status, detail + (f" -- {documented}" if (documented and not ok) else "")))

    def note(self, cid, detail):
        self.checks.append(Check("K", cid, "documented", detail))


def decimals(x) -> int:
    d = Decimal(repr(float(x))).normalize()
    return max(0, -d.as_tuple().exponent)


def tol_for(pct) -> float:
    return 0.5 * 10 ** (-decimals(pct)) + 1e-9


# ------------------------------------------------------------------------------------------------ A, B
def arithmetic(V: Verifier, name: str, recs: dict) -> None:
    bad, n = [], 0
    for rid, r in recs.items():
        k, d, p = r.get("numerator"), r.get("denominator"), r.get("pct")
        w = str(r.get("weighting") or "")
        if k is None or not d or p is None or "design" in w or "inverse" in w:
            continue
        n += 1
        x = 100 * float(k) / float(d)
        if abs(x - float(p)) > max(tol_for(p), 0.0006):
            bad.append(f"{rid}: {k}/{d}={x:.4f} vs pct {p}")
    V.add("A", f"arithmetic:{name}", not bad, f"{n} proportions recomputed; mismatches: {bad[:5]}")
    bad, n = [], 0
    for rid, r in recs.items():
        lo, hi, p = r.get("ci_low"), r.get("ci_high"), r.get("pct")
        if lo is None or hi is None or p is None:
            continue
        n += 1
        if not (float(lo) - 1e-9 <= float(p) <= float(hi) + 1e-9):
            bad.append(f"{rid}: {p} not in [{lo}, {hi}]")
    V.add("B", f"ci_contains_estimate:{name}", not bad, f"{n} intervals checked; violations: {bad[:5]}")


# ------------------------------------------------------------------------------------------------ C, D
def denominators(V: Verifier, st: dict) -> None:
    prim = st["pop.primary.skills"]["numerator"]
    bad, n = [], 0
    for rid, r in st.items():
        if r["population"] != "primary" or r["unit"] != "representative skill" or r["weighting"] != "none":
            continue
        if rid.startswith(("findings.", "chains.", "evidence.", "group.", "pop.", "reuse.")):
            continue
        n += 1
        if r["denominator"] != prim:
            bad.append(f"{rid}: {r['denominator']}")
    V.add("C", "primary_denominators", not bad, f"{n} unweighted primary-skill proportions use {prim}; others: {bad}")
    occ = [r["denominator"] for rid, r in st.items() if rid.endswith(".w_occurrences")]
    V.add("C", "occurrence_weight_denominator", len(set(occ)) == 1, f"occurrence-weighted denominators: {set(occ)}")


def partitions(V: Verifier, st: dict, S: Sources) -> None:
    g = lambda rid: st[rid]["numerator"]  # noqa: E731
    pairs = [
        ("agent_specific + general_only = any", g("prev.agent_specific") + g("prev.general_only"),
         g("prev.any_reviewable")),
        ("code_level + flagged_without_code = any", g("prev.code_level_finding") + g("prev.flagged_without_code_finding"),
         g("prev.any_reviewable")),
        ("skillmd_only_flag + flagged_only_outside = any",
         g("prev.skillmd_only_flag") + g("prev.flagged_only_outside_skillmd"), g("prev.any_reviewable")),
        ("primary + excluded_noncorpus + research_corpus = scanned_ok",
         g("pop.primary.skills") + g("pop.excluded_noncorpus.skills") + g("pop.research_corpus.skills"),
         g("pop.scanned_ok.skills")),
        ("scanned_ok + errors = all representatives", g("scan.status.ok") + g("scan.status.error:IndexError"),
         g("pop.all_representatives.skills")),
        ("evidence shares sum to reviewable findings", sum(g(k) for k in st if k.startswith("evidence.share.")),
         g("findings.reviewable_total")),
        ("excluded groups sum to excluded_noncorpus",
         sum(st[f"group.{x}.any"]["denominator"] for x in ("excluded: listing truncated", "excluded: program source only",
                                                          "excluded: listing not captured")),
         g("pop.excluded_noncorpus.skills")),
        ("security tooling + primary without tooling = primary",
         st["group.security tooling (in primary).any"]["denominator"]
         + st["group.primary without security tooling.any"]["denominator"], g("pop.primary.skills")),
    ]
    bs = S.csv(f"{TAB}/by_stratum.csv")
    pairs.append(("strata sum to primary", sum(as_int(r["skills"]) for r in bs.rows), g("pop.primary.skills")))
    fc = S.csv(f"{TAB}/by_folder_complete.csv")
    pairs.append(("complete + incomplete folders = primary", sum(as_int(r["skills"]) for r in fc.rows),
                  g("pop.primary.skills")))
    pairs.append(("incomplete folders = coverage record", as_int(fc.row(bin="incomplete")["skills"]),
                  g("coverage.skills_incomplete_folder")))
    sb = S.csv(f"{TAB}/skill_evidence_buckets.csv")
    pairs.append(("evidence buckets sum to flagged skills", sum(as_int(r["skills"]) for r in sb.rows),
                  g("prev.any_reviewable")))
    for label, a, b in pairs:
        V.add("D", label, a == b, f"{a} vs {b}")


# ------------------------------------------------------------------------------------------------ E
def tables_vs_stats(V: Verifier, st: dict, S: Sources) -> None:
    cat = S.csv(f"{TAB}/category_prevalence.csv")
    bad = [r["category"] for r in cat.rows if as_int(r["skills"]) != st[f"cat.{r['category']}"]["numerator"]
           or abs(num(r["pct"]) - st[f"cat.{r['category']}"]["pct"]) > 1e-9]
    V.add("E", "category_prevalence.csv = cat.*", not bad, f"mismatching categories: {bad}")
    sub = S.csv(f"{TAB}/subcategory_prevalence.csv")
    bad = [r["subcategory"] for r in sub.rows if as_int(r["skills"]) != st[f"sub.{r['subcategory']}"]["numerator"]]
    V.add("E", "subcategory_prevalence.csv = sub.*", not bad, f"mismatching subcategories: {bad}")
    pops = S.csv(f"{TAB}/populations.csv")
    bad = [r["population"] for r in pops.rows if as_int(r["skills"]) != st[f"pop.{r['population']}.skills"]["numerator"]]
    V.add("E", "populations.csv = pop.*", not bad, f"mismatches: {bad}")
    grp = S.csv(f"{TAB}/groups_eligibility_corpus.csv")
    bad = [r["group"] for r in grp.rows if as_int(r["skills"]) != st[f"group.{r['group']}.any"]["denominator"]
           or abs(num(r["any_pct"]) - st[f"group.{r['group']}.any"]["pct"]) > 1e-9]
    V.add("E", "groups_eligibility_corpus.csv = group.*", not bad, f"mismatches: {bad}")
    sens = S.csv(f"{TAB}/sensitivity.csv")
    bad = []
    for r in sens.rows:
        rec = st[f"sens.{r['variant'].split()[0]}.any"]
        if abs(num(r["any_pct"]) - rec["pct"]) > 1e-9:
            bad.append(r["variant"])
        if "weighted" not in r["variant"] and as_int(r["skills"]) != rec["denominator"]:
            bad.append(r["variant"] + " (skills)")
    V.add("E", "sensitivity.csv = sens.*", not bad, f"mismatches: {bad}")
    svf = S.csv(f"{TAB}/sample_vs_full.csv")
    bad = []
    for r in svf.rows:
        m = r["measure"]
        rid = f"prev.{m}" if f"prev.{m}" in st else (f"cat.{m[4:]}" if m.startswith("cat:") else None)
        if rid and as_int(r["full_skills"]) != st[rid]["numerator"]:
            bad.append(m)
    V.add("E", "sample_vs_full.csv full columns = stats.json", not bad, f"mismatches: {bad}")
    chains = S.csv(f"{TAB}/chain_prevalence.csv")
    bad = [r["chain_rule"] for r in chains.rows if as_int(r["skills"]) != st[f"chain.{r['chain_rule']}"]["numerator"]]
    V.add("E", "chain_prevalence.csv = chain.*", not bad, f"mismatches: {bad}")
    themes = S.csv(f"{TAB}/agent_themes.csv")
    bad = [r["theme"] for r in themes.rows if as_int(r["skills"]) != st[f"theme.{r['theme']}"]["numerator"]]
    V.add("E", "agent_themes.csv = theme.*", not bad, f"mismatches: {bad}")
    ev = S.csv(f"{TAB}/evidence_location_by_category.csv")
    cols = [c for c in ev.rows[0] if c not in ("category", "n")]
    bad = [r["category"] for r in ev.rows if sum(as_int(r[c]) for c in cols) != as_int(r["n"])]
    V.add("E", "evidence_location_by_category.csv rows sum to n", not bad, f"mismatches: {bad}")
    fig = S.csv(f"{FD}/figures/data/fig_category_prevalence_full.csv") if (
        S.root / f"{FD}/figures/data/fig_category_prevalence_full.csv").is_file() else None
    if fig is not None:
        key = next(k for k in fig.rows[0] if k in ("category", "cat"))
        pcol = next(k for k in fig.rows[0] if k in ("pct", "percent", "share_pct"))
        bad = [r[key] for r in fig.rows if abs(num(r[pcol]) - st[f"cat.{r[key]}"]["pct"]) > 1e-9]
        V.add("E", "figure data fig_category_prevalence_full.csv = cat.*", not bad, f"mismatches: {bad}")


# ------------------------------------------------------------------------------------------------ F
def heldout_recall(V: Verifier, S: Sources) -> None:
    """The per-behavior recall table reproduces summary.json, and the family grouping adds up (macro_specs)."""
    import macro_specs
    try:
        rf = macro_specs.recall_families(S)
    except Exception as e:  # noqa: BLE001 - reported as a failed check
        V.add("F", "held-out recall by family", False, f"{type(e).__name__}: {e}")
        return
    c = rf["counts"]["All"]
    V.add("F", "held-out recall by family", True,
          f"recall_audit.csv reproduces summary.json recall_by_category and recall_audit for all five tools; family "
          f"rows add up to {c['n']} behaviors, analyzer {c['SkillFathom']}, Cisco {c['Cisco']}, MalSkills "
          f"{c['MalSkills']}, any of the three {c['any']}; unmapped categories: {', '.join(rf['unmapped'])}")


def population_stats(V: Verifier, st: dict, S: Sources) -> None:
    ps = S.stats(POP).records
    bad = []
    for rid, r in ps.items():
        if r["population"] == "full":
            o = st[rid[5:]]
            if (r["numerator"], r["denominator"], r["pct"], r["ci_low"], r["ci_high"]) != (
                    o["numerator"], o["denominator"], o["pct"], o["ci_low"], o["ci_high"]):
                bad.append(rid)
    V.add("F", "population_stats full.* = stats.json", not bad, f"mismatches: {bad}")
    c = S.json(CENSUS).data
    bad = []
    for k in ["any_reviewable", "any_agent_specific", "any_general", "any_chain", "high_priority"]:
        r = ps[f"census13k.{k}"]
        if (r["numerator"], r["denominator"], r["pct"], r["ci_low"], r["ci_high"]) != (
                c[k]["k"], c[k]["n"], c[k]["pct"], c[k]["cluster_lo"], c[k]["cluster_hi"]):
            bad.append(k)
    V.add("F", "population_stats census13k.* = fullsample_v33/stats.json", not bad, f"mismatches: {bad}")
    h = S.json(f"{HELD}/summary.json").data
    ci = S.csv(f"{HELD}/tables/tool_comparison_ci.csv")
    bad = []
    for key in ["skillguard_v3.1", "skillguard_v3.2", "skillguard_v3.3", "cisco", "malskills"]:
        pt = h["per_tool"][key]
        for m, col in [("alert_correct", "correct_pct"), ("alert_correct_accurate", "correct_accurate_pct"),
                       ("alert_security_relevant", "relevant_pct")]:
            r = ps[f"heldout250.{key}.{m}"]
            lo, hi = parse_ci(ci.row(tool=key)[col.replace("_pct", "_ci95")], key)
            if r["pct"] != pt[col] or r["denominator"] != pt["n"] or (r["ci_low"], r["ci_high"]) != (lo, hi):
                bad.append(f"{key}.{m}")
        ra = h["recall_audit"][key]
        r = ps[f"heldout250.{key}.recall_audit_behaviors".replace("recall_audit_behaviors", "recall_audited_behaviors")]
        if (r["numerator"], r["denominator"]) != (ra["found"], ra["n"]):
            bad.append(f"{key}.recall")
    V.add("F", "population_stats heldout250.* = heldout_v33/summary.json", not bad, f"mismatches: {bad}")
    tc = S.csv(f"{HELD}/tables/tool_comparison.csv")
    names = {"SkillGuard V3.1": "skillguard_v3.1", "SkillGuard V3.2": "skillguard_v3.2", "SkillGuard V3.3":
             "skillguard_v3.3", "Cisco 2.3.1": "cisco", "MalSkills (SSOs)": "malskills"}
    flag_key = {"malskills": "malskills_sso"}
    bad = []
    for r in tc.rows:
        k = names[r["tool"]]
        pt = h["per_tool"][k]
        if (num(r["correct_pct"]), num(r["relevant_pct"]), as_int(r["alerts_assessed"]), as_int(r["concerning"])) != (
                pt["correct_pct"], pt["relevant_pct"], pt["n"], pt["concerning"]):
            bad.append(k)
        if as_int(r["skills_flagged"]) != h["skills_flagged_of_250"][flag_key.get(k, k)]:
            bad.append(k + " flagged")
        if r["recall_found"] != f"{h['recall_audit'][k]['found']}/{h['recall_audit'][k]['n']}":
            bad.append(k + " recall")
    V.add("F", "heldout tool_comparison.csv = summary.json", not bad, f"mismatches: {bad}")
    tex = S.text(f"{HELD}/tables/tool_comparison.tex").text
    bad = [r["tool"] for r in tc.rows if f"{r['correct_pct']} & {r['correct_accurate_pct']} & {r['relevant_pct']}"
           not in tex]
    V.add("F", "heldout tool_comparison.tex = tool_comparison.csv", not bad, f"rows not found in .tex: {bad}")
    pv = S.csv(f"{NEXT}/prevalence.csv")
    bad = []
    for rid, r in ps.items():
        if r["population"] != "next1000":
            continue
        row = pv.row(subset="excluding research-corpus repositories", measure=rid.split(".", 1)[1])
        lo, hi = parse_ci(row["weighted_ci95"], rid)
        if (r["numerator"], r["denominator"], r["pct"], r["ci_low"], r["ci_high"]) != (
                as_int(row["skills_flagged"]), as_int(row["n"]), num(row["weighted_pct"]), lo, hi):
            bad.append(rid)
    V.add("F", "population_stats next1000.* = next1000 prevalence.csv (excluding corpus)", not bad, f"mismatches: {bad}")
    cb = S.csv(f"{MAIN}/tables/cisco_by_configuration.csv")
    bad = []
    for rid, r in ps.items():
        if r["population"] != "main1000":
            continue
        cfg = {"skill.md_only_default": "SKILL.md only | default", "skill.md_only_behavioral": "SKILL.md only | behavioral",
               "full_folder_default": "Full folder | default", "full_folder_behavioral": "Full folder | behavioral"}[
            rid.split("cisco_flagged.")[1]]
        row = cb.row(measure=f"Cisco security finding: {cfg}")
        if (r["numerator"], r["denominator"], r["pct"]) != (as_int(row["skills_flagged"]), as_int(row["n_skills"]),
                                                            num(row["weighted_pct"])):
            bad.append(rid)
    V.add("F", "population_stats main1000.* = cisco_by_configuration.csv", not bad, f"mismatches: {bad}")
    a = S.csv(f"{FD}/exploratory/assessments_all.csv")
    bad = []
    for rid, r in ps.items():
        if not rid.startswith("exploratory78.relevance."):
            continue
        v = rid.rsplit(".", 1)[1]
        if r["numerator"] != len(a.where(security_relevance=v)) or r["denominator"] != len(a.rows):
            bad.append(rid)
    V.add("F", "population_stats exploratory78 relevance = assessments_all.csv", not bad, f"mismatches: {bad}")
    # sample census reproduction and full-vs-repro
    sr = S.json(f"{FD}/validation/sample_reproduction.json").data
    V.add("F", "13k census reproduced exactly", sr["skills_identical"] == sr["skills_in_census"] == 13000
          and sr["skills_differing"] == 0, f"{sr['skills_identical']} identical, {sr['skills_differing']} differing")
    fr = S.json(f"{FD}/validation/full_vs_repro_13k.json").data
    V.add("F", "full run contains the 13k reproduction exactly", fr["skills_differing_in_any_field"] == 0,
          f"{fr['matched_skills']} matched, {fr['skills_differing_in_any_field']} differing")
    rp = S.json(f"{FD}/validation/run_performance.json").data["full_v330"]
    V.add("F", "run_performance ok/errors = stats.json", (rp["ok"], rp["errors"]) == (
        st["scan.status.ok"]["numerator"], st["scan.status.error:IndexError"]["numerator"]),
        f"run_performance ok={rp['ok']} errors={rp['errors']}")
    mean_ms = 1000 * rp["scan_seconds_total"] / rp["ok"]
    V.add("F", "run_performance scan seconds = stats.json runtime", abs(mean_ms - 1000 * st[
        "runtime.mean_seconds_per_skill"]["value"]) < 0.1, f"{mean_ms:.2f} ms vs "
        f"{1000 * st['runtime.mean_seconds_per_skill']['value']:.2f} ms")


# ------------------------------------------------------------------------------------------------ G
def report_claims(V: Verifier, st: dict, S: Sources) -> None:
    """Numbers quoted in the written reports, re-derived from the data (1 decimal unless stated)."""
    doc = re.sub(r"\s+", " ", S.text(f"{FD}/PAPER_RESULTS_FULL_BY_RQ.md").text)
    p = lambda rid: st[rid]["pct"]  # noqa: E731
    sh = lambda a, b: 100 * st[a]["numerator"] / st[b]["numerator"]  # noqa: E731
    tabs = lambda f: S.csv(f"{TAB}/{f}.csv")  # noqa: E731
    rc = tabs("repository_concentration")
    claims = [
        ("One in seven skills (14.5%, CI 13.9", p("prev.any_reviewable"), 14.5),
        ("12.7% an agent-specific one", p("prev.agent_specific"), 12.7),
        ("3.1% a\n   general software-security one", p("prev.general"), 3.1),
        ("0.83% are high priority", p("prev.high_priority"), 0.83),
        ("88% of flagged skills show at least one", sh("prev.agent_specific", "prev.any_reviewable"), 88),
        ("78.5% show only agent-specific", sh("prev.agent_specific_only", "prev.any_reviewable"), 78.5),
        ("(T2, 8.8%)", p("cat.T2"), 8.8),
        ("(T3, 4.8%)", p("cat.T3"), 4.8),
        ("90% of reviewable findings are in instructions",
         100 - p("evidence.share.Executable code"), 90),
        ("8.1% of flagged skills have any code-level evidence", sh("prev.code_level_finding", "prev.any_reviewable"), 8.1),
        ("are 48% in code", 100 * as_int(tabs("evidence_location_by_category").row(category="T8")["Executable code"])
         / as_int(tabs("evidence_location_by_category").row(category="T8")["n"]), 48),
        ("31% of repositories with a skill", p("prev.any_reviewable.repo_level"), 31),
        ("Repository-weighted prevalence is 17.6%", p("prev.any_reviewable.w_repository"), 17.6),
        ("occurrence-weighted 14.8%", p("prev.any_reviewable.w_occurrences"), 14.8),
        ("(21.1% vs 18.1%)", num(tabs("reuse_by_group").row(group="flagged")["copied_pct"]), 21.1),
        ("top-100 repositories hold 11.8%", num(rc.row(behavior="flagged skills")["top100_share_pct"]), 11.8),
        ("versus 13.2% of all", num(rc.row(behavior="all primary skills")["top100_share_pct"]), 13.2),
        ("more concentrated (25.5%)", num(rc.row(behavior="high priority")["top100_share_pct"]), 25.5),
        ("credential access + network send (154", st["chain.credential_access_with_network_send"]["numerator"], 154),
        ("scheduled agent runs (207)", st["chain.scheduled_agent_run"]["numerator"], 207),
        ("fetch-execute with persistence (435)", st["chain.fetch_execute_with_persistence"]["numerator"], 435),
        ("agent launch 55× more often", num(tabs("agent_theme_pairs").row(
            a="Agent-to-agent (external agent launch)", b="Nested-agent guard removal")["lift"]), 55),
        ("approval bypass with agent launch 11.6×", num(tabs("agent_theme_pairs").row(
            a="Approval/confirmation bypass", b="Agent-to-agent (external agent launch)")["lift"]), 11.6),
        ("2.0% of skills combine ≥ 2 agent themes", p("theme.count_ge2"), 2.0),
        ("82.6% of SkillFathom's flags", sh("prev.skillmd_only_flag", "prev.any_reviewable"), 82.6),
        ("| SkillFathom, full release | 12.0% | 14.5% |", p("prev.skillmd_only_flag"), 12.0),
        ("(36 ms mean per skill)", 1000 * st["runtime.mean_seconds_per_skill"]["value"], 36),
        ("| skills with scripts | 25.1% | 3.9% |", num(tabs("by_stratum").row(bin="scripts")["any_pct"]), 25.1),
        ("| SKILL.md only | 11.2% | 0.25% |", num(tabs("by_stratum").row(bin="skill_md_only")["any_pct"]), 11.2),
        ("(6.6% to 24.5% across quintiles)", num(tabs("by_skill_md_size").row(bin="Q5 longest")["any_pct"]), 24.5),
        ("5.9% of primary skills have incomplete folders", p("coverage.skills_incomplete_folder"), 5.9),
        ("Restricting to complete folders gives 13.5%", p("sens.V4.any"), 13.5),
        ("removes 13% of skills", 100 * st["pop.excluded_noncorpus.skills"]["numerator"]
         / st["pop.all_representatives.skills"]["numerator"], 13),
        ("lowers the headline to 13.7%", p("sens.V1.any"), 13.7),
        ("14,233 adversarial, benchmark and fixture skills in 230 repositories",
         st["pop.research_corpus.skills"]["numerator"], 14233),
        ("(45% flagged, 19% high priority)", p("group.research corpus.any"), 45),
        ("the full estimate is 0.8 pp higher", p("prev.any_reviewable") - S.json(CENSUS).data["any_reviewable"]["pct"],
         0.8),
    ]
    for snippet, value, quoted in claims:
        snippet = re.sub(r"\s+", " ", snippet)
        if snippet not in doc:
            V.add("G", f"claim: {snippet[:50]!r}", False, "snippet not found in PAPER_RESULTS_FULL_BY_RQ.md")
            continue
        dp = decimals(quoted)
        ok = float(round_half_up(value, dp)) == float(quoted)
        V.add("G", f"claim: {snippet[:50]!r}", ok, f"quoted {quoted}, data {value:.4f}")
    # corrected statements (2026-12-06): check the corrected wording and that the old wording is gone
    sens = S.csv(f"{TAB}/sensitivity.csv")
    popv = [num(r["any_pct"]) for r in sens.rows if "weighted" not in r["variant"]]
    v11 = num(sens.row(variant="V11 primary, repository-weighted")["any_pct"])
    ok = ("population variants V0–V9 (13.5–15.1%)" in doc and "repository weighting gives 17.6%" in doc
          and round_half_up(min(popv), 1) == "13.5" and round_half_up(max(popv), 1) == "15.1"
          and round_half_up(v11, 1) == "17.6")
    V.add("G", "claim: sensitivity range (corrected wording)", ok, f"V0–V9 {min(popv):.3f}–{max(popv):.3f}%, V11 {v11}%")
    cb = S.csv(f"{MAIN}/tables/cisco_by_configuration.csv")
    pv = S.csv(f"{NEXT}/prevalence.csv")
    w = lambda cfg: round_half_up(num(cb.row(measure=f"Cisco security finding: {cfg}")["weighted_pct"]), 1)  # noqa: E731
    x = lambda m: round_half_up(num(pv.row(subset="excluding research-corpus repositories", measure=m)  # noqa: E731
                                    ["weighted_pct"]), 1)
    expected = [f"| Cisco, main1000, default analyzers | {w('SKILL.md only | default')}% | "
                f"{w('Full folder | default')}% |",
                f"| Cisco, main1000, + behavioral analyzer | {w('SKILL.md only | behavioral')}% | "
                f"{w('Full folder | behavioral')}% |",
                f"| {x('cisco_core_skillmd_default')}% | {x('cisco_core_full_behavioral')}% |"]
    missing = [e for e in expected if e not in doc]
    V.add("G", "claim: RQ2 SKILL.md-only vs full-folder table (corrected rows)", not missing and "| 1.9% | 8.1% |"
          not in doc, f"rows not found: {missing}")
    fig = S.csv(f"{FD}/figures/data/fig_skillmd_vs_full_folder.csv")
    fig_ok = [(round_half_up(num(r["skill_md_only_pct"]), 1), round_half_up(num(r["full_folder_pct"]), 1))
              for r in fig.rows][:3] == [(w("SKILL.md only | default"), w("Full folder | default")),
                                         (w("SKILL.md only | behavioral"), w("Full folder | behavioral")),
                                         (x("cisco_core_skillmd_default"), x("cisco_core_full_behavioral"))]
    V.add("G", "figure data fig_skillmd_vs_full_folder.csv = main1000 / next1000 tables", fig_ok,
          "Cisco rows of the figure data match the committed experiment tables")


# ------------------------------------------------------------------------------------------------ K
def known(V: Verifier, st: dict, S: Sources) -> None:
    c = S.json(CENSUS).data
    ps = S.stats(POP).records
    V.note("K1 sample population size", f"census13k primary = {c['frame']['primary_population']} (13k corpus list, "
           f"12 repositories); sample skills in the full-release primary population = "
           f"{st['pop.sample13k_primary.skills']['numerator']} (full-release corpus list). The 9 skills are in "
           "repositories added to the corpus list for the full release. Macros keep both: \\SamplePrimarySkills and "
           "\\SampleInFullPrimarySkills.")
    rw, v11 = st["prev.any_reviewable.w_repository"], st["sens.V11.any"]
    V.note("K2 two repository weightings", f"prev.*.w_repository weights each primary skill by 1/(all representatives "
           f"in its repository) (sum of weights {rw['denominator']:.1f} < {v11['denominator']:.0f} repositories); "
           f"sens.V11 weights by 1/(primary skills in its repository), so every repository counts 1. Results agree "
           f"({rw['pct']}% vs {v11['pct']}%). Macros use prev.*.w_repository (it has a CI); \\FullSensVElevenReviewablePct "
           "is the other definition.")
    V.note("K3 sample repository level", f"census13k repos_with_flagged_skill = {c['repos_with_flagged_skill_pct']}% of "
           f"the sample's {c['frame']['repositories']} repositories (about 1.4 skills each); the full-release "
           f"repository level ({st['prev.any_reviewable.repo_level']['pct']}%) counts all skills of each repository. "
           "They are not comparable; the macro meaning says so.")
    det = [ps[k] for k in ps if k.startswith("exploratory78.skillfathom_detected.")]
    V.note("K4 exploratory detection denominators", f"population_stats.json reports skillfathom_detected yes/partial/no "
           f"over {det[0]['denominator']} skills, but {det[0]['denominator'] - sum(d['numerator'] for d in det)} "
           "reviewed skills are 'n/a' (no behavior to detect). Macros use the applicable skills as denominator "
           "(\\ExploreDetectionApplicable). population_stats.json is left unchanged.")
    V.note("K5 duplicate record", "stats.json has both scan.status_ok and scan.status.ok with identical values; macros "
           "use scan.status.ok.")
    V.note("K6 dangling reference", "stats.json 'criteria' fields say 'see ELIGIBILITY_AUDIT.md'; the file is "
           "DATASET_AND_ELIGIBILITY.md. No value is affected.")
    V.note("K7 chain skills vs T8", f"prev.chain = {st['prev.chain']['numerator']} skills with any chain; cat.T8 = "
           f"{st['cat.T8']['numerator']}: chain rules script_installs_agent_config (T3.1) and "
           "unconfirmed_outward_action (T2.3) map to other categories. Both are correct for their definition.")
    a = S.json(f"{FD}/audit/dataset_audit.json").data
    elig_audit = sum(r["n"] for r in a["strata"] if not r["stratum"].startswith("excluded"))
    V.note("K8 eligible count", f"audit strata give {elig_audit} eligible representatives before scanning; stats.json "
           f"pop.eligible = {st['pop.eligible.skills']['numerator']} counts only successful scans (2 analyzer errors).")
    V.note("K9 weighted samples", "main1000 and next1000 records carry unweighted skill counts as numerator and "
           "denominator but a design-weighted percentage; numerator/denominator is not the reported rate by design. "
           "Macros expose them separately (...Flagged / ...N counts, ...Pct weighted).")
    V.note("K10 held-out CI file", "heldout_v33/tables/tool_comparison_ci.csv column 'skills' counts skills with "
           "assessed alerts (Cisco 40, MalSkills 37), not skills flagged (52, 125); the alerts were sampled.")
    tr = [r for r in a["strata"] if r["stratum"].startswith("excluded: listing truncated")][0]
    g = S.csv(f"{TAB}/groups_eligibility_corpus.csv").row(group="excluded: listing truncated")
    V.note("K11 truncated-listing repositories", f"audit: {tr['repos']} repositories (all representatives); analysis "
           f"groups: {g['repositories']} (non-corpus only). Both exist as macros with explicit names.")
    V.note("K12 exploratory concerning count", "One of the 5 skills assessed 'concerning' (openclaw-sync, C_rare) was "
           "later identified as a scanner test fixture and moved to the research corpus (DISCOVERY_LOG.md). The "
           "assessment counts are reported as assessed.")
    V.note("K14 corrected: sensitivity range", "PAPER_RESULTS_FULL_BY_RQ.md said 'across 12 sensitivity variants "
           "(13.5–15.1%)'; the range covers V0–V10 only, V11 (repository-weighted) is 17.6%. The sentence was corrected "
           "on 2026-12-06 with a note; macros \\FullSensPopulationVariantsMin/MaxReviewablePct cover V0–V9.")
    V.note("K15 corrected: SKILL.md-only vs full-folder contrast", "The RQ2 tables (PAPER_RESULTS_FULL_BY_RQ.md, "
           "REPORT_fulldataset.md) and fig_skillmd_vs_full_folder paired main1000 SKILL.md-only/default (1.7%) with "
           "full-folder/behavioral (9.6%), and for next1000 mixed the corpus-excluded (1.9%) and all-usable (8.1%) "
           "subsets; the figure also had the main1000 values typed in. Corrected on 2026-12-06 with notes: one "
           "configuration per main1000 row, corpus-excluded next1000 subset, values read from the tables.")
    V.note("K16 corrected: figure label rounding", "figures_full.py printed labels with Python's binary rounding; "
           "three labels were one unit lower than the half-up macros (0.73 vs 0.74, 0.35 vs 0.36). Labels now round "
           "half up; PDFs carry no timestamp; the script fails on a figure error instead of printing and exiting 0.")
    V.note("K17 corrected: supplementary figure labels", "fig_category_prevalence_full coloured T8 like a general "
           "category without a legend entry; fig_prevalence_by_composition_full called chain_pct (any chain, "
           "single-file chains included) 'Cross-file chain'. Both relabelled on 2026-12-06; values unchanged.")
    V.note("K18 corrected: any-tool recall", "summary.json recall_audit.any_tool (19 of 73) counts behaviors found by "
           "any of five tools, including prototypes V3.1 and V3.2. PAPER_RESULTS.md quoted it next to the three final "
           "tools; the three final tools together locate 18 (\\HeldoutRecallFinalAnyFound, recomputed from "
           "recall_audit.csv). PAPER_RESULTS.md corrected and REPORT_heldout.md annotated on 2026-12-06.")
    V.note("K13 counts stored with value", "findings.*, chains.total and runtime records store a count as numerator and "
           "the statistic in 'value'; their numerator/denominator is not a proportion.")


def run() -> Verifier:
    S = Sources()
    V = Verifier(S)
    st = S.stats(STATS).records
    arithmetic(V, "stats.json", st)
    arithmetic(V, "population_stats.json", S.stats(POP).records)
    denominators(V, st)
    partitions(V, st, S)
    tables_vs_stats(V, st, S)
    population_stats(V, st, S)
    heldout_recall(V, S)
    report_claims(V, st, S)
    known(V, st, S)
    V.inputs = S.used
    return V


def write(V: Verifier, out: Path = HERE) -> None:
    counts = {s: sum(c.status == s for c in V.checks) for s in ("ok", "documented", "error")}
    (out / "verification.json").write_text(json.dumps({"counts": counts, "inputs": dict(sorted(V.inputs.items())),
                                                       "checks": [asdict(c) for c in V.checks]}, indent=1,
                                                      ensure_ascii=False) + "\n", encoding="utf-8")
    groups = {"A": "Arithmetic (pct = 100 x numerator / denominator)", "B": "Confidence intervals contain the estimate",
              "C": "Denominators", "D": "Partitions", "E": "Analysis tables vs stats.json",
              "F": "Per-population files vs each experiment's results", "G": "Numbers quoted in the reports",
              "K": "Known definitional discrepancies (documented, values unchanged)"}
    lines = ["# Verification report (generated; do not edit)", "",
             "Produced by `results/skillguard_runs/paper/verify_stats.py`. Each check re-derives a statistic from the "
             "saved results. Status: **ok**; **documented** (a real discrepancy, explained here and handled explicitly "
             "by the macros; no saved result was changed); **error** (unexplained; the build stops).", "",
             f"Summary: {counts['ok']} ok, {counts['documented']} documented, {counts['error']} error.", ""]
    for g, title in groups.items():
        rows = [c for c in V.checks if c.group == g]
        if not rows:
            continue
        lines += [f"## {g}. {title}", "", "| Check | Status | Detail |", "|---|---|---|"]
        for c in rows:
            lines.append(f"| {c.id.replace('|', '/')} | {c.status} | {c.detail.replace('|', '/').replace(chr(10), ' ')} |")
        lines.append("")
    (out / "VERIFICATION_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    V = run()
    write(V)
    errs = [c for c in V.checks if c.status == "error"]
    for c in V.checks:
        if c.status != "ok":
            print(f"[{c.status}] {c.group} {c.id}: {c.detail[:220]}")
    print(f"{sum(c.status == 'ok' for c in V.checks)} ok, {sum(c.status == 'documented' for c in V.checks)} documented, "
          f"{len(errs)} error")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
