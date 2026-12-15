# Benchmark, resource estimate and full-run performance

Machine: 10-core Apple-silicon laptop, 32 GB RAM, local SSD (≈ 637 GB free at the start). Python 3.14, 8 worker processes.
Analyzer: frozen SkillFathom V3.3.0 (sha256 `e40dc4dd…`), unchanged. Sources: `data/full/scans/full_v330/logs/run_log.jsonl`,
per-batch `batch.json` and the `seconds` column of `skills.parquet`.

## 1. Reproduction before scale-up

| Check | Result |
|---|---|
| New pipeline on the 13,000 sample vs committed census | 13,000 / 13,000 identical; 4,247 reviewable findings, 325 chains, 1,740 flagged (`validation/sample_reproduction.json`) |
| Full-release run restricted to the 13,000 sample vs reproduction run | 13,000 / 13,000 identical in 15 fields; 15,930 / 15,930 findings incl. supporting, same fingerprint/capability/file/line (`validation/full_vs_repro_13k.json`) |

## 2. Benchmark (100,000 skills = batches 0–49, ≈ 5% of representatives, random with respect to content)

| Measure | Value |
|---|---|
| Wall time | 746 s with 8 workers (134 skills/s) |
| Per skill | mean 54 ms, p99 0.58 s, max 12.6 s |
| Errors / timeouts | 0 / 0 |
| Max worker RSS | 353 MB |
| Output | 15 MB |
| Projection made before the full run | ≈ 3.7–4 h wall, ≈ 300 MB output, < 4 GB RAM total |

## 3. Full run (1,877,981 representatives, 939 batches)

| Measure | Value |
|---|---|
| Wall time | 746 s (benchmark) + 8,037 s (resumed run) = **2.44 h** with 8 workers (faster than projected: the mean per-skill time over all batches was 36 ms vs 54 ms in the benchmark batches; the reason was not investigated) |
| Total scan CPU time | 67,418 s = 18.7 worker-hours |
| Throughput | ≈ 214 skills/s overall (8 workers) |
| Batches | 939 / 939 finished; 0 failed, 0 hard timeouts, 0 retries, 0 hung skills |
| Skills | 1,877,979 `ok`, **2 `error:IndexError`** (analyzer bug, §4), 0 soft timeouts, 0 skipped |
| Per skill | p99 0.39 s; 34 skills > 10 s; 5 > 60 s; max 85 s |
| Per batch | median wall 68 s, max 195 s; median max RSS 314 MB, max 369 MB |
| Sum of worker RSS (monitor) | 0.6–2.6 GB; system memory used 54–65% (other applications included) |
| Disk | scan output 338 MB, consolidated results 538 MB; free disk never below 636 GB |
| Load average | up to 31 (8 workers + I/O) |

Per-skill time by stratum (`skills.parquet`):

| Stratum | Skills | Mean ms | Median ms | p99 s | Max s | Hours |
|---|---|---|---|---|---|---|
| skill_md_only | 1,014,667 | 14.0 | 8.9 | 0.08 | 56.2 | 3.95 |
| supporting_no_scripts | 394,290 | 60.1 | 27.1 | 0.52 | 69.4 | 6.58 |
| excluded: listing truncated | 237,515 | 14.1 | 7.2 | 0.10 | 3.1 | 0.93 |
| scripts | 225,637 | 114.3 | 51.3 | 0.92 | 85.0 | 7.16 |
| excluded: program source, no script | 4,328 | 75.2 | 34.2 | 0.57 | 3.1 | 0.09 |
| excluded: listing not captured | 1,544 | 13.2 | 8.6 | 0.07 | 0.3 | 0.01 |

## 4. The two analyzer errors

Both are `IndexError: list index out of range` at `src/skillfathom/engine.py:1108` (`a[0][0]` on an empty argument
list while checking command arguments). Affected: `NVIDIA/sop-monitoring-blueprints` `agentic/vss-sop-skills/vss-sop-deploy/SKILL.md`
and `ai-freer/fortune-skill` `SKILL.md` (both eligible, scripts stratum). They are kept with status `error:IndexError` and
excluded from prevalence denominators (`status = 'ok'`). Effect on any headline percentage: < 0.0002 percentage points.
The frozen analyzer was **not** patched; the fix is listed in `UNRESOLVED_ISSUES.md`.

## 5. Resource requirements to re-run

| Resource | Requirement |
|---|---|
| Disk | 13.4 GB mirror + 11–13 GB derived batches + ≈ 0.9 GB scans/results ≈ 28 GB |
| RAM | ≈ 4 GB for 8 workers; DuckDB index build ≤ 8 GB (`--memory`) |
| Time | ≈ 10 min download, 8 min index + batches, ≈ 2.5 h scan (8 workers), ≈ 1 min consolidate, analysis ≈ minutes (dominated by bootstrap) |
| Resume | rerun the same `run_scan.py` command: finished batch directories are skipped; partial batches are redone atomically |
