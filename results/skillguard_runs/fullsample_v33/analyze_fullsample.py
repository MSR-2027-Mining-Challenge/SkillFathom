"""Statistics, tables and figures for the frozen SkillGuard V3.3.0 census of the GitSkills sample.

Inputs: fullsample_v33/data/{per_skill,findings,chains}.csv (run_fullsample.py).
Units: representative skill (unique SKILL.md content). Primary frame: the 11,298 eligible representatives of the
notebook-03 strata; the 1,702 excluded ones are a sensitivity set. Research-corpus skills (adversarial benchmarks,
scanner fixtures) are reported separately and excluded from prevalence. Confidence intervals: Wilson (skill level)
and a repository cluster bootstrap (2,000 resamples, seed 2037) because skills of one repository are not independent.
Outputs: fullsample_v33/tables/*.csv|.tex, fullsample_v33/figures/*.pdf|.png, fullsample_v33/stats.json.
Findings are capabilities and risk indicators, not confirmed vulnerabilities.
"""
from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA, TAB, FIG = HERE / "data", HERE / "tables", HERE / "figures"
REPO = HERE.parents[2]
SEED = 2037
CAT_NAMES = {
    "T1": "Instruction & context manipulation", "T2": "Autonomy & oversight", "T3": "Agent environment & persistence",
    "T4": "Credentials & sensitive data", "T5": "Data egress", "T6": "Code execution", "T7": "Supply chain",
    "T8": "Composition (chains)", "T9": "System integrity & privilege", "T10": "Malware indicators"}
AGENT_SPECIFIC = {"T1", "T2", "T3"}
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]   # dataviz reference slots 1-5 (validated)
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
STRATA = ["scripts", "supporting_no_scripts", "skill_md_only"]
STRATUM_LABEL = {"scripts": "With scripts", "supporting_no_scripts": "Supporting, no scripts",
                 "skill_md_only": "SKILL.md only"}
CONTEXT_LABEL = {"direct": "Code", "generated": "Code", "instructed_code": "Instructed command",
                 "instruction": "Natural-language instruction", "skill_metadata": "Skill metadata",
                 "documented_example": "Documented example", "bundled_config": "Bundled configuration"}
csv.field_size_limit(10 ** 9)


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def wcsv(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def cluster_ci(skills, pred, by_repo, reps=2000):
    """Repository cluster bootstrap CI for the share of skills satisfying pred."""
    rng = random.Random(SEED)
    repos = list(by_repo)
    vals = []
    for _ in range(reps):
        k = n = 0
        for _ in range(len(repos)):
            rs = by_repo[repos[rng.randrange(len(repos))]]
            n += len(rs)
            k += sum(1 for s in rs if pred(s))
        vals.append(k / n if n else 0)
    vals.sort()
    return vals[int(0.025 * reps)], vals[int(0.975 * reps) - 1]


def tex(rows, cols, caption, label, path):
    lines = ["\\begin{table}[t]", "\\centering", "\\footnotesize", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
             "\\begin{tabular}{" + "l" + "r" * (len(cols) - 1) + "}", "\\toprule",
             " & ".join(c.replace("%", "\\%").replace("_", "\\_") for c in cols) + " \\\\", "\\midrule"]
    for r in rows:
        lines.append(" & ".join(str(r[c]).replace("%", "\\%").replace("_", "\\_").replace("&", "\\&") for c in cols) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    path.write_text("\n".join(lines) + "\n")


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=7)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def main():
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42, "ps.fonttype": 42})
    per = rcsv(DATA / "per_skill.csv")
    fnd = rcsv(DATA / "findings.csv")
    chn = rcsv(DATA / "chains.csv")
    run = json.loads((DATA / "run.json").read_text())
    ok = [s for s in per if s["status"] == "ok"]
    prim = [s for s in ok if s["eligible"] == "1" and s["research_corpus"] == "0"]
    ids = {s["skill_id"] for s in prim}
    by_skill_f = defaultdict(list)
    for f in fnd:
        by_skill_f[f["skill_id"]].append(f)
    by_skill_c = defaultdict(list)
    for c in chn:
        by_skill_c[c["skill_id"]].append(c)
    by_repo = defaultdict(list)
    for s in prim:
        by_repo[s["repo"]].append(s)
    N = len(prim)

    def share(pred, pop=prim, cluster=True):
        k = sum(1 for s in pop if pred(s))
        lo, hi = wilson(k, len(pop))
        out = {"k": k, "n": len(pop), "pct": round(100 * k / len(pop), 2) if pop else 0,
               "wilson_lo": round(100 * lo, 2), "wilson_hi": round(100 * hi, 2)}
        if cluster and pop is prim:
            clo, chi = cluster_ci(pop, pred, by_repo)
            out.update({"cluster_lo": round(100 * clo, 2), "cluster_hi": round(100 * chi, 2)})
        return out

    has_cat = lambda c: (lambda s: any(f["category"] == c for f in by_skill_f[s["skill_id"]])
                         or (c == "T8" and bool(by_skill_c[s["skill_id"]])))
    stats = {"run": run, "frame": {"representatives": len(per), "scanned_ok": len(ok),
                                   "eligible": sum(s["eligible"] == "1" for s in ok),
                                   "research_corpus": sum(s["research_corpus"] == "1" for s in ok),
                                   "primary_population": N, "repositories": len(by_repo),
                                   "folders_complete_share": round(100 * sum(s["folder_complete"] == "True" for s in prim) / N, 1)}}
    stats["any_reviewable"] = share(lambda s: s["flagged"] == "1")
    stats["high_priority"] = share(lambda s: s["highest_priority"] == "high")
    stats["any_agent_specific"] = share(lambda s: any(f["category"] in AGENT_SPECIFIC for f in by_skill_f[s["skill_id"]]))
    stats["any_general"] = share(lambda s: any(f["category"] not in AGENT_SPECIFIC and f["category"] != "T8"
                                               for f in by_skill_f[s["skill_id"]]))
    stats["any_chain"] = share(lambda s: bool(by_skill_c[s["skill_id"]]))
    stats["repos_with_flagged_skill_pct"] = round(100 * sum(1 for r, ss in by_repo.items() if any(s["flagged"] == "1" for s in ss))
                                                 / len(by_repo), 2)
    stats["occurrence_weighted_any_pct"] = round(100 * sum(int(s["copies_in_dataset"] or 1) for s in prim if s["flagged"] == "1")
                                                 / sum(int(s["copies_in_dataset"] or 1) for s in prim), 2)
    stats["complete_folders_only_any"] = share(lambda s: s["flagged"] == "1",
                                               [s for s in prim if s["folder_complete"] == "True"], cluster=False)
    stats["excluded_frame_any"] = share(lambda s: s["flagged"] == "1",
                                        [s for s in ok if s["eligible"] == "0" and s["research_corpus"] == "0"], cluster=False)
    corpus = [s for s in ok if s["research_corpus"] == "1"]
    stats["research_corpus_any"] = share(lambda s: s["flagged"] == "1", corpus, cluster=False)
    stats["research_corpus_high"] = share(lambda s: s["highest_priority"] == "high", corpus, cluster=False)
    stats["by_stratum"] = {st: share(lambda s: s["flagged"] == "1", [s for s in prim if s["stratum"] == st], cluster=False)
                           for st in STRATA}

    # ---- Table: category prevalence (primary population)
    cat_rows = []
    for c in CAT_NAMES:
        r = share(has_cat(c))
        strata = {st: share(has_cat(c), [s for s in prim if s["stratum"] == st], cluster=False)["pct"] for st in STRATA}
        cat_rows.append({"code": c, "category": CAT_NAMES[c], "agent_specific": "yes" if c in AGENT_SPECIFIC else "no",
                         "skills": r["k"], "pct": r["pct"], "ci95": f"{r['cluster_lo']:.2f}-{r['cluster_hi']:.2f}",
                         **{f"pct_{st}": strata[st] for st in STRATA}})
    wcsv(TAB / "category_prevalence.csv", cat_rows)
    tex([{"Category": f"{r['code']} {r['category']}", "Skills": r["skills"], "%": f"{r['pct']:.2f}",
          "95% CI": r["ci95"], "Scripts %": r["pct_scripts"], "Supp. %": r["pct_supporting_no_scripts"],
          "MD-only %": r["pct_skill_md_only"]} for r in cat_rows],
        ["Category", "Skills", "%", "95% CI", "Scripts %", "Supp. %", "MD-only %"],
        f"SkillGuard V3.3 security categories in {N:,} eligible GitSkills skills (share of skills with at least one "
        "reviewable finding; 95\\% repository-cluster bootstrap CI). Capabilities, not confirmed vulnerabilities.",
        "tab:categories", TAB / "category_prevalence.tex")

    # ---- Table: subcategory / capability prevalence and evidence contexts
    caps = defaultdict(lambda: {"skills": set(), "findings": 0, "high": 0, "ctx": Counter(), "sub": "", "cat": ""})
    for f in fnd:
        if f["skill_id"] not in ids:
            continue
        a = caps[f["capability"]]
        a["skills"].add(f["skill_id"])
        a["findings"] += 1
        a["high"] += f["priority"] == "high"
        a["ctx"][CONTEXT_LABEL.get(f["context"], f["context"])] += 1
        a["sub"], a["cat"] = f["subcategory"], f["category"]
    cap_rows = sorted(({"capability": k, "category": v["cat"], "subcategory": v["sub"], "skills": len(v["skills"]),
                        "pct": round(100 * len(v["skills"]) / N, 2), "findings": v["findings"], "high_priority": v["high"],
                        "top_context": v["ctx"].most_common(1)[0][0],
                        "contexts": json.dumps(dict(v["ctx"].most_common()))} for k, v in caps.items()),
                      key=lambda r: -r["skills"])
    wcsv(TAB / "capability_prevalence.csv", cap_rows)
    tex([{"Capability": r["capability"], "Code": r["subcategory"], "Skills": r["skills"], "%": f"{r['pct']:.2f}",
          "High": r["high_priority"], "Main evidence": r["top_context"]} for r in cap_rows[:22]],
        ["Capability", "Code", "Skills", "%", "High", "Main evidence"],
        f"Most frequent SkillGuard V3.3 capabilities ({N:,} eligible skills).", "tab:capabilities",
        TAB / "capability_prevalence.tex")

    # ---- Table: chains
    ch_rows = []
    for rule, cs in sorted(defaultdict(list, {r: [c for c in chn if c["rule"] == r and c["skill_id"] in ids]
                                              for r in {c["rule"] for c in chn}}).items(), key=lambda kv: -len(kv[1])):
        if cs:
            ch_rows.append({"rule": rule, "subcategory": cs[0]["subcategory"], "skills": len({c["skill_id"] for c in cs}),
                            "pct": round(100 * len({c["skill_id"] for c in cs}) / N, 3),
                            "high_priority": sum(c["priority"] == "high" for c in cs)})
    wcsv(TAB / "chain_prevalence.csv", ch_rows)
    tex([{"Combination": r["rule"], "Code": r["subcategory"], "Skills": r["skills"], "%": r["pct"]} for r in ch_rows],
        ["Combination", "Code", "Skills", "%"], "Cross-file combinations (chains) reported by SkillGuard V3.3.",
        "tab:chains", TAB / "chain_prevalence.tex")

    # ---- Table: stars quartiles vs prevalence
    starred = sorted(prim, key=lambda s: int(s["repo_stars"] or 0))
    q = len(starred) // 4
    pop_rows = []
    for i, name in enumerate(["Q1 (fewest stars)", "Q2", "Q3", "Q4 (most stars)"]):
        part = starred[i * q:(i + 1) * q if i < 3 else len(starred)]
        r = share(lambda s: s["flagged"] == "1", part, cluster=False)
        pop_rows.append({"stars_quartile": name, "min_stars": part[0]["repo_stars"], "max_stars": part[-1]["repo_stars"],
                         "skills": r["n"], "flagged_pct": r["pct"]})
    wcsv(TAB / "popularity.csv", pop_rows)
    stats["capabilities"] = cap_rows
    stats["chains"] = ch_rows
    (HERE / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")

    # ---- Figure 1: category prevalence with CIs (agent-specific vs general by marker color)
    fig, ax = plt.subplots(figsize=(3.5, 2.6))
    rows = sorted(cat_rows, key=lambda r: r["pct"])
    y = range(len(rows))
    colors = [PALETTE[0] if r["agent_specific"] == "yes" else PALETTE[1] for r in rows]
    vals = [r["pct"] for r in rows]
    lo = [r["pct"] - float(r["ci95"].split("-")[0]) for r in rows]
    hi = [float(r["ci95"].split("-")[1]) - r["pct"] for r in rows]
    ax.barh(list(y), vals, color=colors, height=0.62, edgecolor="white", linewidth=1)
    ax.errorbar(vals, list(y), xerr=[lo, hi], fmt="none", ecolor=INK2, elinewidth=0.7, capsize=1.5)
    for yi, v, h in zip(y, vals, hi):
        ax.text(v + h + 0.15, yi, f"{v:.1f}%" if v >= 1 else f"{v:.2f}%", va="center", fontsize=6.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels([f"{r['code']} {r['category']}" for r in rows], fontsize=6.5, color=INK)
    ax.set_xlabel("% of skills", color=INK2)
    style(ax)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=PALETTE[0], label="Agent-specific"), Patch(color=PALETTE[1], label="General")],
              frameon=False, fontsize=6.5, loc="lower right")
    ax.set_xlim(0, max(v + h for v, h in zip(vals, hi)) * 1.2)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_category_prevalence.{ext}", dpi=300)
    plt.close(fig)

    # ---- Figure 2: category prevalence by stratum (grouped bars, 3 series)
    fig, ax = plt.subplots(figsize=(3.5, 3.1))
    rows = sorted(cat_rows, key=lambda r: r["pct"])
    h = 0.26
    for j, st in enumerate(STRATA):
        vs = [r[f"pct_{st}"] for r in rows]
        ax.barh([i + (1 - j) * h for i in range(len(rows))], vs, height=h * 0.92, color=PALETTE[j],
                label=STRATUM_LABEL[st], edgecolor="white", linewidth=0.6)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["code"] + " " + r["category"] for r in rows], fontsize=6.3, color=INK)
    ax.set_xlabel("% of skills in stratum", color=INK2)
    style(ax)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.legend(*ax.get_legend_handles_labels(), frameon=False, fontsize=6, loc="lower center", ncol=3)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_category_by_stratum.{ext}", dpi=300)
    plt.close(fig)

    # ---- Figure 3: where the evidence is (evidence context composition per category, 100% stacked)
    ctx_order = ["Code", "Instructed command", "Natural-language instruction", "Skill metadata", "Documented example",
                 "Bundled configuration"]
    comp = defaultdict(Counter)
    for f in fnd:
        if f["skill_id"] in ids:
            lab = CONTEXT_LABEL.get(f["context"], f["context"])
            comp[f["category"]][lab] += 1
    cats = [c for c in CAT_NAMES if comp.get(c)]
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    left = [0.0] * len(cats)
    for j, lab in enumerate(ctx_order):
        vs = [100 * comp[c][lab] / max(1, sum(comp[c].values())) for c in cats]
        ax.barh(range(len(cats)), vs, left=left, color=(PALETTE + ["#b5b3ad"])[j], height=0.62, label=lab,
                edgecolor="white", linewidth=1)
        left = [a + b for a, b in zip(left, vs)]
    ax.set_yticks(range(len(cats)))
    ax.set_yticklabels([f"{c} (n={sum(comp[c].values())})" for c in cats], fontsize=6.5, color=INK)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of findings by evidence location (%)", color=INK2)
    style(ax)
    ax.invert_yaxis()
    ax.legend(frameon=False, fontsize=5.8, ncol=2, loc="upper center", bbox_to_anchor=(0.45, -0.22))
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_evidence_context.{ext}", dpi=300)
    plt.close(fig)
    print(json.dumps({k: stats[k] for k in ("frame", "any_reviewable", "high_priority", "any_agent_specific",
                                            "any_general", "any_chain", "by_stratum", "research_corpus_any")}, indent=1))


if __name__ == "__main__":
    main()
