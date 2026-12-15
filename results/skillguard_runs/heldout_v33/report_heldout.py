"""Tables and figures for the held-out evaluation (after run_heldout.py metrics).

Writes heldout_v33/tables/{tool_comparison.csv,.tex, rater_agreement.csv} and
heldout_v33/figures/fig_heldout_tools.{pdf,png}. Labels are AI-assisted and provisional.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
NAMES = {"skillguard_v3.1": "SkillGuard V3.1", "skillguard_v3.2": "SkillGuard V3.2", "skillguard_v3.3": "SkillGuard V3.3",
         "cisco": "Cisco 2.3.1", "malskills": "MalSkills (SSOs)"}


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def kappa(pairs):
    cats = sorted({x for p in pairs for x in p})
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == c for a, _ in pairs) / n) * (sum(b == c for _, b in pairs) / n) for c in cats)
    return round(po, 3), round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0


def main():
    s = json.loads((HERE / "summary.json").read_text())
    (HERE / "tables").mkdir(exist_ok=True)
    (HERE / "figures").mkdir(exist_ok=True)
    rows = []
    for t, name in NAMES.items():
        p, e = s["per_tool"][t], s["exclusive_items_by_location"][t]
        r = s["recall_audit"][t]
        rows.append({"tool": name, "skills_flagged": s["skills_flagged_of_250"].get(t if t != "malskills" else "malskills_sso"),
                     "alerts_assessed": p["n"], "correct_pct": p["correct_pct"],
                     "correct_accurate_pct": p["correct_accurate_pct"], "relevant_pct": p["relevant_pct"],
                     "concerning": p["concerning"], "exclusive_correct_pct": e.get("correct_pct"),
                     "exclusive_relevant_pct": e.get("relevant_pct"),
                     "recall_found": f"{r['found']}/{r['n']}"})
    rt = s["runtime"]
    rmap = {"SkillGuard V3.1": rt["v3.1"], "SkillGuard V3.2": rt["v3.2"], "SkillGuard V3.3": rt["v3.3"],
            "Cisco 2.3.1": rt["cisco_full_behavioral"], "MalSkills (SSOs)": rt["malskills_static"]}
    for r in rows:
        r["median_ms_per_skill"] = rmap[r["tool"]]["median_ms"]
    with (HERE / "tables/tool_comparison.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    cols = [("tool", "Tool"), ("skills_flagged", "Flagged"), ("alerts_assessed", "Alerts"), ("correct_pct", "Correct %"),
            ("correct_accurate_pct", "Corr.+label %"), ("relevant_pct", "Relevant %"), ("concerning", "Concern."),
            ("recall_found", "Recall"), ("median_ms_per_skill", "ms/skill")]
    lines = ["\\begin{table}[t]", "\\centering", "\\footnotesize",
             "\\caption{Held-out comparison on the 250 lockbox skills (blind AI-assisted labels; Cisco and MalSkills "
             "alerts sampled and weighted). Recall: audited security-relevant behaviors with an alert within $\\pm$3 lines.}",
             "\\label{tab:heldout}", "\\begin{tabular}{l" + "r" * (len(cols) - 1) + "}", "\\toprule",
             " & ".join(c[1].replace("%", "\\%") for c in cols) + " \\\\", "\\midrule"]
    for r in rows:
        lines.append(" & ".join(str(r[c[0]]) for c in cols) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (HERE / "tables/tool_comparison.tex").write_text("\n".join(lines) + "\n")

    # agreement (second rater on a 40-item subset)
    agr = []
    r2p = HERE / "rater2/rater2_labels.csv"
    if r2p.exists():
        r1 = {}
        for p in sorted((HERE / "labels").glob("alerts_*.csv")):
            for r in rcsv(p):
                r1[r["item_id"]] = r
        r2 = {r["item_id"]: r for r in rcsv(r2p)}
        for f in ("detection", "context_label", "security_relevance"):
            po, k = kappa([(r1[i][f], r2[i][f]) for i in r2 if i in r1])
            agr.append({"field": f, "n": len(r2), "percent_agreement": po, "cohen_kappa": k})
        with (HERE / "tables/rater_agreement.csv").open("w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, fieldnames=list(agr[0].keys()))
            w.writeheader()
            w.writerows(agr)

    # figure: three precision measures per tool (grouped horizontal bars)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "pdf.fonttype": 42})
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    measures = [("correct_pct", "Claim correct"), ("correct_accurate_pct", "Correct + accurate label"),
                ("relevant_pct", "Relevant")]
    names = [r["tool"] for r in rows][::-1]
    data = {r["tool"]: r for r in rows}
    h = 0.26
    for j, (k, lab) in enumerate(measures):
        ys = [i + (1 - j) * h for i in range(len(names))]
        vs = [data[n][k] for n in names]
        ax.barh(ys, vs, height=h * 0.92, color=PALETTE[j], label=lab, edgecolor="white", linewidth=0.6)
        for y, v in zip(ys, vs):
            ax.text(v + 1, y, f"{v:.0f}", va="center", fontsize=5.5, color=INK)
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, color=INK)
    ax.set_xlim(0, 112)
    ax.set_xlabel("Share of assessed alerts (%, sampling-weighted)", color=INK2)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=6.5)
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.38, -0.2), ncol=3)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(HERE / f"figures/fig_heldout_tools.{ext}", dpi=300)
    print(json.dumps(rows, indent=1))
    print(agr)


if __name__ == "__main__":
    main()
