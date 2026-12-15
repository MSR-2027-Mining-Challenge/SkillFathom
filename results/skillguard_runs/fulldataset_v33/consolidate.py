"""Consolidate per-batch scan outputs into analysis-ready Parquet tables joined with dataset metadata.

Inputs : data/full/work/{reps,occurrences,repos}.parquet, data/full/scans/<run>/batches/*/*.parquet,
         fulldataset_v33/research_corpus_repos.csv (manual classification; see RESEARCH_CORPUS.md)
Outputs: data/full/results/<run>/
   skills.parquet    one row per representative (1,877,981): identifiers, dataset metadata, composition, stratum,
                     eligibility, research-corpus label, scan status, flags and per-skill aggregates
   findings.parquet  every finding (reviewable and supporting), with skill_key/skill_id/repo/file_sha
   chains.parquet    cross-file combinations
   links.parquet     cross-file references found by the analyzer
   occurrences.parquet  all SKILL.md occurrences with the flag of their representative (for reuse analyses)
   MANIFEST.json     row counts, tool sha, inputs
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/consolidate.py [--run full_v330]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from common import FROZEN, FULL, HERE, REPO, SCANS, WORK  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="full_v330")
    ap.add_argument("--allow-partial", action="store_true")
    a = ap.parse_args()
    scan = SCANS / a.run
    out = FULL / "results" / a.run
    out.mkdir(parents=True, exist_ok=True)
    run = json.loads((scan / "run.json").read_text())
    assert run["tool_sha256"] == FROZEN
    if run["batches_finished"] != run["batches_total"] and not a.allow_partial:
        raise SystemExit(f"run incomplete: {run['batches_finished']}/{run['batches_total']} (use --allow-partial)")
    c = duckdb.connect()
    c.sql("SET memory_limit='12GB'; SET threads=8")
    B = f"{scan}/batches/batch_*"
    corpus = HERE / "research_corpus_repos.csv"
    if corpus.exists():
        c.sql(f"CREATE TABLE corpus AS SELECT * FROM read_csv('{corpus}', header=true, all_varchar=true)")
    else:
        c.sql("CREATE TABLE corpus (repo VARCHAR, label VARCHAR, path_regex VARCHAR, basis VARCHAR)")
    t0 = time.time()
    c.sql(f"CREATE TABLE sk AS SELECT * FROM read_parquet('{B}/skills.parquet', union_by_name=true)")
    c.sql(f"""CREATE TABLE skills AS SELECT r.*, coalesce(k.label, 'none') AS corpus_label, k.basis AS corpus_basis,
        coalesce(k.label, 'none') = 'research_corpus' AS research_corpus,
        coalesce(k.label, 'none') = 'security_tooling' AS security_tooling,
        (r.eligible AND coalesce(k.label, 'none') <> 'research_corpus') AS primary_population,
        s.* EXCLUDE (skill_key, skill_id, batch_id), s.skill_key IS NOT NULL AS scanned
        FROM read_parquet('{WORK}/reps.parquet') r LEFT JOIN sk s USING (skill_key)
        LEFT JOIN corpus k ON k.repo = r.repo
            AND (coalesce(k.path_regex, '') = '' OR regexp_matches(r.skill_path, '(?i)' || k.path_regex))
        ORDER BY r.skill_key""")
    c.sql(f"COPY skills TO '{out}/skills.parquet' (FORMAT PARQUET, COMPRESSION zstd)")
    meta = "SELECT skill_key, skill_id, repo, file_sha, stratum, primary_population FROM skills"
    for name in ("findings", "chains", "links"):
        c.sql(f"""COPY (SELECT m.skill_id, m.repo, m.file_sha, m.stratum, m.primary_population, t.*
            FROM read_parquet('{B}/{name}.parquet', union_by_name=true) t JOIN ({meta}) m USING (skill_key)
            ORDER BY t.skill_key) TO '{out}/{name}.parquet' (FORMAT PARQUET, COMPRESSION zstd)""")
    c.sql(f"""COPY (SELECT o.repo, o.skill_path, o.file_sha, o.location_class, o.dedup_primary,
        s.skill_key, s.flagged, s.highest_priority, s.categories, s.primary_population AS rep_primary
        FROM read_parquet('{WORK}/occurrences.parquet') o LEFT JOIN skills s USING (file_sha))
        TO '{out}/occurrences.parquet' (FORMAT PARQUET, COMPRESSION zstd)""")
    counts = {n: c.sql(f"SELECT count(*) FROM read_parquet('{out}/{n}.parquet')").fetchone()[0]
              for n in ("skills", "findings", "chains", "links", "occurrences")}
    status = dict(c.sql(f"SELECT coalesce(status,'not_scanned'), count(*) FROM read_parquet('{out}/skills.parquet') "
                        "GROUP BY 1").fetchall())
    man = {"run": a.run, "tool_sha256": run["tool_sha256"], "git_head_at_scan": run["git_head"], "rows": counts,
           "status": status, "corpus_file": str(corpus.relative_to(REPO)) if corpus.exists() else None,
           "seconds": round(time.time() - t0, 1)}
    (out / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
