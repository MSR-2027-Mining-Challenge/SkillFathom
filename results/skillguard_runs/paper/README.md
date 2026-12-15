# paper: reproducible numbers, tables and figures for the manuscript

*Beyond Code: Mining Security-Relevant Behaviors in Agent Skills.* The analyzer is SkillFathom (`\toolname`), formerly
SkillGuard; the frozen V3.3.0 source files and earlier artifacts keep the old name so their hashes stay valid.

The manuscript takes every number, table and figure from saved experiment outputs through this pipeline. Nothing is
typed by hand, and no scan, Cisco or MalSkills run is repeated.

## One command

```bash
.venv/bin/python -I results/skillguard_runs/paper/build_paper_package.py            # verify, macros, tables, results figures
.venv/bin/python -I results/skillguard_runs/paper/build_paper_package.py --regenerate-figures   # also redraw the exploratory collection
.venv/bin/python -m unittest tests.test_paper_results -v                             # validation tests
```

Output: [`overleaf_export/`](overleaf_export/). Upload instructions, macro conventions and example sentences are in
[`overleaf_export/INTEGRATION_GUIDE.md`](overleaf_export/INTEGRATION_GUIDE.md). Every macro is listed in
[`overleaf_export/MACRO_REFERENCE.md`](overleaf_export/MACRO_REFERENCE.md).

## Files

| File | Role |
|---|---|
| `paperlib.py` | strict source access (missing file/key/row raises `MissingStatistic`), half-up formatting, LaTeX escaping, macro registry with name and duplicate validation, `.tex` writer |
| `macro_specs.py` | the declarative list of macros, grouped by population. Each macro names its source file and key; no value is written in the code |
| `verify_stats.py` | consistency checks of the saved statistics (arithmetic, intervals, denominators, partitions, tables vs JSON, per-population files vs their experiments, numbers quoted in the reports) and the documented discrepancies; writes `VERIFICATION_REPORT.md` and `verification.json` |
| `generate_macros.py` | writes `results_macros.tex`, `macros.json`, `macros.csv` and `MACRO_REFERENCE.md` |
| `generate_tables.py` | writes 12 LaTeX tables; cells reference the macros, tool names use `\toolname` |
| `generate_figures.py` | draws the 6 results figures (file names fixed by the Overleaf project) and 2 optional figures from the macro registry; every printed label is a macro's formatted value; writes PDF, PNG preview and `figure_data/<figure>.csv` (macro, raw value, label per plotted value). The analyzer's printed name is `TOOL_LABEL` |
| `build_paper_package.py` | runs everything in order: verify, macros, tables, results figures (`figures/`, `previews/`, `figure_data/`), optional figures and the exploratory collection in `supplementary/` (collection figures whose file name is now a results figure are not copied); writes `MANIFEST.json` |
| `VERIFICATION_REPORT.md` | result of the last verification: checks, documented discrepancies and corrections |
| `overleaf_export/` | the package for Overleaf (generated, except `INTEGRATION_GUIDE.md`) |
| `../../../tests/test_paper_results.py` | unit and end-to-end tests |

## Inputs (all committed, small)

| Population | Inputs |
|---|---|
| GitSkills release, full release | `fulldataset_v33/analysis/stats.json`, `analysis/tables/*.csv`, `audit/dataset_audit.json`, `audit/exclusion_by_repo_size.csv`, `research_corpus_repos.csv`, `validation/*.json` (incl. `run_performance.json`, extracted once from the local scan metadata by `fulldataset_v33/extract_run_performance.py`) |
| 13k sample census | `fullsample_v33/stats.json` |
| initial 1,000 (main1000) | `main1000/consolidated/2026-11-16_012423_4runs/summary.json`, `tables/cisco_by_configuration.csv` |
| extended 1,000 (next1000) | `next1000/analysis/2026-11-23_040133/summary.json`, `prevalence.csv`, `next1000/manifests/*_skill_ids.csv` |
| development set | `v33_dev/eval/summary.json`, `final_metrics.json`, `v33_dev/benchmark/benchmark_v33.json` |
| held-out lockbox | `heldout_v33/summary.json`, `freeze.json`, `tables/tool_comparison*.csv`, `rater_agreement.csv`, `contamination_sensitivity.csv`, `recall_audit.csv` |
| exploratory review | `fulldataset_v33/exploratory/assessments_all.csv`, `probe_prevalence.csv`, `DISCOVERY_LOG.md`, `CASE_STUDIES.md`, `PROPOSED_RULES.md` |

The sha256 of every input file is written into `results_macros.tex` and `macros.json`.

## Guarantees and how they are tested

- **No hard-coded values:** `macro_specs.py` holds names, meanings and source keys only. A macro whose key is missing,
  whose CSV cell is empty or whose stored percentage disagrees with its counts stops the build (tests break a temporary
  copy of the inputs to prove it).
- **Valid, unique names:** letters only, checked before writing; definitions use `\newcommand`, so a clash with an
  existing LaTeX command also fails at compile time.
- **Populations kept apart:** the macro prefix names the population, and a test checks every macro's population against
  its prefix.
- **Deterministic:** no timestamps (inputs are identified by hash); two builds are byte-identical (tested). Figure PDFs
  carry no creation date.
- **Export is current:** a test rebuilds into a temporary folder and compares with the committed `overleaf_export/`
  (macros, tables and manuscript figures).
- **Figures agree with the text:** a test checks every printed figure label against its macro, that the results
  figures keep their Overleaf file names, and that every candidate figure is exported exactly once (results figure
  or `supplementary/`).
- **Held-out recall by family:** `macro_specs.recall_families` checks that `heldout_v33/tables/recall_audit.csv`
  reproduces `summary.json` (per-category counts, each tool's overall recall) and that the family rows add up; the
  mapping of audit categories to T1–T10 is `AUDIT_TAXONOMY` there.
- **Raw values kept:** each `.tex` line ends with the unrounded value and its source; `macros.json` and `macros.csv`
  hold raw value, formatted value, meaning, denominator, population, weighting and source.

## When results change

Rerun the build. If verification reports an `error`, a saved statistic disagrees with another one. Investigate it,
fix the analysis that produced it (never the generated files), and either fix the cause or add an explained entry to
the documented discrepancies in `verify_stats.py`. Commit the new export together with the changed results.
