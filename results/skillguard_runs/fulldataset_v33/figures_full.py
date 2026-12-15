"""Candidate paper figures from saved results only (no scanning). IEEE column width 3.5 in, 7 pt type.

Inputs : fulldataset_v33/analysis/tables/*.csv and stats.json (analyze_full.py); committed comparative results:
         heldout_v33/tables/{tool_comparison.csv,tool_comparison_ci.csv,recall_audit.csv},
         next1000/analysis/2026-11-23_040133/prevalence.csv, main1000 REPORT numbers (cisco_by_configuration.csv).
Outputs: fulldataset_v33/figures/<name>.{pdf,png} and figures/data/<name>.csv (the plotted numbers = table view).
Palette: reference categorical slots 1-6 (validated: scripts/validate_palette.js, light mode; contrast WARN relieved by
legends, direct labels and the data CSVs). Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/figures_full.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from common import CAT_NAMES, HERE, REPO  # noqa: E402

TAB = HERE / "analysis/tables"
FIG = HERE / "figures"
DATA = FIG / "data"
S = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
INK, INK2, GRID = "#191919", "#666666", "#e4e3df"
CTX_ORDER = ["Natural-language instruction", "Skill metadata", "Documented example", "Instructed command",
             "Bundled configuration", "Executable code"]
STRATUM_LABEL = {"scripts": "With scripts", "supporting_no_scripts": "Supporting files, no scripts",
                 "skill_md_only": "SKILL.md only"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42, "ps.fonttype": 42,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
W1, W2 = 3.5, 7.16


def style(ax, grid="x"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=6.5, length=2)
    for g in ("x", "y") if grid == "both" else (grid,) if grid else ():
        getattr(ax, f"{g}axis").grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def save(fig, name, data: pd.DataFrame):
    FIG.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        # no creation timestamp in the PDF, so unchanged inputs give byte-identical files
        meta = {"CreationDate": None} if ext == "pdf" else None
        fig.savefig(FIG / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.02, metadata=meta)
    plt.close(fig)
    data.to_csv(DATA / f"{name}.csv", index=False)


def T(name):
    return pd.read_csv(TAB / f"{name}.csv")


def stats():
    return {r["id"]: r for r in json.loads((HERE / "analysis/stats.json").read_text())["records"]}


def lab(v):
    return f"{half_up(v, 1 if v >= 1 else 2 if v >= 0.01 else 3)}%"


def fig_category_prevalence():
    d = T("category_prevalence").sort_values("pct")
    fig, ax = plt.subplots(figsize=(W1, 2.55))
    y = np.arange(len(d))
    # T8 (chains) is neither agent-specific nor general in stats.json (general = T4-T7, T9, T10); revised 2026-12-06
    col = [S[0] if a else S[2] if c == "T8" else S[1] for a, c in zip(d.agent_specific, d.category)]
    ax.barh(y, d.pct, color=col, height=0.62, edgecolor="white", linewidth=1)
    ax.errorbar(d.pct, y, xerr=[d.pct - d.ci_low, d.ci_high - d.pct], fmt="none", ecolor=INK2, elinewidth=0.6, capsize=1.2)
    for yi, v, h in zip(y, d.pct, d.ci_high):
        ax.text(h + 0.12, yi, lab(v), va="center", fontsize=6.2, color=INK)
    ax.set_yticks(y, [f"{c} {CAT_NAMES[c]}" for c in d.category], fontsize=6.3, color=INK)
    ax.set_xlabel("% of skills (primary population)")
    ax.set_xlim(0, d.ci_high.max() * 1.22)
    style(ax)
    ax.legend(handles=[Patch(color=S[0], label="Agent-specific (T1-T3)"), Patch(color=S[1], label="General"),
                       Patch(color=S[2], label="Chains (T8)")],
              frameon=False, fontsize=6.0, ncol=3, loc="upper center", bbox_to_anchor=(0.25, -0.2), handlelength=1)
    save(fig, "fig_category_prevalence_full", d)


def fig_subcategory():
    d = T("subcategory_prevalence")
    d = d[~d.subcategory.str.startswith("T1.7") & (d.skills >= 1)].sort_values("pct").tail(24)
    fig, ax = plt.subplots(figsize=(W1, 3.9))
    y = np.arange(len(d))
    agent = d.subcategory.str.match(r"T[123]\.")
    ax.barh(y, d.pct, color=[S[0] if a else S[1] for a in agent], height=0.66, edgecolor="white", linewidth=0.8)
    ax.set_xscale("log")
    for yi, v in zip(y, d.pct):
        ax.text(v * 1.08, yi, lab(v), va="center", fontsize=5.6, color=INK)
    ax.set_yticks(y, [f"{s} " + (str(l) if len(str(l)) <= 44 else str(l)[:43].rstrip(" ,(") + "…") for s, l in zip(d.subcategory, d.label)], fontsize=5.5, color=INK)
    ax.set_xlabel("% of skills (log scale)")
    ax.set_xlim(d.pct.min() * 0.6, d.pct.max() * 3)
    style(ax)
    ax.legend(handles=[Patch(color=S[0], label="Agent-specific"), Patch(color=S[1], label="General")], frameon=False,
              fontsize=6, ncol=2, loc="upper center", bbox_to_anchor=(0.2, -0.09))
    save(fig, "fig_subcategory_prevalence_full", d)


def fig_evidence_location():
    d = T("evidence_location_by_category").set_index("category")
    d = d.reindex([c for c in CAT_NAMES if c in d.index])
    shares = d[CTX_ORDER].div(d[CTX_ORDER].sum(axis=1), axis=0) * 100
    fig, ax = plt.subplots(figsize=(W1, 2.75))
    left = np.zeros(len(d))
    y = np.arange(len(d))
    for j, c in enumerate(CTX_ORDER):
        ax.barh(y, shares[c], left=left, color=S[j], height=0.64, label=c, edgecolor="white", linewidth=0.8)
        left += shares[c].to_numpy()
    ax.set_yticks(y, [f"{c} (n={int(n):,})" for c, n in zip(d.index, d["n"])], fontsize=6.2, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of reviewable findings by evidence location (%)\nT8: locations of chain member findings")
    style(ax)
    ax.legend(frameon=False, fontsize=5.6, ncol=2, loc="upper center", bbox_to_anchor=(0.42, -0.30))
    save(fig, "fig_evidence_location_full", shares.reset_index().assign(n=d["n"].to_numpy()))


def fig_strata():
    d = T("by_stratum")
    d = d.set_index("bin").reindex(["scripts", "supporting_no_scripts", "skill_md_only"]).reset_index()
    ms = [("any_pct", "Any reviewable"), ("agent_specific_pct", "Agent-specific"), ("general_pct", "General"),
          ("chain_pct", "Any chain")]  # by_stratum.chain_pct counts any chain, not only cross-file (revised 2026-12-06)
    fig, ax = plt.subplots(figsize=(W1, 2.1))
    h = 0.2
    for j, (col, name) in enumerate(ms):
        ys = np.arange(len(d)) + (1.5 - j) * h
        ax.barh(ys, d[col], height=h * 0.9, color=S[j], label=name, edgecolor="white", linewidth=0.5)
        for yy, v in zip(ys, d[col]):
            ax.text(v + 0.3, yy, lab(v), va="center", fontsize=5.4, color=INK)
    ax.set_yticks(range(len(d)), [f"{STRATUM_LABEL[b]}\n(n={n:,})" for b, n in zip(d.bin, d.skills)], fontsize=6.2,
                  color=INK)
    ax.invert_yaxis()
    ax.set_xlabel("% of skills in stratum")
    ax.set_xlim(0, d.any_pct.max() * 1.25)
    style(ax)
    ax.legend(frameon=False, fontsize=5.8, ncol=4, loc="upper center", bbox_to_anchor=(0.4, -0.28), handlelength=1)
    save(fig, "fig_prevalence_by_composition_full", d)


def fig_themes():
    d = T("agent_themes").sort_values("pct")
    fig, ax = plt.subplots(figsize=(W1, 2.4))
    y = np.arange(len(d))
    ax.barh(y, d.pct, color=S[0], height=0.62, edgecolor="white")
    ax.errorbar(d.pct, y, xerr=[d.pct - d.ci_low, d.ci_high - d.pct], fmt="none", ecolor=INK2, elinewidth=0.6, capsize=1.2)
    for yi, v, h, r in zip(y, d.pct, d.ci_high, d.repositories):
        ax.text(h + 0.08, yi, f"{lab(v)}  ({r:,} repos)", va="center", fontsize=5.6, color=INK)
    ax.set_yticks(y, d.theme, fontsize=6.2, color=INK)
    ax.set_xlabel("% of skills (primary population)")
    ax.set_xlim(0, d.ci_high.max() * 1.45)
    style(ax)
    save(fig, "fig_agent_themes_full", d)


def fig_theme_pairs():
    d = T("agent_theme_pairs")
    themes = T("agent_themes").sort_values("pct", ascending=False).theme.tolist()
    short = {t: t.split(" (")[0].replace("Instruction manipulation & remote instructions", "Instr. manipulation")
             .replace("Persistent agent config / memory", "Persistent config/memory")
             .replace("Outward actions without confirmation", "Unconfirmed outward action")
             .replace("Scheduling / recurring execution", "Scheduling")
             .replace("Approval/confirmation bypass", "Approval bypass") for t in themes}
    m = np.full((len(themes), len(themes)), np.nan)
    for r in d.itertuples():
        i, j = themes.index(r.a), themes.index(r.b)
        m[max(i, j), min(i, j)] = r.skills
    fig, ax = plt.subplots(figsize=(W1, 3.0))
    v = np.log10(np.where(np.isnan(m), np.nan, m))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue", ["#e6f0fb", "#257de0", "#0b3d78"])
    ax.imshow(v, cmap=cmap, aspect="auto")
    for i in range(len(themes)):
        for j in range(i):
            if not np.isnan(m[i, j]):
                ax.text(j, i, f"{int(m[i, j]):,}", ha="center", va="center", fontsize=4.8,
                        color="white" if v[i, j] > np.nanmax(v) * 0.6 else INK)
    ax.set_xticks(range(len(themes)), [short[t] for t in themes], rotation=55, ha="right", fontsize=5.4)
    ax.set_yticks(range(len(themes)), [short[t] for t in themes], fontsize=5.4)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Skills combining two agent-specific themes (log color)", fontsize=6.5, color=INK2)
    save(fig, "fig_agent_theme_pairs_full", d)


def fig_weighting():
    d = T("weighting_comparison")
    d = d[~d.category.str.startswith("cap:")].copy()
    d = d.set_index("category").reindex([c for c in CAT_NAMES if c in d.category.values]).reset_index()
    fig, ax = plt.subplots(figsize=(W1, 2.4))
    y = np.arange(len(d))
    for j, (col, name) in enumerate([("pct_unique", "Unique contents"), ("pct_occurrences", "Occurrence-weighted"),
                                     ("pct_repo_weighted", "Repository-weighted")]):
        ax.scatter(d[col], y, s=14, color=S[j], label=name, zorder=3, edgecolor="white", linewidth=0.6)
    for yi, lo, hi in zip(y, d[["pct_unique", "pct_occurrences", "pct_repo_weighted"]].min(axis=1),
                          d[["pct_unique", "pct_occurrences", "pct_repo_weighted"]].max(axis=1)):
        ax.plot([lo, hi], [yi, yi], color=GRID, linewidth=1.6, zorder=1)
    ax.set_xscale("log")
    ax.set_yticks(y, [f"{c} {CAT_NAMES[c]}" for c in d.category], fontsize=6.2, color=INK)
    ax.invert_yaxis()
    ax.set_xlabel("% (log scale)")
    style(ax)
    ax.legend(frameon=False, fontsize=5.8, ncol=3, loc="upper center", bbox_to_anchor=(0.2, -0.24), handletextpad=0.2, columnspacing=0.8)
    save(fig, "fig_weighting_full", d)


def fig_lorenz():
    d = T("lorenz_flagged")
    fig, ax = plt.subplots(figsize=(W1, 2.3))
    ax.plot(100 * d.cum_repo_share, 100 * d.cum_flagged_share, color=S[0], linewidth=2, label="Flagged skills")
    ax.plot([0, 100], [0, 100], color=GRID, linewidth=1, linestyle="--", label="Equal share")
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlabel("% of repositories with flagged skills (ranked by flagged count; symlog)")
    ax.set_ylabel("Cumulative % of flagged skills")
    style(ax, "both")
    ax.legend(frameon=False, fontsize=6)
    save(fig, "fig_repository_concentration_full", d)


def fig_sample_vs_full():
    d = T("sample_vs_full")
    keep = d[d.measure.isin(["any_reviewable", "agent_specific", "general", "chain", "high_priority"]) |
             d.measure.str.startswith("cat:")].copy()
    order = {m: i for i, m in enumerate(["any_reviewable", "agent_specific", "general", "chain", "high_priority"])}
    keep["_o"] = keep.measure.map(lambda m: order.get(m, 10 + int(m[5:]) if m.startswith("cat:T") else 99))
    keep = keep.sort_values("_o").drop(columns="_o")
    keep["name"] = keep.measure.str.replace("cat:", "", regex=False).map(
        lambda m: f"{m} {CAT_NAMES[m]}" if m in CAT_NAMES else m.replace("_", " "))
    keep = keep.iloc[::-1]
    fig, ax = plt.subplots(figsize=(W1, 3.0))
    y = np.arange(len(keep))
    ax.hlines(y, keep.sample_wilson_lo, keep.sample_wilson_hi, color=S[1], linewidth=1.4, label="Sample 95% CI")
    ax.scatter(keep.sample_pct, y, color=S[1], s=12, zorder=3, label="Official 13k sample", edgecolor="white",
               linewidth=0.5)
    ax.scatter(keep.full_pct, y, color=S[0], marker="D", s=11, zorder=4, label="Full dataset", edgecolor="white",
               linewidth=0.5)
    ax.set_xscale("symlog", linthresh=0.1)
    ax.set_yticks(y, keep.name, fontsize=5.8, color=INK)
    ax.set_xlabel("% of skills (symlog axis)")
    style(ax)
    ax.legend(frameon=False, fontsize=5.8, ncol=3, loc="upper center", bbox_to_anchor=(0.2, -0.13), handletextpad=0.2,
              columnspacing=0.8)
    save(fig, "fig_sample_vs_full", keep)


def fig_sensitivity():
    d = T("sensitivity").iloc[::-1]
    fig, ax = plt.subplots(figsize=(W1, 2.7))
    y = np.arange(len(d))
    cols = [("any_pct", "Any reviewable"), ("agent_specific_pct", "Agent-specific"), ("general_pct", "General"),
            ("high_pct", "High priority")]
    for j, (col, name) in enumerate(cols):
        ax.scatter(d[col], y, s=13, color=S[j], label=name, zorder=3, edgecolor="white", linewidth=0.5)
    short = [v.split(" ", 1)[1].replace("primary, ", "").replace("primary (eligible, non-corpus)", "primary (baseline)")
             .replace("excluding", "excl.")[:40] for v in d.variant]
    ax.set_yticks(y, short, fontsize=5.6, color=INK)
    ax.set_xlim(0, d.any_pct.max() * 1.12)
    ax.set_xlabel("% of skills")
    style(ax)
    ax.legend(frameon=False, fontsize=5.6, ncol=2, loc="upper center", bbox_to_anchor=(0.1, -0.16), handletextpad=0.2,
              columnspacing=0.8)
    save(fig, "fig_sensitivity_full", d)


def fig_chains():
    d = T("chain_prevalence").sort_values("skills")
    fig, ax = plt.subplots(figsize=(W1, 2.2))
    y = np.arange(len(d))
    ax.barh(y, d.skills, color=S[2], height=0.62, edgecolor="white")
    for yi, v, p in zip(y, d.skills, d.pct):
        ax.text(v * 1.05, yi, f"{v:,} ({lab(p)})", va="center", fontsize=5.6, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(d.skills.min() * 0.6, d.skills.max() * 6)
    ax.set_yticks(y, d.chain_rule.str.replace("_", " "), fontsize=5.8, color=INK)
    ax.set_xlabel("Skills with the combination (log scale)")
    style(ax)
    save(fig, "fig_chains_full", d)


def fig_popularity():
    a = T("by_stars")
    b = T("by_repo_size")
    fig, axs = plt.subplots(1, 2, figsize=(W1, 1.9), sharey=True)
    for ax, d, title in ((axs[0], a, "Repository stars"), (axs[1], b, "Skills in repository")):
        d = d[d.bin != "unknown"]
        x = np.arange(len(d))
        ax.bar(x - 0.2, d.any_pct, 0.38, color=S[0], label="Any reviewable", edgecolor="white")
        ax.bar(x + 0.2, d.high_pct * 10, 0.38, color=S[1], label="High priority ×10", edgecolor="white")
        ax.set_xticks(x, d.bin, fontsize=5.6, rotation=30)
        ax.set_title(title, fontsize=6.5, color=INK2)
        style(ax, "y")
    axs[0].set_ylabel("% of skills")
    fig.legend(*axs[1].get_legend_handles_labels(), frameon=False, fontsize=5.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 0.02))
    save(fig, "fig_popularity_size_full", pd.concat([a.assign(panel="stars"), b.assign(panel="repo_size")]))


def fig_scanner_gap():
    """Held-out (lockbox) comparison: share of alerts correct / security-relevant, and recall audit (existing results)."""
    tc = pd.read_csv(REPO / "results/skillguard_runs/heldout_v33/tables/tool_comparison.csv")
    names = {"SkillGuard V3.3": "SkillFathom V3.3", "Cisco 2.3.1": "Cisco skill-scanner", "MalSkills (SSOs)": "MalSkills"}
    tc = tc[tc.tool.isin(names)].copy()
    found = tc.recall_found.str.split("/", expand=True).astype(int)
    d = pd.DataFrame({"tool": tc.tool.map(names), "correct_pct": tc.correct_pct, "relevant_pct": tc.relevant_pct,
                      "recall_pct": 100 * found[0] / found[1], "recall_found": tc.recall_found,
                      "alerts_assessed": tc.alerts_assessed})
    rel = range(int(found[1].iat[0]))
    fig, ax = plt.subplots(figsize=(W1, 1.9))
    x = np.arange(len(d))
    for j, (col, name) in enumerate([("correct_pct", "Alert correct"), ("relevant_pct", "Alert security-relevant"),
                                     ("recall_pct", f"Recall (of {len(rel)} audited behaviors)")]):
        ax.bar(x + (j - 1) * 0.26, d[col], 0.24, color=S[j], label=name, edgecolor="white")
        for xi, v in zip(x + (j - 1) * 0.26, d[col]):
            ax.text(xi, v + 1.5, f"{v:.0f}", ha="center", fontsize=5.4, color=INK)
    ax.set_xticks(x, [t.replace(" ", "\n", 1) for t in d.tool], fontsize=6.0)
    ax.set_ylabel("%")
    ax.set_ylim(0, 112)
    style(ax, "y")
    ax.legend(frameon=False, fontsize=5.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.27))
    save(fig, "fig_heldout_scanner_comparison", d)


def half_up(x, dp=1):
    """Round half up (as the paper macros do), not Python's binary round-half-even."""
    from decimal import ROUND_HALF_UP, Decimal
    return format(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-dp), rounding=ROUND_HALF_UP), "f")


def fig_skillmd_vs_full():
    """SKILL.md-only vs full-folder detection: Cisco (main1000, next1000 runs) and SkillFathom on the full dataset.

    Revised 2026-12-06 (paper pipeline review): main1000 values are read from cisco_by_configuration.csv instead of
    being typed in, and shown for each configuration separately (the earlier row paired SKILL.md-only/default 1.7%
    with full-folder/behavioral 9.6% under the label "default scan"); next1000 uses the subset excluding research-
    corpus repositories, as population_stats.json and the paper macros do. next1000 has SKILL.md-only results only
    for the default configuration and full-folder results only for the behavioral one, so its row stays mixed and is
    marked with an asterisk.
    """
    m1 = pd.read_csv(next(iter((REPO / "results/skillguard_runs/main1000/consolidated").glob(
        "*/tables/cisco_by_configuration.csv")))).set_index("measure").weighted_pct
    n1 = pd.read_csv(REPO / "results/skillguard_runs/next1000/analysis/2026-11-23_040133/prevalence.csv")
    n1 = n1[n1.subset == "excluding research-corpus repositories"].set_index("measure").weighted_pct
    st = stats()
    c = "Cisco security finding: "
    rows = [
        {"experiment": "Cisco, initial 1k, default", "skill_md_only_pct": float(m1[c + "SKILL.md only | default"]),
         "full_folder_pct": float(m1[c + "Full folder | default"]),
         "source": "main1000 cisco_by_configuration.csv (design-weighted), default analyzers in both scopes"},
        {"experiment": "Cisco, initial 1k, +behavioral", "skill_md_only_pct": float(m1[c + "SKILL.md only | behavioral"]),
         "full_folder_pct": float(m1[c + "Full folder | behavioral"]),
         "source": "main1000 cisco_by_configuration.csv (design-weighted), behavioral analyzer in both scopes"},
        {"experiment": "Cisco, extended 1k*", "skill_md_only_pct": float(n1["cisco_core_skillmd_default"]),
         "full_folder_pct": float(n1["cisco_core_full_behavioral"]),
         "source": "next1000 prevalence.csv, excluding research corpus (design-weighted); SKILL.md default vs "
                   "full-folder behavioral"},
        {"experiment": "SkillFathom, full release", "skill_md_only_pct": st["prev.skillmd_only_flag"]["pct"],
         "full_folder_pct": st["prev.any_reviewable"]["pct"], "source": "fulldataset_v33 stats.json (unweighted, primary)"},
    ]
    d = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(W1, 2.0))
    y = np.arange(len(d))
    ax.hlines(y, d.skill_md_only_pct, d.full_folder_pct, color=GRID, linewidth=2)
    ax.scatter(d.skill_md_only_pct, y, color=S[1], s=16, zorder=3, label="SKILL.md only", edgecolor="white")
    ax.scatter(d.full_folder_pct, y, color=S[0], s=16, zorder=3, label="Full folder", edgecolor="white")
    for yi, a_, b_ in zip(y, d.skill_md_only_pct, d.full_folder_pct):
        ax.text(b_ + 0.35, yi, f"{half_up(b_)}%", fontsize=5.6, color=INK, va="center")
        ax.text(a_, yi - 0.14, f"{half_up(a_)}%", fontsize=5.6, color=INK, ha="center", va="bottom")
    ax.set_yticks(y, d.experiment, fontsize=6, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, d.full_folder_pct.max() * 1.25)
    ax.set_xlabel("% of skills flagged")
    style(ax)
    ax.legend(frameon=False, fontsize=5.8, ncol=2, loc="upper center", bbox_to_anchor=(0.3, -0.36))
    fig.text(0.01, 0.0, "* SKILL.md-only: default analyzers; full folder: behavioral analyzer", fontsize=5, color=INK,
             ha="left", va="bottom")
    save(fig, "fig_skillmd_vs_full_folder", d)


def main():
    failed = []
    for f in (fig_category_prevalence, fig_subcategory, fig_evidence_location, fig_strata, fig_themes, fig_theme_pairs,
              fig_weighting, fig_lorenz, fig_sample_vs_full, fig_sensitivity, fig_chains, fig_popularity,
              fig_scanner_gap, fig_skillmd_vs_full):
        try:
            f()
            print("ok", f.__name__)
        except Exception as exc:  # noqa: BLE001
            print("FAILED", f.__name__, type(exc).__name__, exc)
            failed.append(f.__name__)
    if failed:
        raise SystemExit(f"{len(failed)} figure(s) failed: {failed}")


if __name__ == "__main__":
    main()
