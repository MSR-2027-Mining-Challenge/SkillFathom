# fulldataset_v33: frozen SkillFathom V3.3.0 (formerly SkillGuard) on the full GitSkills release

Start with **[REPORT_fulldataset.md](REPORT_fulldataset.md)** (comprehensive) or
**[PAPER_RESULTS_FULL_BY_RQ.md](PAPER_RESULTS_FULL_BY_RQ.md)** (concise, by RQ).

## Documents

| File | Content |
|---|---|
| [DATASET_AND_ELIGIBILITY.md](DATASET_AND_ELIGIBILITY.md) | dataset version and source, units, listings vs contents, eligibility audit and bias |
| [RESEARCH_CORPUS.md](RESEARCH_CORPUS.md) | which repositories and paths are removed or reported separately, and why |
| [BENCHMARK_AND_PERFORMANCE.md](BENCHMARK_AND_PERFORMANCE.md) | reproduction, 100k benchmark, full-run performance, the two analyzer errors |
| [OUTPUT_SCHEMA.md](OUTPUT_SCHEMA.md) | layout and columns of the saved per-skill and per-finding results, with DuckDB query examples |
| [SAMPLE_VS_FULL.md](SAMPLE_VS_FULL.md) | 13k census sample vs full release |
| [SENSITIVITY.md](SENSITIVITY.md) | 12 population and weighting variants |
| [FIGURES.md](FIGURES.md) | every figure, its RQ and whether it deserves paper space |
| [CASE_STUDIES.md](CASE_STUDIES.md) | 8 case studies with evidence locations |
| [exploratory/DISCOVERY_LOG.md](exploratory/DISCOVERY_LOG.md) | independent read-only review of 78 skills: discoveries D1–D20 |
| [PROPOSED_RULES.md](PROPOSED_RULES.md) | detection and taxonomy proposals (not applied) |
| [UNRESOLVED_ISSUES.md](UNRESOLVED_ISSUES.md) | open decisions, validity gaps, follow-ups |
| [PROGRESS_LOG.md](PROGRESS_LOG.md) | decisions with reasons, timeline, resume commands |

**Paper integration:** LaTeX macros, tables and figure copies are generated from the files below by
[`../paper/build_paper_package.py`](../paper/README.md); verification results are in
[`../paper/VERIFICATION_REPORT.md`](../paper/VERIFICATION_REPORT.md).

## Machine-readable results (tracked)

- `analysis/stats.json`, `stats.csv`: every statistic for the full release (id, population, numerator, denominator,
  pct, CI, method, unit, weighting, criteria, limitations), for a LaTeX macro generator.
- `analysis/population_stats.json`, `.csv`: the same schema for each separately evaluated population (13k census,
  full, main1000, next1000, held-out 250, exploratory 78). Populations are never pooled.
- `analysis/tables/*.csv`: all analysis tables. `figures/`: PDF, PNG and `figures/data/*.csv`.
- `validation/`: reproduction checks; `run_performance.json` (scan timing and batch facts, extracted from the local
  scan metadata by `extract_run_performance.py`). `audit/`: dataset audit. `research_corpus_repos.csv`: corpus labels.
- `exploratory/`: selection manifest (`candidates.csv`), assessments, probe sizing.

Large data (the mirror, batches, raw scans, consolidated Parquet results, review exports) stay under `data/full/`
(git-ignored).

## Reproduce (from the repository root, Python 3.14 venv)

```bash
# 1 data: download the HF mirror at the pinned revision into data/full/hf_parquet (see DATASET_AND_ELIGIBILITY.md §1)
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/build_index.py            # index + batch content (~8 min)
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/audit_dataset.py
# 2 reproduction on the 13k sample
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/prepare_sample.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/run_scan.py --work data/full/work_sample --out data/full/scans/sample13k_repro --workers 8 --tmp <tmpdir>
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/compare_sample.py
# 3 full scan (resumable; ~2.5 h with 8 workers)
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/run_scan.py --work data/full/work --out data/full/scans/full_v330 --workers 8 --tmp <tmpdir>
# 4 labels, results, statistics, figures
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/classify_corpus.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/consolidate.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/analyze_full.py --boot 1000
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/population_stats.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/figures_full.py
# 5 exploratory (optional; exports untrusted text to data/full/review for reading only)
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/select_exploratory.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/exploratory/probe_prevalence.py
```

**Safety.** Skill content is untrusted research data. The pipeline writes it to temporary folders only for static
analysis. Nothing from the dataset is executed or contacted. Stored excerpts are truncated and secret-redacted;
sensitive capabilities keep only file and line.
