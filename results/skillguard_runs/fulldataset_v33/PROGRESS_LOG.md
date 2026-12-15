# Progress log: full-GitSkills investigation (branch `fulldataset-v33`)

Analyzer: frozen SkillFathom V3.3.0 (formerly SkillGuard; combined sha256 `e40dc4dd…`). The frozen source files and
saved artifacts keep the old name. The detection logic was not modified; `run_scan.py` refuses to start if the analyzer hash differs.

## Decisions (with reasons)

| Date | Decision | Why |
|---|---|---|
| 2026-12-06 | New branch `fulldataset-v33` from `skillguard-v3.3` @ efd9891 | isolate from the evaluated analyzer branch |
| 2026-12-06 | Use the HF Parquet mirror (pinned rev `ebab174`) instead of the 44 GB Zenodo SQLite | 15× faster download; checksummed; row counts identical to Zenodo; 13k subset exact (DATASET_AND_ELIGIBILITY.md §1, §5) |
| 2026-12-06 | DuckDB index + per-batch Parquet content (2,000 skills/batch, file_sha order) | no full DB in memory; batches are independent units for resume |
| 2026-12-06 | One worker process per batch, atomic batch directories, per-skill journal, soft (300 s) and hard (3,600 s) timeouts | resumable without duplicates; hangs isolated to one skill |
| 2026-12-06 | Scan **all** 1,877,981 representatives; eligibility applied at analysis time | lets every eligibility variant be computed without rescanning |
| 2026-12-06 | Keep notebook-03 eligibility as the primary population; add sensitivity variants | continuity with census; truncation exclusions are concentrated in 723 aggregator repos |
| 2026-12-06 | Research corpus = 13k list + curated corpora + fixture paths of scanner repos (+ concentration review) | the full release contains many more adversarial corpora than the sample |
| 2026-12-06 | Keep file/line for sensitive capabilities; no excerpt; other excerpts redacted, ≤200 chars | evidence references without storing credentials |
| 2026-12-06 | Benchmark on 100,000 skills (batches 0–49) before the full run | ~5% of the population; random wrt content (hash order) |
| 2026-12-06 | Concentration review after the scan + generic malicious-fixture path rule | exploratory review found a planted scanner fixture among "rare behaviors"; 471 more representatives moved to the research corpus |
| 2026-12-06 | Keep the 2 analyzer errors as `error:IndexError`, do not patch | analyzer frozen; effect < 0.0002 pp |
| 2026-12-06 | Separate `population_stats.json` per evaluated population | brief: populations must not be pooled; one schema for the macro generator |

## Timeline

1. Inspected the repository, memory notes, census (`fullsample_v33`), held-out and comparison reports.
2. Downloaded and verified the mirror (78/78 sha256 OK); built the index (44 s) and the batch content (939 batches, 420 s; one partitioned export ran out of memory and was replaced by chunked export).
3. **Reproduction:** the new pipeline on the 13,000 sample is identical to the committed census for 13,000/13,000 skills (`validation/sample_reproduction.json`).
4. **Benchmark:** 100,000 skills in 746 s with 8 workers (134 skills/s; mean 54 ms/skill; p99 0.58 s; max 12.6 s); 0 errors or timeouts; max worker RSS 353 MB; 15 MB of output. Projection for the full run: ≈ 3.7–4 h, ≈ 300 MB.
5. Committed the pipeline (ff54459), then started the full run. It resumes after the benchmark batches. The benchmark batches were scanned with the same analyzer sha and scripts identical to ff54459, which was committed seconds later; `run.json` of that invocation shows git head efd9891.
6. While the scan ran: dataset and eligibility audit, corpus classification, analysis and figure scripts (developed on partial data), exploratory selection (78 skills, 8 strata) and four read-only review passes.
7. Full scan finished: 939/939 batches, 2.44 h wall in total; 1,877,979 ok, 2 analyzer errors, 0 timeouts or hung skills.
8. The full run restricted to the 13k sample is identical to the reproduction run (`validation/full_vs_repro_13k.json`).
9. Concentration review and reclassification (230 corpus repositories, 14,233 representatives); final consolidate, analysis (B = 1,000), population stats and figures (layout checked visually; legend and label fixes).
10. Keyword sizing of exploratory patterns (`exploratory/probe_prevalence.py`); discovery log, case studies, proposed rules, sample-vs-full, sensitivity, reports.
11. (2026-12-06) Paper pipeline (`../paper/`): verification of all saved statistics (80 checks ok, 16 documented discrepancies, 0 unexplained), 1,530 LaTeX macros, 12 tables using `\toolname`, Overleaf export with the 14 figures. Run timing extracted to `validation/run_performance.json` (`extract_run_performance.py`; the 746 s benchmark wall is transcribed from step 4). Corrections, each noted in place: RQ2 SKILL.md-only vs full-folder rows (mixed Cisco configurations and next1000 subsets) in PAPER_RESULTS_FULL_BY_RQ.md, REPORT_fulldataset.md and `fig_skillmd_vs_full_folder`; the sensitivity range sentence; half-up figure labels; timestamp-free figure PDFs; `figures_full.py` now fails on a figure error.

12. (2026-12-06) Figure refinement: six manuscript figures drawn from the verified macro registry (`../paper/generate_figures.py`), every printed label equal to a macro and listed in `figure_data/`; new `fig_headline_populations` (13k sample, primary population, all non-corpus). `build_paper_package.py` now regenerates macros, tables and manuscript figures in one command and exports the 14-figure collection separately under `supplementary/`. Fixed two supplementary labels (T8 colour in `fig_category_prevalence_full`, "Any chain" in `fig_prevalence_by_composition_full`). No scan rerun; analyzer unchanged.

13. (2026-12-06) Results-figure selection aligned with the Overleaf project: the six results figures now carry the Overleaf file names. Two are new: `fig_agent_behavior_prevalence` (agent-specific themes from the theme macros) and `fig_scanner_detection_gap` (held-out recall audit as counts k/n by behavior family; audit categories mapped to T1–T10 in `../paper/macro_specs.py`; the per-behavior table is checked against `summary.json`). The coverage figure now separates Cisco's SKILL.md-only scans from the analyzer's evidence-derived estimate. The held-out comparison and headline-populations figures are optional, in `supplementary/`. Correction K18: the any-tool recall of 19/73 covers five tools including the prototypes; the three final tools together locate 18 (PAPER_RESULTS.md corrected, REPORT_heldout.md annotated). No scan rerun; analyzer unchanged.

## How to resume

```bash
# continue an interrupted scan (finished batches are skipped)
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/run_scan.py --work data/full/work --out data/full/scans/full_v330 --workers 8 --tmp <tmpdir>
# then
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/classify_corpus.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/consolidate.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/analyze_full.py
.venv/bin/python -I results/skillguard_runs/fulldataset_v33/figures_full.py
```
