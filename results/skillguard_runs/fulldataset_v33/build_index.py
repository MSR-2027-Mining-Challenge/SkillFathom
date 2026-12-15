"""Build the full-GitSkills work index and batch content files (DuckDB over the pinned Parquet mirror).

Read-only with respect to the dataset. Outputs (data/full/work/, git-ignored):
  occurrences.parquet   all 3,797,117 SKILL.md occurrences (no text): repo, path, file_sha, location_class, ...
  repos.parquet         repository metadata (282,200)
  sibling_entries.parquet  per sibling entry metadata (no text): type, size, extension class, text stored, skipped_reason
  reps.parquet          one row per representative (1,877,981) with notebook-03 composition fields, stratum,
                        eligibility, copy counts (occurrences / repositories / owners), repo metadata, skill_key,
                        batch_id. Exactly the notebook-03 rules (see common.py and ELIGIBILITY_AUDIT.md).
  batches/batch_id=N/   Parquet with the text to materialize per skill: SKILL.md + every sibling file whose
                        text is stored (entry_type='file', content_fetched=1, content not null). Same rule as the
                        13,000-skill census runner.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/build_index.py [--batch-size 2000] [--skip-batches]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from common import (ADVERSARIAL_REPOS_13K, CONFIG_EXTENSIONS, MARKDOWN_EXTENSIONS, PARQUET,  # noqa: E402
                    PROGRAM_SOURCE_EXTENSIONS, SCRIPT_EXTENSIONS, WORK, skill_id_for)


def sql_set(values):
    return "(" + ",".join(f"'{v}'" for v in sorted(values)) + ")"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=2000)
    ap.add_argument("--skip-batches", action="store_true")
    ap.add_argument("--reuse-index", action="store_true", help="reuse reps/keys tables in index.duckdb")
    ap.add_argument("--memory", default="14GB")
    a = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "duck_tmp").mkdir(exist_ok=True)
    con = duckdb.connect(str(WORK / "index.duckdb"))
    con.sql(f"SET memory_limit='{a.memory}'; SET temp_directory='{WORK / 'duck_tmp'}'; SET threads=8; "
            "SET preserve_insertion_order=false")
    art = f"read_parquet('{PARQUET}/artifacts/*.parquet')"
    sib = f"read_parquet('{PARQUET}/artifact_siblings/*.parquet')"
    rep = f"read_parquet('{PARQUET}/repos/*.parquet')"
    log = {}
    t0 = time.time()

    if not a.reuse_index:
        con.sql(f"""CREATE OR REPLACE TABLE occ AS SELECT repo_full_name AS repo, path AS skill_path, filename, location_class,
            file_sha, discovered_at, content_fetched, frontmatter_valid, name, body_chars, history_fetched,
            composition_fetched, dedup_primary, first_commit_at, last_commit_at, commit_count, sibling_count,
            sibling_bytes, has_scripts AS has_scripts_gitskills, has_references AS has_references_gitskills,
            content_sha_ok, composition_truncated, first_commit_author, first_commit_author_type,
            last_commit_author, last_commit_author_type,
            (content IS NOT NULL AND length(content) > 0) AS skill_md_text_stored, length(content) AS skill_md_chars
            FROM {art}""")
        con.sql(f"COPY occ TO '{WORK / 'occurrences.parquet'}' (FORMAT PARQUET, COMPRESSION zstd)")
        con.sql(f"CREATE OR REPLACE TABLE repos AS SELECT * FROM {rep}")
        con.sql(f"COPY repos TO '{WORK / 'repos.parquet'}' (FORMAT PARQUET, COMPRESSION zstd)")
        log["occ_s"] = round(time.time() - t0, 1)

        ext = "lower(regexp_extract(entry_name, '\\.([A-Za-z0-9]+)$', 1))"
        con.sql(f"""CREATE OR REPLACE TABLE sibe AS SELECT repo_full_name AS repo, artifact_path AS skill_path, entry_name,
            entry_type, entry_size, content_fetched, skipped_reason,
            (content_fetched = 1 AND content IS NOT NULL) AS text_stored,
            {ext} AS ext, substr(content, 1, 2) = '#!' AS shebang
            FROM {sib}""")
        con.sql(f"""CREATE OR REPLACE TABLE sibe AS SELECT *,
            entry_type = 'file' AND (ext IN {sql_set(SCRIPT_EXTENSIONS)} OR (ext = '' AND coalesce(shebang, false))) AS is_script,
            entry_type = 'file' AND ext IN {sql_set(PROGRAM_SOURCE_EXTENSIONS)} AS is_program_source,
            entry_type = 'file' AND ext IN {sql_set(MARKDOWN_EXTENSIONS)} AS is_doc,
            entry_type = 'file' AND ext IN {sql_set(CONFIG_EXTENSIONS)} AS is_config
            FROM sibe""")
        con.sql(f"COPY sibe TO '{WORK / 'sibling_entries.parquet'}' (FORMAT PARQUET, COMPRESSION zstd)")
        con.sql("""CREATE OR REPLACE TABLE sibagg AS SELECT repo, skill_path,
            count(*) FILTER (WHERE entry_type = 'file') AS n_files_listed,
            count(*) FILTER (WHERE entry_type = 'dir') AS n_dirs_listed,
            count(*) FILTER (WHERE is_script) AS n_script_files,
            count(*) FILTER (WHERE is_program_source) AS n_program_source_files,
            count(*) FILTER (WHERE is_doc) AS n_doc_files,
            count(*) FILTER (WHERE is_config) AS n_config_files,
            count(*) FILTER (WHERE entry_type = 'file' AND text_stored) AS n_files_with_text,
            count(*) FILTER (WHERE entry_type = 'file' AND NOT text_stored AND content_fetched = 2) AS n_files_fetched2,
            count(*) FILTER (WHERE entry_type = 'file' AND NOT text_stored AND content_fetched = 0) AS n_files_fetched0,
            count(*) FILTER (WHERE entry_type = 'file' AND skipped_reason IS NOT NULL) AS n_files_skipped_reason,
            coalesce(sum(entry_size) FILTER (WHERE entry_type = 'file'), 0) AS listed_bytes,
            string_agg(DISTINCT ext, ';' ORDER BY ext) FILTER (WHERE entry_type = 'file' AND ext <> '') AS extensions
            FROM sibe GROUP BY 1, 2""")
        log["sib_s"] = round(time.time() - t0, 1)

        con.sql("""CREATE OR REPLACE TABLE copies AS SELECT file_sha, count(*) AS copies_in_dataset,
            count(DISTINCT repo) AS copy_repos, count(DISTINCT split_part(repo, '/', 1)) AS copy_owners
            FROM occ GROUP BY 1""")
        con.sql("""CREATE OR REPLACE TABLE reps AS SELECT o.*, coalesce(s.n_files_listed, 0) AS n_files_listed,
            coalesce(s.n_dirs_listed, 0) AS n_dirs_listed, coalesce(s.n_script_files, 0) AS n_script_files,
            coalesce(s.n_program_source_files, 0) AS n_program_source_files, coalesce(s.n_doc_files, 0) AS n_doc_files,
            coalesce(s.n_config_files, 0) AS n_config_files, coalesce(s.n_files_with_text, 0) AS n_files_with_text,
            coalesce(s.n_files_fetched2, 0) AS n_files_fetched2, coalesce(s.n_files_fetched0, 0) AS n_files_fetched0,
            coalesce(s.n_files_skipped_reason, 0) AS n_files_skipped_reason, coalesce(s.listed_bytes, 0) AS listed_bytes,
            s.extensions, c.copies_in_dataset, c.copy_repos, c.copy_owners,
            r.stars AS repo_stars, r.forks AS repo_forks, r.is_fork AS repo_is_fork, r.language AS repo_language,
            r.license AS repo_license, r.created_at AS repo_created_at, r.pushed_at AS repo_pushed_at,
            r.metadata_fetched AS repo_metadata_fetched
            FROM occ o LEFT JOIN sibagg s USING (repo, skill_path) LEFT JOIN copies c USING (file_sha)
            LEFT JOIN repos r ON r.full_name = o.repo WHERE o.dedup_primary = 1""")
        con.sql("""CREATE OR REPLACE TABLE reps AS SELECT *,
            composition_fetched = 1 AS listing_captured,
            composition_fetched = 1 AND coalesce(composition_truncated, 0) = 0 AS listing_complete,
            n_files_listed - n_files_with_text AS n_files_without_text,
            n_script_files > 0 AS has_scripts, n_files_listed > 0 AS has_supporting_files FROM reps""")
        con.sql("""CREATE OR REPLACE TABLE reps AS SELECT *,
            listing_complete AND n_files_without_text = 0 AS folder_complete,
            CASE WHEN NOT listing_captured THEN 'excluded: folder listing not captured'
                 WHEN has_scripts THEN 'scripts'
                 WHEN NOT listing_complete THEN 'excluded: listing truncated, script presence unknown'
                 WHEN n_program_source_files > 0 THEN 'excluded: program source but no executable script'
                 WHEN has_supporting_files THEN 'supporting_no_scripts' ELSE 'skill_md_only' END AS stratum
            FROM reps""")
        # stable order + ids: file_sha order (as the 13,000-skill census), skill_key = rank
        df = con.sql("SELECT repo, skill_path, file_sha FROM reps ORDER BY file_sha").df()
        df["skill_key"] = range(len(df))
        df["batch_id"] = df["skill_key"] // a.batch_size
        df["skill_id"] = [skill_id_for(r, p) for r, p in zip(df["repo"], df["skill_path"])]
        con.register("keys_df", df)
        con.sql("CREATE OR REPLACE TABLE keys AS SELECT * FROM keys_df")
        con.sql(f"""CREATE OR REPLACE TABLE reps AS SELECT k.skill_key, k.batch_id, k.skill_id, r.*,
            stratum NOT LIKE 'excluded%' AS eligible, repo IN {sql_set(ADVERSARIAL_REPOS_13K)} AS research_corpus_13k
            FROM reps r JOIN keys k USING (repo, skill_path, file_sha) ORDER BY k.skill_key""")
        con.sql(f"COPY reps TO '{WORK / 'reps.parquet'}' (FORMAT PARQUET, COMPRESSION zstd)")
        log["reps"] = con.sql("SELECT count(*) FROM reps").fetchone()[0]
        log["skill_id_unique"] = con.sql("SELECT count(DISTINCT skill_id) FROM reps").fetchone()[0]
        log["reps_s"] = round(time.time() - t0, 1)
        print(json.dumps(log), flush=True)

    if not a.skip_batches:
        out = WORK / "batches"
        out.mkdir(exist_ok=True)
        con.sql("SET threads=4")
        nb = con.sql("SELECT max(batch_id) + 1 FROM keys").fetchone()[0]
        step = 50
        for lo in range(0, nb, step):
            hi = min(nb, lo + step)
            if all((out / f"batch_id={b}").exists() for b in range(lo, hi)):
                continue
            for b in range(lo, hi):
                shutil.rmtree(out / f"batch_id={b}", ignore_errors=True)
            con.sql(f"CREATE OR REPLACE TEMP TABLE kc AS SELECT * FROM keys WHERE batch_id >= {lo} AND batch_id < {hi}")
            con.sql(f"""COPY (
                SELECT k.batch_id, k.skill_key, 'SKILL.md' AS rel, 0 AS is_sibling, coalesce(a.content, '') AS content
                FROM kc k JOIN {art} a ON a.repo_full_name = k.repo AND a.path = k.skill_path AND a.dedup_primary = 1
                UNION ALL
                SELECT k.batch_id, k.skill_key, s.entry_name AS rel, 1 AS is_sibling, s.content
                FROM kc k JOIN {sib} s ON s.repo_full_name = k.repo AND s.artifact_path = k.skill_path
                WHERE s.entry_type = 'file' AND s.content_fetched = 1 AND s.content IS NOT NULL
            ) TO '{out}' (FORMAT PARQUET, PARTITION_BY (batch_id), COMPRESSION zstd, OVERWRITE_OR_IGNORE true)""")
            print(f"batches {lo}-{hi - 1} written ({round(time.time() - t0)} s)", flush=True)
        log["batches_s"] = round(time.time() - t0, 1)
        log["batches"] = len(list(out.glob("batch_id=*")))
    (WORK / "build_index_log.json").write_text(json.dumps(log, indent=1) + "\n")
    print(json.dumps(log), flush=True)


if __name__ == "__main__":
    main()
