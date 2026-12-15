"""Dataset and eligibility audit for the full GitSkills release (no scan results needed).

Inputs: data/full/work/{reps,occurrences,sibling_entries,repos}.parquet, the pinned Parquet mirror, the 13,000-sample
frame. Output: fulldataset_v33/audit/dataset_audit.json and audit/*.csv (all counts, no content).
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/audit_dataset.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from common import HERE, PARQUET, REPO, WORK  # noqa: E402

FRAME = REPO / ("results/samples/agent_skills_sample_seed2030_scripts400_supporting_no_scripts300_skill_md_only300/"
                "sampling_frame.csv")


def main():
    out = HERE / "audit"
    out.mkdir(exist_ok=True)
    c = duckdb.connect()
    c.sql("SET threads=2")
    c.sql(f"CREATE VIEW reps AS SELECT * FROM read_parquet('{WORK}/reps.parquet')")
    c.sql(f"CREATE VIEW occ AS SELECT * FROM read_parquet('{WORK}/occurrences.parquet')")
    c.sql(f"CREATE VIEW sibe AS SELECT * FROM read_parquet('{WORK}/sibling_entries.parquet')")
    one = lambda q: c.sql(q).fetchone()
    rows = lambda q: [dict(zip([d[0] for d in c.sql(q).description], r)) for r in c.sql(q).fetchall()]
    A = {}
    A["release"] = {"occurrences": one("SELECT count(*) FROM occ")[0],
                    "representatives": one("SELECT count(*) FROM reps")[0],
                    "distinct_file_sha": one("SELECT count(DISTINCT file_sha) FROM occ")[0],
                    "repos_with_occurrence": one("SELECT count(DISTINCT repo) FROM occ")[0],
                    "repos_with_representative": one("SELECT count(DISTINCT repo) FROM reps")[0],
                    "owners_with_occurrence": one("SELECT count(DISTINCT split_part(repo,'/',1)) FROM occ")[0],
                    "sibling_rows": one(f"SELECT count(*) FROM read_parquet('{PARQUET}/artifact_siblings/*.parquet')")[0],
                    "one_representative_per_sha": one("SELECT count(*) = count(DISTINCT file_sha) FROM reps")[0]}
    A["skill_md"] = {"text_stored": one("SELECT count(*) FILTER (WHERE skill_md_text_stored) FROM reps")[0],
                     "content_sha_ok": rows("SELECT content_sha_ok, count(*) n FROM reps GROUP BY 1 ORDER BY 1"),
                     "filename_variants": rows("SELECT filename, count(*) n FROM reps GROUP BY 1 ORDER BY 2 DESC"),
                     "frontmatter_valid": rows("SELECT frontmatter_valid, count(*) n FROM reps GROUP BY 1 ORDER BY 1"),
                     "chars_quantiles": one("SELECT quantile_cont(skill_md_chars,[.1,.5,.9,.99]) FROM reps")[0]}
    A["listing"] = {
        "composition": rows("SELECT composition_fetched, composition_truncated, count(*) n FROM reps GROUP BY 1,2 ORDER BY 1,2"),
        "max_entries_listed": one("SELECT max(n_files_listed + n_dirs_listed) FROM reps")[0],
        "truncated_files_listed_q": one("SELECT quantile_cont(n_files_listed,[.5,.9,.99,1]) FROM reps WHERE composition_truncated=1")[0],
        "truncated_with_zero_files": one("SELECT count(*) FROM reps WHERE composition_truncated=1 AND n_files_listed=0")[0],
        "repo_root_skills": one("SELECT count(*) FROM reps WHERE skill_path NOT LIKE '%/%'")[0],
        "max_files_with_text_per_folder": one("SELECT max(n_files_with_text) FROM reps")[0]}
    A["sibling_text"] = {
        "by_fetch": rows("SELECT entry_type, content_fetched, text_stored, count(*) n FROM sibe GROUP BY ALL ORDER BY ALL"),
        "file_text_missing_by_class": rows("""SELECT CASE WHEN is_script THEN 'script' WHEN is_doc THEN 'doc' WHEN is_config
            THEN 'config' WHEN is_program_source THEN 'program_source' ELSE 'other' END cls, count(*) n,
            count(*) FILTER (WHERE NOT text_stored) no_text,
            count(*) FILTER (WHERE NOT text_stored AND entry_size < 100000) no_text_small
            FROM sibe WHERE entry_type='file' GROUP BY 1 ORDER BY 2 DESC"""),
        "fetched1_max_size": one("SELECT max(entry_size) FROM sibe WHERE text_stored")[0],
        "orphan_sibling_text_rows": one(f"""SELECT count(*) FROM read_parquet('{PARQUET}/artifact_siblings/*.parquet') s
            LEFT JOIN reps r ON r.repo = s.repo_full_name AND r.skill_path = s.artifact_path
            WHERE s.entry_type='file' AND s.content_fetched=1 AND s.content IS NOT NULL AND r.skill_key IS NULL""")[0],
        "folders_hit_100_text_cap": one("SELECT count(*) FROM reps WHERE n_files_with_text >= 100")[0]}
    strata = rows("""SELECT stratum, count(*) n, sum(folder_complete::int) complete, sum(copies_in_dataset) occurrences,
        count(DISTINCT repo) repos FROM reps GROUP BY 1 ORDER BY 2 DESC""")
    A["strata"] = strata
    # exclusion-bias profile: eligible vs each exclusion reason
    prof = rows("""SELECT CASE WHEN eligible THEN 'eligible' ELSE stratum END grp, count(*) n,
        median(repo_stars) med_stars, avg((repo_stars >= 100)::int) share_100_stars,
        avg((location_class='skills-dir')::int) share_skills_dir, avg((location_class='canonical')::int) share_canonical,
        avg((skill_path NOT LIKE '%/%')::int) share_repo_root, median(skill_md_chars) med_chars,
        avg((copies_in_dataset > 1)::int) share_copied, avg(frontmatter_valid) share_fm_valid,
        avg(n_files_listed) mean_files_listed
        FROM reps GROUP BY 1 ORDER BY 2 DESC""")
    A["exclusion_profile"] = prof
    c.sql("""CREATE TEMP TABLE repo_size AS SELECT repo, count(*) reps_in_repo FROM reps GROUP BY 1""")
    A["exclusion_by_repo_size"] = rows("""SELECT CASE WHEN s.reps_in_repo=1 THEN '1' WHEN s.reps_in_repo<=10 THEN '2-10'
        WHEN s.reps_in_repo<=100 THEN '11-100' WHEN s.reps_in_repo<=1000 THEN '101-1000' ELSE '>1000' END repo_size,
        count(*) n, avg((NOT r.eligible)::int) share_excluded,
        avg((r.stratum LIKE 'excluded: listing truncated%')::int) share_truncated
        FROM reps r JOIN repo_size s USING (repo) GROUP BY 1 ORDER BY min(s.reps_in_repo)""")
    A["reuse"] = {"reps_with_copies": one("SELECT count(*) FROM reps WHERE copies_in_dataset > 1")[0],
                  "occurrences_in_copied_contents": one("SELECT sum(copies_in_dataset) FROM reps WHERE copies_in_dataset > 1")[0],
                  "max_copies": one("SELECT max(copies_in_dataset) FROM reps")[0],
                  "reps_copied_across_repos": one("SELECT count(*) FROM reps WHERE copy_repos > 1")[0],
                  "reps_copied_across_owners": one("SELECT count(*) FROM reps WHERE copy_owners > 1")[0],
                  "fork_repos_reps": one("SELECT count(*) FROM reps WHERE repo_is_fork = 1")[0],
                  "reps_missing_repo_metadata": one("SELECT count(*) FROM reps WHERE repo_stars IS NULL")[0]}
    A["paths"] = {"location_class": rows("SELECT location_class, count(*) n FROM reps GROUP BY 1 ORDER BY 2 DESC"),
                  "vendored_like": one("SELECT count(*) FROM reps WHERE regexp_matches(skill_path, '(^|/)(node_modules|site-packages|vendor)/')")[0],
                  "test_or_example_dirs": one("""SELECT count(*) FROM reps WHERE regexp_matches(lower(skill_path),
                        '(^|/)(test|tests|fixtures?|__tests__|testdata|examples?)/')""")[0]}
    A["history"] = {"history_fetched": rows("SELECT history_fetched, count(*) n FROM reps GROUP BY 1"),
                    "first_commit_range": one("SELECT min(first_commit_at), max(first_commit_at) FROM reps WHERE history_fetched=1")}
    c.sql(f"CREATE TEMP TABLE fr AS SELECT * FROM read_csv('{FRAME}', all_varchar=true)")
    A["sample_subset_check"] = rows("""SELECT count(*) n, sum((r.repo = f.repo AND r.skill_path = f.skill_path)::int) same_rep,
        sum((r.stratum = f.stratum)::int) same_stratum, sum((r.copies_in_dataset = f.copies_in_dataset::int)::int) same_copies
        FROM fr f JOIN reps r USING (file_sha)""")[0]
    (out / "dataset_audit.json").write_text(json.dumps(A, indent=1, default=str) + "\n")
    for name, data in (("strata", strata), ("exclusion_profile", prof), ("exclusion_by_repo_size", A["exclusion_by_repo_size"]),
                       ("sibling_text_missing_by_class", A["sibling_text"]["file_text_missing_by_class"])):
        c.sql(f"COPY (SELECT * FROM (VALUES (1)) LIMIT 0) TO '/dev/null'")  # keep duckdb happy on empty
        import csv
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
    print(json.dumps({k: A[k] for k in ("release", "listing", "reuse", "sample_subset_check")}, indent=1, default=str))
    print(json.dumps(prof, indent=1, default=str))
    print(json.dumps(A["exclusion_by_repo_size"], indent=1, default=str))


if __name__ == "__main__":
    main()
