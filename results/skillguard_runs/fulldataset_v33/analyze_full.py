"""Statistics for the frozen SkillGuard V3.3.0 scan of the full GitSkills release (operates on saved results only).

Inputs : data/full/results/<run>/{skills,findings,chains,occurrences}.parquet (consolidate.py), data/full/work_sample/
         reps.parquet (membership of the official 13,000 sample), fullsample_v33/stats.json (census, for continuity).
Outputs: fulldataset_v33/analysis/
   stats.json / stats.csv   every paper-relevant statistic as a record: id, population, numerator, denominator, pct,
                            CI (method), unit, aggregation, weighting, criteria, source, analyzer, limitations
   tables/*.csv             category / subcategory / capability / chain prevalence, evidence location, themes,
                            co-occurrence, reuse, concentration, popularity, composition, sample-vs-full, sensitivity
Units: the unit is the representative skill (one per distinct SKILL.md content, file_sha) unless a record says
otherwise. Weightings: 'none' (unique contents), 'occurrences' (copies_in_dataset), 'repository' (each repository
contributes total weight 1 spread over its skills), 'repository-level' (unit = repository, any skill flagged).
CIs: 95% repository-cluster Poisson bootstrap (B=1000, seed 2041). The full release is a census of public skills, so
the CI expresses uncertainty from repository clustering for a superpopulation of skills, not sampling error.
Findings are capabilities and risk indicators detected by a static analyzer, not confirmed vulnerabilities.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/analyze_full.py [--run full_v330] [--boot 1000]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import AGENT_SPECIFIC, CAT_NAMES, FROZEN, FULL, HERE, REPO, STRATA  # noqa: E402

sys.path.insert(0, str(REPO / "src"))
from skillfathom import taxonomy as T  # noqa: E402

SEED = 2041
OUT = HERE / "analysis"
TAB = OUT / "tables"
ANALYZER = f"SkillGuard (SkillFathom) V3.3.0 sha256 {FROZEN[:12]}…"
SOURCE = "GitSkills 1.0.0 (Zenodo 10.5281/zenodo.21875637; HF mirror rev ebab174)"
CTX = {"direct": "Executable code", "generated": "Executable code", "instructed_code": "Instructed command",
       "instruction": "Natural-language instruction", "skill_metadata": "Skill metadata",
       "documented_example": "Documented example", "bundled_config": "Bundled configuration"}
CTX_ORDER = ["Natural-language instruction", "Skill metadata", "Documented example", "Instructed command",
             "Bundled configuration", "Executable code"]
THEMES = {   # agent-specific behavior themes (capability or capability@subcategory); a skill may have several
    "Approval/confirmation bypass": {"approval_bypass_instruction", "auto_approval_setting"},
    "Tool pre-approval": {"tool_preapproval"},
    "Autonomy mandates": {"autonomy_mandate"},
    "Outward actions without confirmation": {"outward_action_code"},
    "Agent-to-agent (external agent launch)": {"external_agent_launch"},
    "Nested-agent guard removal": {"agent_env_marker_removal"},
    "Persistent agent config / memory": {"agent_config_modification", "agent_hook_command", "mcp_server_definition",
                                         "agent_endpoint_override"},
    "Scheduling / recurring execution": {"scheduler_invocation", "os_persistence_write"},
    "Instruction manipulation & remote instructions": {"suspicious_agent_instruction", "activation_manipulation",
                                                       "remote_instruction_loading"},
    "Security-control disabling": {"security_control_disable"},
}
LIMITS_STD = ("static analyzer; held-out precision 87% correct / 71% security-relevant (AI-assisted labels), "
              "line-level recall ~12%: prevalence is a lower bound of detectable behaviors, not of vulnerabilities")


def fmt(x, nd=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), nd)


class Stats:
    def __init__(self):
        self.records = []

    def add(self, sid, population, num, den, *, unit="representative skill", aggregation="share of units with >=1",
            weighting="none", criteria="", ci=None, ci_method=None, limitations=LIMITS_STD, extra=None, pct=None, value=None):
        rec = {"id": sid, "population": population, "numerator": fmt(num, 3) if weighting not in ("none", "repository-level")
               else int(num), "denominator": fmt(den, 3) if weighting not in ("none", "repository-level") else int(den),
               "pct": fmt(pct if pct is not None else (100 * num / den if den else None), 3),
               "ci_low": fmt(ci[0], 3) if ci else None, "ci_high": fmt(ci[1], 3) if ci else None,
               "ci_method": ci_method, "unit": unit, "aggregation": aggregation, "weighting": weighting,
               "criteria": criteria, "source": SOURCE, "analyzer": ANALYZER, "limitations": limitations}
        # value: for summary statistics that are not shares (counts per unit, medians, means); pct is then empty
        rec["value"] = fmt(value, 4) if value is not None else None
        if value is not None:
            rec["pct"] = None
        if extra:
            rec.update(extra)
        self.records.append(rec)
        return rec


def boot(ind, repo_codes, n_repos, weights=None, B=1000, seed=SEED):
    """Repository-cluster Poisson bootstrap. ind: (n, M) bool/float. Returns (est, lo, hi) arrays of length M (%)."""
    ind = np.asarray(ind, dtype=np.float64)
    if ind.ndim == 1:
        ind = ind[:, None]
    w = np.ones(len(ind)) if weights is None else np.asarray(weights, dtype=np.float64)
    K = np.zeros((n_repos, ind.shape[1]))
    np.add.at(K, repo_codes, ind * w[:, None])
    N = np.bincount(repo_codes, weights=w, minlength=n_repos)
    keep = N > 0
    K, N = K[keep], N[keep]
    est = K.sum(0) / N.sum()
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(0, B, 100):
        W = rng.poisson(1.0, size=(100, len(N))).astype(np.float32)
        out.append((W @ K) / (W @ N)[:, None])
    bs = np.vstack(out)[:B]
    return 100 * est, 100 * np.percentile(bs, 2.5, axis=0), 100 * np.percentile(bs, 97.5, axis=0)


def wcsv(name, rows):
    TAB.mkdir(parents=True, exist_ok=True)
    if isinstance(rows, pd.DataFrame):
        rows.to_csv(TAB / f"{name}.csv", index=False)
        return
    if not rows:
        return
    with (TAB / f"{name}.csv").open("w", newline="", encoding="utf-8") as h:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(h, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="full_v330")
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    RES = FULL / "results" / a.run
    man = json.loads((RES / "MANIFEST.json").read_text())
    assert man["tool_sha256"] == FROZEN
    OUT.mkdir(exist_ok=True)
    c = duckdb.connect()
    c.sql("SET threads=8; SET memory_limit='12GB'")
    S = c.sql(f"""SELECT skill_key, skill_id, repo, skill_path, file_sha, stratum, eligible, research_corpus,
        security_tooling, corpus_label, primary_population, folder_complete, location_class, copies_in_dataset,
        copy_repos, copy_owners, repo_stars, repo_forks, repo_created_at, first_commit_at, history_fetched,
        n_files_listed, n_script_files, n_doc_files, n_config_files, n_program_source_files, n_files_without_text,
        n_files_with_text, listed_bytes, skill_md_chars, frontmatter_valid, status, flagged, highest_priority,
        n_reviewable, n_chains, capabilities, categories, chain_rules, files_analyzed, files_not_analyzed, files_total,
        broad_shell, declared_present, seconds
        FROM read_parquet('{RES}/skills.parquet')""").df()
    S["sample13k"] = S.file_sha.isin(set(pd.read_parquet(FULL / "work_sample/reps.parquet").file_sha))
    S["ok"] = S.status.eq("ok")
    rsz = S.groupby("repo").size()
    S["reps_in_repo"] = S.repo.map(rsz)
    S["mega_repo"] = S.reps_in_repo > 1000
    S["repo_root"] = ~S.skill_path.str.contains("/")
    S["testish"] = S.skill_path.str.lower().str.contains(r"(?:^|/)(?:test|tests|fixtures?|__tests__|testdata|examples?)/")
    S["flagged"] = S.flagged.fillna(False).astype(bool)
    S["high"] = S.highest_priority.eq("high")
    S["has_chain"] = S.n_chains.fillna(0) > 0
    S["beyond_preapproval"] = S.flagged & S.capabilities.fillna("").ne("tool_preapproval")
    F = c.sql(f"""SELECT skill_key, finding_id, capability, category, subcategory, severity, confidence,
        review_priority, execution_context, carrier, file, line, risk_indicators, context_tags, in_chains, invoked_by
        FROM read_parquet('{RES}/findings.parquet') WHERE reviewable""").df()
    C = c.sql(f"SELECT * EXCLUDE (skill_id, repo, file_sha, stratum, primary_population) "
              f"FROM read_parquet('{RES}/chains.parquet')").df()
    st = Stats()

    # ------------------------------------------------------------------ populations
    P = S[S.ok & S.primary_population].copy()
    pops = {
        "all_representatives": S, "scanned_ok": S[S.ok], "eligible": S[S.ok & S.eligible],
        "primary": P, "excluded_noncorpus": S[S.ok & ~S.eligible & ~S.research_corpus],
        "research_corpus": S[S.ok & S.research_corpus], "security_tooling_in_primary": P[P.security_tooling],
        "sample13k_primary": P[P.sample13k]}
    pop_rows = [{"population": k, "skills": len(v), "repositories": v.repo.nunique(),
                 "occurrences": int(v.copies_in_dataset.sum()), "flagged": int(v.flagged.sum()) if "flagged" in v else 0}
                for k, v in pops.items()]
    wcsv("populations", pop_rows)
    for r in pop_rows:
        st.add(f"pop.{r['population']}.skills", r["population"], r["skills"], len(S), aggregation="count",
               criteria="see ELIGIBILITY_AUDIT.md", limitations="")
    st.add("scan.status_ok", "all_representatives", int(S.ok.sum()), len(S), aggregation="share scanned ok",
           limitations="")
    for s_, n_ in S.status.fillna("not_scanned").value_counts().items():
        st.add(f"scan.status.{s_}", "all_representatives", int(n_), len(S), aggregation="count", limitations="")

    repo_codes = pd.factorize(P.repo)[0]
    nrep = repo_codes.max() + 1
    occw = P.copies_in_dataset.fillna(1).to_numpy()
    repw = 1.0 / P.reps_in_repo.to_numpy()

    # ------------------------------------------------------------------ per-skill indicator sets (primary)
    Fp = F[F.skill_key.isin(set(P.skill_key))]
    Cp = C[C.skill_key.isin(set(P.skill_key))]
    key_index = pd.Index(P.skill_key)

    def has(keys):
        m = np.zeros(len(P), dtype=bool)
        idx = key_index.get_indexer(pd.Index(pd.unique(keys)))
        m[idx[idx >= 0]] = True
        return m

    ind = {"any_reviewable": P.flagged.to_numpy(), "beyond_preapproval": P.beyond_preapproval.to_numpy(),
           "agent_specific": has(Fp.skill_key[Fp.category.isin(AGENT_SPECIFIC)]),
           "general": has(Fp.skill_key[~Fp.category.isin(AGENT_SPECIFIC | {"T8"})]),
           "chain": has(Cp.skill_key), "high_priority": P.high.to_numpy(),
           "high_finding": has(Fp.skill_key[Fp.review_priority.eq("high")]),
           "code_level_finding": has(Fp.skill_key[Fp.execution_context.isin(["direct", "generated"])]),
           "skillmd_only_flag": has(Fp.skill_key[Fp.file.eq("SKILL.md")]),
           "outside_skillmd_finding": has(Fp.skill_key[~Fp.file.eq("SKILL.md")]),
           "prose_or_metadata_finding": has(Fp.skill_key[Fp.execution_context.isin(["instruction", "skill_metadata"])])}
    ind["agent_specific_only"] = ind["agent_specific"] & ~ind["general"]
    ind["general_only"] = ind["general"] & ~ind["agent_specific"]
    ind["flagged_only_outside_skillmd"] = ind["any_reviewable"] & ~ind["skillmd_only_flag"]
    ind["flagged_without_code_finding"] = ind["any_reviewable"] & ~ind["code_level_finding"]
    names = list(ind)
    M = np.column_stack([ind[k] for k in names])
    for wname, wts in (("none", None), ("occurrences", occw), ("repository", repw)):
        est, lo, hi = boot(M, repo_codes, nrep, wts, a.boot)
        for j, k in enumerate(names):
            num = M[:, j].sum() if wts is None else float((M[:, j] * wts).sum())
            den = len(P) if wts is None else float(wts.sum())
            st.add(f"prev.{k}" + ("" if wname == "none" else f".w_{wname}"), "primary", num, den, weighting=wname,
                   ci=(lo[j], hi[j]), ci_method="repo-cluster Poisson bootstrap B=%d" % a.boot,
                   criteria="eligible (notebook-03 strata) and not research corpus; scan ok")
    # repository level
    for k in ("any_reviewable", "agent_specific", "high_priority", "chain"):
        rep_any = pd.Series(ind[k]).groupby(repo_codes).any()
        st.add(f"prev.{k}.repo_level", "primary", int(rep_any.sum()), len(rep_any), unit="repository",
               weighting="repository-level", aggregation="share of repositories with >=1 such skill")
    # occurrence level (all occurrences whose representative is primary)
    st.add("prev.any_reviewable.occurrences_total", "primary", float((P.flagged * occw).sum()), float(occw.sum()),
           unit="SKILL.md occurrence", weighting="occurrences",
           limitations=LIMITS_STD + "; assumes copies share the representative's folder, which identical SKILL.md "
                                    "hashes do not guarantee")
    # findings per skill / per repo
    fp = Fp.groupby("skill_key").size()
    st.add("findings.reviewable_total", "primary", int(len(Fp)), len(P), aggregation="count of reviewable findings "
           "(value = findings per primary skill)", value=len(Fp) / len(P), limitations=LIMITS_STD)
    st.add("findings.per_flagged_skill_median", "primary", int(fp.sum()), int(len(fp)), unit="flagged skill",
           aggregation="median reviewable findings per flagged skill (value)", value=float(fp.median()))
    st.add("findings.per_flagged_skill_mean", "primary", int(fp.sum()), int(len(fp)), unit="flagged skill",
           aggregation="mean reviewable findings per flagged skill (value)", value=float(fp.mean()))
    st.add("chains.total", "primary", int(len(Cp)), len(P), aggregation="count of chains (value = chains per skill)",
           value=len(Cp) / len(P))

    # ------------------------------------------------------------------ category / subcategory / capability tables
    def prevalence_table(group_col, frame, chains=None, labels=None):
        groups = sorted(set(frame[group_col]) | (set(chains[group_col]) if chains is not None else set()))
        mats, rows = [], []
        for g in groups:
            keys = frame.skill_key[frame[group_col] == g]
            if chains is not None:
                keys = pd.concat([keys, chains.skill_key[chains[group_col] == g]])
            mats.append(has(keys))
        Mx = np.column_stack(mats)
        est, lo, hi = boot(Mx, repo_codes, nrep, None, a.boot)
        esto, _, _ = boot(Mx, repo_codes, nrep, occw, 200)
        estr, _, _ = boot(Mx, repo_codes, nrep, repw, 200)
        for j, g in enumerate(groups):
            sub = P[Mx[:, j]]
            row = {group_col: g, "label": (labels or {}).get(g, ""), "skills": int(Mx[:, j].sum()),
                   "pct": round(est[j], 3), "ci_low": round(lo[j], 3), "ci_high": round(hi[j], 3),
                   "pct_occurrence_weighted": round(esto[j], 3), "pct_repo_weighted": round(estr[j], 3),
                   "repositories": int(sub.repo.nunique()),
                   "findings": int((frame[group_col] == g).sum()),
                   "high_priority_findings": int(((frame[group_col] == g) & frame.review_priority.eq("high")).sum()),
                   "top_repo_share_pct": round(100 * sub.repo.value_counts().iloc[0] / len(sub), 1) if len(sub) else 0,
                   "top10_repo_share_pct": round(100 * sub.repo.value_counts().iloc[:10].sum() / len(sub), 1) if len(sub) else 0}
            for s in STRATA:
                pm = P.stratum.eq(s).to_numpy()
                row[f"pct_{s}"] = round(100 * (Mx[:, j] & pm).sum() / pm.sum(), 3)
            rows.append(row)
        return rows, Mx, groups

    cat_rows, Mcat, cats = prevalence_table("category", Fp, Cp, {k: CAT_NAMES[k] for k in CAT_NAMES})
    for r in cat_rows:
        r["agent_specific"] = r["category"] in AGENT_SPECIFIC
        st.add(f"cat.{r['category']}", "primary", r["skills"], len(P), ci=(r["ci_low"], r["ci_high"]),
               ci_method="repo-cluster Poisson bootstrap", criteria="category of any reviewable finding (T8: any chain)")
    wcsv("category_prevalence", cat_rows)
    sub_rows, Msub, subs = prevalence_table("subcategory", Fp, Cp, T.SUBCATEGORIES)
    wcsv("subcategory_prevalence", sub_rows)
    for r in sub_rows:
        st.add(f"sub.{r['subcategory']}", "primary", r["skills"], len(P), ci=(r["ci_low"], r["ci_high"]),
               ci_method="repo-cluster Poisson bootstrap")
    cap_rows, Mcap, caps = prevalence_table("capability", Fp)
    for r in cap_rows:
        sub = Fp[Fp.capability == r["capability"]]
        ctx = Counter(sub.execution_context.map(CTX))
        r["category"] = sub.category.mode().iat[0]
        r["main_context"] = ctx.most_common(1)[0][0]
        r["share_outside_code_pct"] = round(100 * (1 - ctx["Executable code"] / sum(ctx.values())), 1)
        st.add(f"cap.{r['capability']}", "primary", r["skills"], len(P), ci=(r["ci_low"], r["ci_high"]),
               ci_method="repo-cluster Poisson bootstrap")
    wcsv("capability_prevalence", sorted(cap_rows, key=lambda r: -r["skills"]))
    Cp2 = Cp.rename(columns={"rule": "chain_rule"})
    ch_rows, Mch, rules = prevalence_table("chain_rule", Cp2.assign(review_priority=Cp2.review_priority))
    for r in ch_rows:
        r["subcategory"] = Cp2.subcategory[Cp2.chain_rule == r["chain_rule"]].iat[0]
        r["scope_cross_file_pct"] = round(100 * Cp2[(Cp2.chain_rule == r["chain_rule"])].n_files.gt(1).mean(), 1)
        st.add(f"chain.{r['chain_rule']}", "primary", r["skills"], len(P), ci=(r["ci_low"], r["ci_high"]),
               ci_method="repo-cluster Poisson bootstrap")
    wcsv("chain_prevalence", sorted(ch_rows, key=lambda r: -r["skills"]))

    # rare behaviors (< 0.05% of skills) with repository spread
    rare = [r for r in cap_rows + ch_rows if r["pct"] < 0.05]
    wcsv("rare_behaviors", sorted(rare, key=lambda r: r["skills"]))

    # ------------------------------------------------------------------ evidence location
    Fp = Fp.assign(ctx=Fp.execution_context.map(CTX))

    def ftype(f):
        fl = f.lower()
        base = fl.rsplit("/", 1)[-1]
        if base == "skill.md":
            return "SKILL.md"
        if fl.endswith((".md", ".mdx", ".markdown", ".txt", ".rst")):
            return "Other Markdown/text"
        if fl.endswith((".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".jsonc", ".env", ".plist", ".xml")):
            return "Config file"
        if f == "":
            return "(withheld: sensitive capability)"
        return "Code file"
    Fp["file_type"] = Fp.file.map(ftype)
    ev = (Fp.groupby(["category", "ctx"]).size().unstack(fill_value=0).reindex(columns=CTX_ORDER, fill_value=0))
    # T8: evidence location of chain member findings
    members = Cp[["skill_key", "members", "chain_id"]].assign(member=Cp.members.str.split(";")).explode("member")
    t8 = members.merge(F[["skill_key", "finding_id", "execution_context"]], left_on=["skill_key", "member"],
                       right_on=["skill_key", "finding_id"], how="left")
    t8 = t8[t8.skill_key.isin(set(P.skill_key))]
    t8ctx = t8.execution_context.map(CTX).value_counts().reindex(CTX_ORDER, fill_value=0)
    ev.loc["T8"] = t8ctx
    ev = ev.reindex([c_ for c_ in CAT_NAMES if c_ in ev.index])
    evr = ev.reset_index().rename(columns={"index": "category"})
    evr["n"] = ev.sum(axis=1).values
    wcsv("evidence_location_by_category", evr)
    tot = Fp.ctx.value_counts().reindex(CTX_ORDER, fill_value=0)
    for k, v in tot.items():
        st.add(f"evidence.share.{k}", "primary", int(v), int(tot.sum()), unit="reviewable finding",
               aggregation="share of reviewable findings")
    agent_mask = Fp.category.isin(AGENT_SPECIFIC)
    for lab, msk in (("agent_specific", agent_mask), ("general", ~agent_mask)):
        sub = Fp[msk]
        st.add(f"evidence.{lab}.outside_code", "primary", int((~sub.ctx.eq("Executable code")).sum()), len(sub),
               unit="reviewable finding", aggregation="share of findings not in executable code")
    wcsv("evidence_location_by_file_type",
         Fp.groupby(["category", "file_type"]).size().unstack(fill_value=0).reset_index())
    wcsv("evidence_location_by_capability",
         Fp.groupby(["capability", "ctx"]).size().unstack(fill_value=0).reindex(columns=CTX_ORDER, fill_value=0).reset_index())
    # skill-level: where does each flagged skill's evidence live
    loc_sets = Fp.groupby("skill_key").ctx.agg(lambda x: frozenset(x))
    def bucket(s):
        code = "Executable code" in s
        prose = bool(s & {"Natural-language instruction", "Skill metadata"})
        ex = bool(s & {"Documented example", "Instructed command", "Bundled configuration"})
        return " + ".join(n for n, v in [("code", code), ("prose/metadata", prose), ("examples/config", ex)] if v) or "other"
    lb = loc_sets.map(bucket).value_counts()
    wcsv("skill_evidence_buckets", [{"bucket": k, "skills": int(v), "pct_of_flagged": round(100 * v / lb.sum(), 2)}
                                     for k, v in lb.items()])
    cross = Cp.n_files.gt(1)
    st.add("chains.cross_file_share", "primary", int(cross.sum()), len(Cp), unit="chain",
           aggregation="share of chains whose evidence spans >1 file")
    st.add("prev.cross_file_chain", "primary", int(has(Cp.skill_key[cross]).sum()), len(P))

    # ------------------------------------------------------------------ agent-specific themes and combinations
    theme_m = {}
    for th, capset in THEMES.items():
        theme_m[th] = has(Fp.skill_key[Fp.capability.isin(capset)])
    Mth = np.column_stack(list(theme_m.values()))
    est, lo, hi = boot(Mth, repo_codes, nrep, None, a.boot)
    th_rows = []
    for j, th in enumerate(THEMES):
        sub = P[Mth[:, j]]
        th_rows.append({"theme": th, "capabilities": ";".join(sorted(THEMES[th])), "skills": int(Mth[:, j].sum()),
                        "pct": round(est[j], 3), "ci_low": round(lo[j], 3), "ci_high": round(hi[j], 3),
                        "repositories": int(sub.repo.nunique()),
                        "high_priority_skills_pct": round(100 * sub.high.mean(), 1) if len(sub) else 0,
                        "with_any_other_theme_pct": round(100 * (Mth[Mth[:, j]].sum(1) > 1).mean(), 1) if len(sub) else 0})
        st.add(f"theme.{th}", "primary", int(Mth[:, j].sum()), len(P), ci=(lo[j], hi[j]),
               ci_method="repo-cluster Poisson bootstrap", criteria="capabilities: " + ";".join(sorted(THEMES[th])))
    wcsv("agent_themes", th_rows)
    nthemes = Mth.sum(1)
    for k in (1, 2, 3):
        st.add(f"theme.count_ge{k}", "primary", int((nthemes >= k).sum()), len(P))
    combo = Counter()
    combo_repos = {}
    thn = list(THEMES)
    for i_, row in enumerate(Mth):
        if row.sum() >= 2:
            key = " + ".join(t for t, b in zip(thn, row) if b)
            combo[key] += 1
            combo_repos.setdefault(key, set()).add(P.repo.iat[i_])
    wcsv("agent_theme_combinations", [{"combination": k, "skills": v, "repositories": len(combo_repos[k]),
                                       "pct": round(100 * v / len(P), 4)} for k, v in combo.most_common(60)])
    # theme pair matrix
    pair_rows = []
    for (i, ti), (j, tj) in combinations(list(enumerate(thn)), 2):
        both = Mth[:, i] & Mth[:, j]
        if both.sum() == 0:
            continue
        pi, pj, pij = Mth[:, i].mean(), Mth[:, j].mean(), both.mean()
        pair_rows.append({"a": ti, "b": tj, "skills": int(both.sum()), "repositories": int(P.repo[both].nunique()),
                          "lift": round(pij / (pi * pj), 2), "p_b_given_a": round(100 * both.sum() / Mth[:, i].sum(), 2)})
    wcsv("agent_theme_pairs", sorted(pair_rows, key=lambda r: -r["skills"]))

    # ------------------------------------------------------------------ capability co-occurrence (+ repo support)
    capkeys = Fp.groupby("skill_key").capability.agg(lambda x: sorted(set(x)))
    pairc, pairrepo = Counter(), {}
    rep_of = dict(zip(P.skill_key, P.repo))
    for k, cs in capkeys.items():
        for p in combinations(cs, 2):
            pairc[p] += 1
            pairrepo.setdefault(p, set()).add(rep_of[k])
    capn = Counter(c_ for cs in capkeys for c_ in cs)
    N = len(P)
    co_rows = []
    for (x, y), n_ in pairc.most_common():
        if n_ < 10:
            break
        exp = capn[x] * capn[y] / N
        co_rows.append({"a": x, "b": y, "skills": n_, "repositories": len(pairrepo[(x, y)]),
                        "a_skills": capn[x], "b_skills": capn[y], "lift": round(n_ / exp, 2),
                        "jaccard": round(n_ / (capn[x] + capn[y] - n_), 3),
                        "max_repo_share_pct": round(100 * Counter(rep_of[k] for k, cs in capkeys.items()
                                                                   if x in cs and y in cs).most_common(1)[0][1] / n_, 1)})
    wcsv("capability_cooccurrence", co_rows)

    # ------------------------------------------------------------------ reuse and concentration
    P["copied"] = P.copies_in_dataset > 1
    P["copied_across_repos"] = P.copy_repos > 1
    reuse_rows = []
    for lab, m in (("flagged", P.flagged), ("not_flagged", ~P.flagged), ("high_priority", P.high),
                   ("agent_specific", pd.Series(ind["agent_specific"], index=P.index))):
        sub = P[m]
        reuse_rows.append({"group": lab, "skills": len(sub), "copied_pct": round(100 * sub.copied.mean(), 2),
                           "copied_across_repos_pct": round(100 * sub.copied_across_repos.mean(), 2),
                           "mean_copies": round(sub.copies_in_dataset.mean(), 3),
                           "occurrences": int(sub.copies_in_dataset.sum()),
                           "p99_copies": float(sub.copies_in_dataset.quantile(.99))})
    wcsv("reuse_by_group", reuse_rows)
    only_md = ind["any_reviewable"] & ~ind["outside_skillmd_finding"] & ~ind["chain"]
    copied_fl = P.flagged.to_numpy() & (P.copies_in_dataset.to_numpy() > 1)
    st.add("reuse.flagged_copied_all_evidence_in_skillmd", "primary", int((only_md & copied_fl).sum()), int(copied_fl.sum()),
           unit="flagged representative with copies", aggregation="share whose reviewable evidence is entirely in SKILL.md "
           "(findings transfer exactly to every copy)", limitations="copies' supporting files are unknown")
    st.add("reuse.flagged_all_evidence_in_skillmd", "primary", int(only_md.sum()), int(ind["any_reviewable"].sum()),
           unit="flagged representative", aggregation="share whose reviewable evidence is entirely in SKILL.md, no chain")
    for r in reuse_rows:
        st.add(f"reuse.copied_across_repos.{r['group']}", "primary", round(r["copied_across_repos_pct"] * r["skills"] / 100),
               r["skills"], criteria="copy_repos > 1 (same SKILL.md hash in another repository)")
    # occurrence weighting per category
    occ_rows = []
    for j, g in enumerate(cats):
        m = Mcat[:, j]
        occ_rows.append({"category": g, "pct_unique": round(100 * m.mean(), 3),
                         "pct_occurrences": round(100 * (m * occw).sum() / occw.sum(), 3),
                         "pct_repo_weighted": round(100 * (m * repw).sum() / repw.sum(), 3)})
    for j, g in enumerate(caps):
        m = Mcap[:, j]
        occ_rows.append({"category": "cap:" + g, "pct_unique": round(100 * m.mean(), 3),
                         "pct_occurrences": round(100 * (m * occw).sum() / occw.sum(), 3),
                         "pct_repo_weighted": round(100 * (m * repw).sum() / repw.sum(), 3)})
    wcsv("weighting_comparison", occ_rows)
    # most-copied flagged contents (identifier-level; no content)
    top_copied = P[P.flagged].nlargest(40, "copies_in_dataset")[
        ["skill_id", "repo", "skill_path", "copies_in_dataset", "copy_repos", "copy_owners", "capabilities", "chain_rules",
         "highest_priority"]]
    wcsv("top_copied_flagged", top_copied)
    # repository concentration (Lorenz) for flagged skills and selected behaviors
    conc_rows = []
    def lorenz(series_repo):
        vc = series_repo.value_counts().to_numpy()
        tot_ = vc.sum()
        return {f"top{k}_share_pct": round(100 * vc[:k].sum() / tot_, 2) for k in (1, 10, 100)} | {
            "repos": len(vc), "gini": round(float(1 - 2 * np.cumsum(np.sort(vc)).sum() / (len(vc) * tot_) + 1 / len(vc)), 3)}
    conc_rows.append({"behavior": "all primary skills", "skills": len(P), **lorenz(P.repo)})
    conc_rows.append({"behavior": "flagged skills", "skills": int(P.flagged.sum()), **lorenz(P.repo[P.flagged])})
    conc_rows.append({"behavior": "high priority", "skills": int(P.high.sum()), **lorenz(P.repo[P.high])})
    for j, g in enumerate(caps):
        if Mcap[:, j].sum() >= 20:
            conc_rows.append({"behavior": "cap:" + g, "skills": int(Mcap[:, j].sum()), **lorenz(P.repo[Mcap[:, j]])})
    for j, g in enumerate(rules):
        if Mch[:, j].sum() >= 20:
            conc_rows.append({"behavior": "chain:" + g, "skills": int(Mch[:, j].sum()), **lorenz(P.repo[Mch[:, j]])})
    wcsv("repository_concentration", conc_rows)
    lz = P.groupby("repo").agg(n=("skill_key", "size"), f=("flagged", "sum")).sort_values("f", ascending=False)
    lz["cum_flagged_share"] = lz.f.cumsum() / lz.f.sum()
    lz["cum_repo_share"] = np.arange(1, len(lz) + 1) / len(lz)
    wcsv("lorenz_flagged", lz.iloc[np.unique(np.geomspace(1, len(lz), 400).astype(int) - 1)].reset_index())
    top_repos = lz.head(40).reset_index()
    top_repos["flag_rate_pct"] = (100 * top_repos.f / top_repos.n).round(2)
    wcsv("top_repositories_by_flagged", top_repos[["repo", "n", "f", "flag_rate_pct"]])

    # ------------------------------------------------------------------ composition, popularity, size, time
    def bins_table(name, col_series, order=None):
        df = pd.DataFrame({"bin": col_series, "flag": P.flagged.to_numpy(), "agent": ind["agent_specific"],
                           "gen": ind["general"], "high": P.high.to_numpy(), "chain": ind["chain"], "repo": P.repo})
        g = df.groupby("bin", observed=True)
        t = pd.DataFrame({"skills": g.size(), "repositories": g.repo.nunique(),
                          "any_pct": 100 * g.flag.mean(), "agent_specific_pct": 100 * g.agent.mean(),
                          "general_pct": 100 * g.gen.mean(), "high_pct": 100 * g.high.mean(),
                          "chain_pct": 100 * g.chain.mean()}).round(3).reset_index()
        if order:
            t["bin"] = pd.Categorical(t["bin"], order, ordered=True)
            t = t.sort_values("bin")
        wcsv(name, t)
        return t
    bins_table("by_stratum", P.stratum, STRATA)
    bins_table("by_stars", pd.cut(P.repo_stars.fillna(-1), [-2, -0.5, 0, 9, 99, 999, 1e9],
                                  labels=["unknown", "0", "1-9", "10-99", "100-999", "1000+"]))
    bins_table("by_repo_size", pd.cut(P.reps_in_repo, [0, 1, 10, 100, 1000, 1e9],
                                      labels=["1", "2-10", "11-100", "101-1000", ">1000"]))
    bins_table("by_files_listed", pd.cut(P.n_files_listed, [-1, 0, 1, 3, 10, 50, 1e9],
                                         labels=["0", "1", "2-3", "4-10", "11-50", ">50"]))
    bins_table("by_skill_md_size", pd.qcut(P.skill_md_chars, 5, labels=["Q1 shortest", "Q2", "Q3", "Q4", "Q5 longest"]))
    bins_table("by_location_class", P.location_class)
    bins_table("by_folder_complete", P.folder_complete.map({True: "complete", False: "incomplete"}))
    comp = pd.Series(np.select([P.n_script_files > 0, P.n_config_files > 0, P.n_doc_files > 0, P.n_files_listed > 0],
                               ["has scripts", "config, no scripts", "docs only", "other files only"], "SKILL.md only"))
    bins_table("by_composition_detail", comp.to_numpy())
    yr = pd.to_datetime(P.repo_created_at, errors="coerce", utc=True)
    bins_table("by_repo_created_quarter", yr.dt.tz_localize(None).dt.to_period("Q").astype(str).where(yr.notna(), "unknown").to_numpy())
    fc = pd.to_datetime(P.first_commit_at, errors="coerce", utc=True)
    hist = P.history_fetched.eq(1) & P.location_class.isin(["skills-dir", "canonical"])
    bins_table("by_first_commit_month_std_locations",
               np.where(hist & fc.notna(), fc.dt.strftime("%Y-%m"), "no history"))

    # ------------------------------------------------------------------ eligible vs excluded vs corpus, security tooling
    grp_rows = []
    for lab, df in (("primary", P), ("excluded: listing truncated", S[S.ok & ~S.research_corpus & S.stratum.str.startswith("excluded: listing truncated")]),
                    ("excluded: program source only", S[S.ok & ~S.research_corpus & S.stratum.str.startswith("excluded: program")]),
                    ("excluded: listing not captured", S[S.ok & ~S.research_corpus & S.stratum.str.startswith("excluded: folder")]),
                    ("research corpus", S[S.ok & S.research_corpus]), ("security tooling (in primary)", P[P.security_tooling]),
                    ("primary without security tooling", P[~P.security_tooling])):
        grp_rows.append({"group": lab, "skills": len(df), "repositories": df.repo.nunique(),
                         "any_pct": (round(100 * float(df.flagged.mean()), 3) if len(df) else None), "high_pct": (round(100 * float(df.high.mean()), 3) if len(df) else None),
                         "chain_pct": (round(100 * float(df.has_chain.mean()), 3) if len(df) else None)})
        st.add(f"group.{lab}.any", lab, int(df.flagged.sum()), len(df))
        st.add(f"group.{lab}.high", lab, int(df.high.sum()), len(df))
    wcsv("groups_eligibility_corpus", grp_rows)

    # ------------------------------------------------------------------ sample vs full
    smp = P.sample13k.to_numpy()
    sv_rows = []
    def wilson(k, n, z=1.96):
        p = k / n
        d = 1 + z * z / n
        cc = p + z * z / (2 * n)
        r = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        return 100 * (cc - r) / d, 100 * (cc + r) / d
    for lab, vec in list(ind.items()) + [(f"cat:{g}", Mcat[:, j]) for j, g in enumerate(cats)] + \
            [(f"cap:{g}", Mcap[:, j]) for j, g in enumerate(caps)] + [(f"chain:{g}", Mch[:, j]) for j, g in enumerate(rules)] + \
            [(f"theme:{g}", Mth[:, j]) for j, g in enumerate(thn)]:
        ks, ns = int(vec[smp].sum()), int(smp.sum())
        lo_, hi_ = wilson(ks, ns)
        full_pct = 100 * vec.mean()
        sv_rows.append({"measure": lab, "full_skills": int(vec.sum()), "full_pct": round(full_pct, 4),
                        "sample_skills": ks, "sample_n": ns, "sample_pct": round(100 * ks / ns, 4),
                        "sample_wilson_lo": round(lo_, 4), "sample_wilson_hi": round(hi_, 4),
                        "full_within_sample_ci": bool(lo_ <= full_pct <= hi_),
                        "absent_in_sample": ks == 0 and vec.sum() > 0})
    wcsv("sample_vs_full", sv_rows)
    comp_rows = []
    for col in ("stratum", "location_class"):
        for v in sorted(P[col].dropna().unique()):
            comp_rows.append({"variable": col, "value": v, "full_pct": round(100 * P[col].eq(v).mean(), 3),
                              "sample_pct": round(100 * P[col][P.sample13k].eq(v).mean(), 3)})
    for lab, m in (("mega_repo (>1000 reps)", P.mega_repo), ("folder_complete", P.folder_complete),
                   ("copied (copies>1)", P.copies_in_dataset > 1), ("security_tooling", P.security_tooling)):
        comp_rows.append({"variable": lab, "value": True, "full_pct": round(100 * m.mean(), 3),
                          "sample_pct": round(100 * m[P.sample13k].mean(), 3)})
    wcsv("sample_vs_full_composition", comp_rows)
    st.add("sample.repos_represented", "sample13k_primary", int(P.repo[P.sample13k].nunique()), int(P.repo.nunique()),
           unit="repository", weighting="repository-level", aggregation="share of primary repositories present in sample")

    # ------------------------------------------------------------------ sensitivity analysis
    base = S[S.ok].copy()
    base_ind_any = base.flagged
    sens_variants = [
        ("V0 primary (eligible, non-corpus)", base.primary_population, None),
        ("V1 all non-corpus (include frame-excluded)", ~base.research_corpus, None),
        ("V2 eligible incl. research corpus", base.eligible, None),
        ("V3 13k corpus list only (census definition)", base.eligible & ~base.repo.isin(
            __import__("common").ADVERSARIAL_REPOS_13K), None),
        ("V4 primary, complete folders only", base.primary_population & base.folder_complete.fillna(False), None),
        ("V5 primary, excluding security tooling", base.primary_population & ~base.security_tooling, None),
        ("V6 primary, standard locations only", base.primary_population & base.location_class.isin(["skills-dir", "canonical"]), None),
        ("V7 primary, excluding mega repos (>1000 reps)", base.primary_population & ~(base.repo.map(rsz) > 1000), None),
        ("V8 primary, excluding repo-root skills", base.primary_population & base.skill_path.str.contains("/"), None),
        ("V9 primary, excluding test/example paths", base.primary_population & ~base.skill_path.str.lower().str.contains(
            r"(?:^|/)(?:test|tests|fixtures?|__tests__|testdata|examples?)/"), None),
        ("V10 primary, occurrence-weighted", base.primary_population, "occ"),
        ("V11 primary, repository-weighted", base.primary_population, "repo"),
    ]
    sens_rows = []
    fk = F.groupby("skill_key").category.agg(lambda x: set(x))
    base["agent_any"] = base.skill_key.map(lambda k: bool(fk.get(k, set()) & AGENT_SPECIFIC))
    base["gen_any"] = base.skill_key.map(lambda k: bool(fk.get(k, set()) - AGENT_SPECIFIC - {"T8"}))
    for lab, m, wt in sens_variants:
        df = base[m.fillna(False)]
        w = (df.copies_in_dataset.fillna(1) if wt == "occ" else 1.0 / df.repo.map(df.repo.value_counts())
             if wt == "repo" else pd.Series(1.0, index=df.index))
        row = {"variant": lab, "skills": len(df), "repositories": df.repo.nunique()}
        for col, nm in (("flagged", "any"), ("agent_any", "agent_specific"), ("gen_any", "general"),
                        ("high", "high"), ("has_chain", "chain"), ("beyond_preapproval", "beyond_preapproval")):
            row[f"{nm}_pct"] = round(100 * (df[col] * w).sum() / w.sum(), 3)
        sens_rows.append(row)
        st.add(f"sens.{lab.split()[0]}.any", lab, float((df.flagged * w).sum()), float(w.sum()),
               weighting={"occ": "occurrences", "repo": "repository"}.get(wt, "none") if wt else "none")
    wcsv("sensitivity", sens_rows)

    # ------------------------------------------------------------------ scan coverage (RQ3 support)
    cov = P.assign(not_an=P.files_not_analyzed.fillna(0) > 0)
    st.add("coverage.skills_with_unanalyzed_files", "primary", int(cov.not_an.sum()), len(P),
           aggregation="share of skills with >=1 materialized file the analyzer could not analyze")
    st.add("coverage.skills_incomplete_folder", "primary", int((~P.folder_complete.fillna(False)).sum()), len(P),
           aggregation="share of skills missing stored text for >=1 listed file (lower bound for those skills)")
    st.add("runtime.mean_seconds_per_skill", "scanned_ok", int(round(S.seconds[S.ok].sum())), int(S.ok.sum()),
           aggregation="mean analyzer seconds per skill (value; numerator = total seconds)",
           value=float(S.seconds[S.ok].mean()), limitations="")

    # ------------------------------------------------------------------ write stats
    (OUT / "stats.json").write_text(json.dumps({"generated_from": man, "records": st.records}, indent=1) + "\n")
    with (OUT / "stats.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(st.records[0].keys()) + sorted(
            {k for r in st.records for k in r} - set(st.records[0].keys())))
        w.writeheader()
        w.writerows(st.records)
    key = {r["id"]: r for r in st.records}
    for k in ("prev.any_reviewable", "prev.agent_specific", "prev.general", "prev.high_priority", "prev.chain",
              "prev.any_reviewable.w_occurrences", "prev.any_reviewable.w_repository", "prev.any_reviewable.repo_level"):
        r = key[k]
        print(f"{k:42s} {r['numerator']} / {r['denominator']} = {r['pct']}%  [{r['ci_low']}, {r['ci_high']}]")
    print(f"{len(st.records)} records; tables in {TAB.relative_to(REPO)}")


if __name__ == "__main__":
    main()
