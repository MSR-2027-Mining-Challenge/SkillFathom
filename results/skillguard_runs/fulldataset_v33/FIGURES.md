# Figure guide

All figures are produced by `figures_full.py` from `analysis/tables/*.csv`, `analysis/stats.json` and the committed
held-out and next1000 tables. Each figure has a vector PDF (paper), a 300-dpi PNG (preview) and its plotting data in
`figures/data/<name>.csv`.
- Width: 3.5 in (IEEE single column); 5.6–7 pt text.
- Palette: the validated six-colour categorical palette (blue, orange, green, amber, pink, dark green), in fixed
  order. Every figure with ≥ 2 series has a legend or direct labels, and every figure has a data CSV, so identity never
  relies on colour alone.
- Regenerate: `.venv/bin/python -I results/skillguard_runs/fulldataset_v33/figures_full.py`.

**This is the complete exploratory and supplementary collection.** The six results figures used in the manuscript
are drawn from the verified LaTeX macros by `../paper/generate_figures.py`, under the file names of the Overleaf
project: `fig_category_prevalence_full`, `fig_agent_behavior_prevalence` (refined from `fig_agent_themes_full`),
`fig_evidence_location_full`, `fig_scanner_detection_gap` (new, from the held-out recall audit),
`fig_prevalence_by_composition_full` and `fig_skillmd_vs_full_folder` (coverage, RQ3). Four of them share a file name
with a figure below. Those four are refined versions, and the files here are their earlier drafts.
`../paper/build_paper_package.py` exports the results figures to `paper/overleaf_export/figures/` and the rest of this
collection, with the optional `fig_heldout_comparison` and `fig_headline_populations`, to
`paper/overleaf_export/supplementary/`. See `paper/overleaf_export/INTEGRATION_GUIDE.md`, Section 6.

| Figure | RQ | Shows | Paper space? |
|---|---|---|---|
| `fig_category_prevalence_full` | RQ1 | % of primary skills per category T1–T10 with bootstrap CIs; agent-specific vs general colour | **Yes**: headline figure; replaces the census version |
| `fig_evidence_location_full` | RQ1/RQ3 | Share of reviewable findings by evidence location per category, **now including T8** (chain member locations) | **Yes**: core "beyond code" evidence; fixes the missing T8 |
| `fig_prevalence_by_composition_full` | RQ3 | Flag rates by stratum (any, agent-specific, general, any chain) | **Yes**, or merge into a table |
| `fig_skillmd_vs_full_folder` | RQ3 | SKILL.md-only vs full-folder flag rates: Cisco main1000 per configuration (default; + behavioral), Cisco next1000 (mixed configuration, marked), SkillFathom (full). Revised 2026-12-06: values read from the main1000 table instead of typed in, next1000 corpus-excluded subset | **Yes**: compact RQ2 contrast; caption must state the different sets and weighting |
| `fig_heldout_scanner_comparison` | RQ2 | Held-out alert correctness and security relevance, recall of 73 audited behaviors, per tool | **Yes** (or the existing held-out table) |
| `fig_agent_themes_full` | RQ1 | Ten agent themes with % of skills and repository counts | Maybe: strong for the agent-specific narrative; overlaps with the subcategory figure |
| `fig_agent_theme_pairs_full` | RQ1 | Heatmap of skills combining two agent themes | Maybe: supports the "orchestration" pattern; use if there is space for co-occurrence |
| `fig_subcategory_prevalence_full` | RQ1 | Top 24 subcategories, log axis | Appendix |
| `fig_chains_full` | RQ1 | Skills per chain rule (log axis) | Appendix |
| `fig_sample_vs_full` | validity | 13k sample (Wilson CI) vs full release per measure | Appendix or one sentence in text |
| `fig_sensitivity_full` | validity | Headline measures under 12 population and weighting variants | Appendix: robustness |
| `fig_weighting_full` | RQ1 | Categories by unique contents, occurrences and repository weighting | Appendix |
| `fig_repository_concentration_full` | RQ1 | Lorenz-type curve of flagged skills over repositories | Appendix; the text statistic is enough ("top-100 repositories hold 11.8%") |
| `fig_popularity_size_full` | RQ1 | Flag rate by repository stars and repository size | Appendix; the length and composition confounders matter more |

**Why T8 was missing before.** The census figure (`fullsample_v33`) was built from the findings table, and chains are
stored separately, so T8 had no row. `fig_evidence_location_full` adds T8 from the locations of each chain's member
findings (`evidence_location_by_category.csv`, row T8: 83,058 member findings). Chains are the one category where
executable code is the most common location (48%).

**Revisions on 2026-12-06 (paper pipeline review).**
- Value labels now round half up, as the LaTeX macros do. Python's binary rounding had printed three labels one unit
  lower (Scheduling 0.73→0.74%, T3.5 0.73→0.74%, T8.4 0.35→0.36%).
- PDFs no longer embed a creation date, so rerunning `figures_full.py` on unchanged inputs gives byte-identical files.
- The script now exits with an error if any figure fails; before, it printed "FAILED" and exited normally.
- `fig_skillmd_vs_full_folder` was revised as described in the table above.

**Revisions on 2026-12-06 (figure refinement).**
- `fig_category_prevalence_full` coloured T8 (chains) as a general category although its legend named only
  agent-specific and general. T8 now has its own colour and legend entry.
- `fig_prevalence_by_composition_full` labelled the chain series "Cross-file chain", but it plots `chain_pct`, the share
  of skills with any chain (single-file chains included). The label now reads "Any chain".
- The manuscript versions of the selected figures are in `../paper/` (see above); this collection keeps all 14.
- Caption details for the results figures: T8 means behavioral chains (within one file or across files), not only
  cross-file chains; the coverage figure (`fig_skillmd_vs_full_folder`, RQ3) separates Cisco's restricted-scope
  SKILL.md-only scans from the analyzer's SKILL.md-only estimate, which is derived from the evidence locations of one
  full-folder scan.
