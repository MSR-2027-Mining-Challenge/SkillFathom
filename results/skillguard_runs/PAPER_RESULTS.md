# Paper results index (MSR 2027, GitSkills): SkillFathom V3.3

All numbers are reproducible from committed scripts and data. All precision and recall figures rest on blind AI-assisted labels: agreement with a second AI rater is detection κ 0.89 (held-out) and 0.89 (development). None is human-validated. SkillFathom findings are capabilities, not confirmed vulnerabilities.

**Paper draft basis:** [`PAPER_RESULTS_BY_RQ.md`](PAPER_RESULTS_BY_RQ.md) — findings by RQ1–RQ3, contributions, competitor positioning (incl. Sanko & Tian 2026), remaining necessary work, rename proposal.

## Headline numbers

| Claim | Value | Source |
|---|---|---|
| Held-out precision, SkillFathom V3.1 → V3.2 → V3.3 (claim correct) | 69.3 → 77.5 → **87.3%** | `heldout_v33/tables/tool_comparison.csv` |
| Held-out security-relevant alert share, V3.3 vs Cisco vs MalSkills SSOs | **70.6%** vs 10.9% vs 16.6% | same |
| Held-out correct-and-accurately-labelled alerts, V3.3 vs Cisco | 66.7% vs 34.6% | same |
| Held-out recall: audited security-relevant behaviors located (±3 lines), any tool | 19/73 (26%) by any of the five tools incl. prototypes V3.1/V3.2; **18/73** by any of the three final tools; V3.3 9, MalSkills 10, Cisco 3 (corrected 2026-12-06: 19 was quoted next to the three final tools) | `heldout_v33/tables/recall_audit.csv` |
| Median runtime per skill: V3.3 / Cisco behavioral / MalSkills static | 30 ms / 2.5 s / 16.5 s | `heldout_v33/summary.json` |
| Census: skills with ≥ 1 reviewable finding (11,229 eligible, non-corpus) | **13.7%** (12.9–14.5) | `fullsample_v33/stats.json` |
| Census: agent-specific (T1–T3) vs general (T4–T7, T9, T10) categories | 11.9% vs 3.0% | same |
| Census: findings in prose or metadata vs code | 50% vs 11% (37% documented examples) | `fullsample_v33/figures/fig_evidence_context` |
| Census: skills with scripts vs SKILL.md-only | 24.4% vs 10.8% | `fullsample_v33/tables/category_prevalence.csv` |
| Census: external agent launches / with bypass flags / scheduled unattended | 165 / 24 / 5 skills | `fullsample_v33/tables/` |
| Census: untrusted input + unscoped shell (lethal-trifecta precondition) | 152 skills (1.35%) | `fullsample_v33/tables/chain_prevalence.csv` |

## Figures (PDF for the paper, PNG previews)

| Figure | File |
|---|---|
| Held-out comparison of five tools (correct / correct + accurate / relevant) | `heldout_v33/figures/fig_heldout_tools.pdf` |
| Census category prevalence with 95% cluster CIs | `fullsample_v33/figures/fig_category_prevalence.pdf` |
| Census category prevalence by stratum | `fullsample_v33/figures/fig_category_by_stratum.pdf` |
| Where the evidence is (evidence location per category) | `fullsample_v33/figures/fig_evidence_context.pdf` |

## LaTeX tables

- `heldout_v33/tables/tool_comparison.tex`
- `fullsample_v33/tables/category_prevalence.tex`
- `fullsample_v33/tables/capability_prevalence.tex`
- `fullsample_v33/tables/chain_prevalence.tex`

## Reports

| Report | What |
|---|---|
| [`heldout_v33/REPORT_heldout.md`](heldout_v33/REPORT_heldout.md) | Lockbox evaluation: protocol, exposure, contamination, results, case studies |
| [`fullsample_v33/REPORT_fullsample.md`](fullsample_v33/REPORT_fullsample.md) | Census of 13,000 skills: prevalence, categories, chains, case studies |
| [`v33_dev/REPORT_v33_dev.md`](v33_dev/REPORT_v33_dev.md) | V3.3 development evaluation (open data) |
| [`v33_investigation/SUMMARY.md`](v33_investigation/SUMMARY.md) | The investigation and taxonomy behind V3.3 |

## Threats to validity (for the paper)

- **Labels:** AI-assisted, with second-rater κ reported, and no human validation.
- **Exposure:** item-level lockbox outputs of the other tools were public for about 18 hours on 2026-11-23. V3.3 was frozen and its evaluation script committed before the lockbox was opened.
- **Contamination:** 6 of 250 lockbox skills are near-duplicates or corpus skills, and excluding them changes precision by ≤ 2 points.
- **Static analysis:** low recall for every tool, so prevalence is a lower bound.
- **Incomplete folders:** 5.6% of census skills lack some sibling text.
- **Clustering:** census CIs use a repository cluster bootstrap.
- **Tool name:** "SkillGuard" collides with Pan et al. (arXiv 2606.03024) and must be disambiguated in the paper.
