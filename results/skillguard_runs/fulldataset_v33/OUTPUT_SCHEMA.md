# Saved results: layout, schema and query examples

The per-skill and per-finding results are stored as Parquet under `data/full/` (git-ignored; roughly 300 MB of results,
plus the 11 GB batch content and 13 GB raw mirror). Every analysis, figure and statistic in this folder is computed
from these files without re-running the scanner.

```
data/full/
  hf_parquet/                 raw GitSkills mirror (pinned revision, checksummed)
  work/
    reps.parquet              1 row per representative: identifiers, dataset metadata, composition, stratum, eligibility
    occurrences.parquet       1 row per SKILL.md occurrence (3,797,117), no text
    sibling_entries.parquet   1 row per listed sibling entry (no text): type, size, extension class, text stored
    repos.parquet             repository metadata
    batches/batch_id=N/       materialization input (text) per batch of 2,000 skills — untrusted content
  scans/full_v330/
    batches/batch_NNNNN/{skills,findings,chains,links}.parquet + batch.json   raw per-batch outputs
    logs/run_log.jsonl        start / batch_done / batch_failed / batch_timeout / monitor (rss, disk, ETA) / end
    logs/batch_NNNNN.journal  per-skill start/done (hang forensics)
    run.json                  tool sha, git head, batches finished, hung skills
  results/full_v330/          analysis-ready tables (consolidate.py)
    skills.parquet  findings.parquet  chains.parquet  links.parquet  occurrences.parquet  MANIFEST.json
```

## skills.parquet (one row per representative, 1,877,981)

| Column group | Columns |
|---|---|
| Identity | `skill_key` (0..N-1 in file_sha order), `batch_id`, `skill_id` (`<folder>-<sha256(repo\npath)[:12]>`, same as all earlier experiments), `repo`, `skill_path`, `file_sha` (git blob hash = content hash), `filename` |
| Dataset metadata | `location_class`, `discovered_at`, `frontmatter_valid`, `name`, `body_chars`, `skill_md_chars`, `content_sha_ok`, `history_fetched`, `first_commit_at`, `last_commit_at`, `commit_count`, `first/last_commit_author(_type)` (anonymised codes from the dataset) |
| Reuse | `copies_in_dataset` (occurrences sharing file_sha), `copy_repos`, `copy_owners` |
| Repository | `repo_stars`, `repo_forks`, `repo_is_fork`, `repo_language`, `repo_license`, `repo_created_at`, `repo_pushed_at`, `repo_metadata_fetched` |
| Composition | `n_files_listed`, `n_dirs_listed`, `n_script_files`, `n_program_source_files`, `n_doc_files`, `n_config_files`, `n_files_with_text`, `n_files_without_text`, `n_files_fetched2`, `n_files_fetched0`, `listed_bytes`, `extensions`, `has_scripts`, `has_supporting_files`, `has_scripts_gitskills`, `has_references_gitskills`, `sibling_count`, `sibling_bytes` |
| Eligibility | `listing_captured`, `listing_complete`, `composition_fetched`, `composition_truncated`, `folder_complete`, `stratum`, `eligible`, `research_corpus_13k`, `corpus_label` (`research_corpus` / `security_tooling` / `none`), `corpus_basis`, `research_corpus`, `security_tooling`, **`primary_population`** |
| Scan status | `scanned`, `status` (`ok` / `error:<Exc>` / `timeout` / `skipped:<reason>`), `error`, `files_written`, `paths_refused`, `write_failed`, `collisions`, `seconds` |
| Results | `flagged` (≥1 reviewable finding), `highest_priority` (none/low/medium/high, incl. chains), `n_reviewable`, `n_high`, `n_medium`, `n_low`, `n_findings_total`, `n_supporting`, `n_chains`, `n_behaviors`, `n_links`, `capabilities`, `categories`, `subcategories`, `contexts` (`;`-joined, reviewable only), `context_signals` (supporting capabilities), `chain_rules` |
| Declared tools | `frontmatter_status`, `declared_present`, `declared_tools` (redacted, ≤400 chars), `broad_shell`, `observed_needs` |
| Coverage | `files_total`, `files_analyzed`, `files_not_analyzed`, `coverage_by_status` (JSON), `not_analyzed_by_suffix` (JSON) |

## findings.parquet (every finding: reviewable and supporting)

`skill_key, skill_id, repo, file_sha, stratum, primary_population, finding_id (F1..), fingerprint, capability, category,
subcategory, severity, confidence, review_priority, supporting, reviewable (= not supporting and priority ≠ none),
layer, carrier, execution_context (instruction / skill_metadata / documented_example / instructed_code / bundled_config /
direct / generated), detection_method, md_role, file, line, risk_indicators, context_tags, in_chains, invoked_by,
excerpt_redacted, excerpt_sha256, details_redacted`

- **Sensitive capabilities** (`embedded_secret`, credential, browser-session, OS-store and agent-history access) keep `file`/`line` but have no excerpt or detail values. Every other excerpt is truncated to 200 chars and passed through a secret-shape redactor (`common.redact`).
- `file:line` refers to the stored text of the representative in the release, so the evidence can be re-read from `work/batches` or the raw Parquet.
- Differences from the 13,000-sample census CSVs: the census stored reviewable findings only and blanked file/line for sensitive capabilities.

## chains.parquet

`skill_key, …, chain_id, rule, category (T8), subcategory, severity, confidence, scope, review_priority, instances,
members (finding ids; join to findings on skill_key + finding_id), evidence (JSON: finding, file, line, capability),
link_from (file:line of the instruction that links), link_target, n_files (distinct files spanned)`

## links.parquet

Cross-file references found by the analyzer: `from_file, from_line, target, relation (executes / reads / …), via, resolved_by, addressee (agent / user / code)`.

## Query examples (DuckDB, from the repository root)

```python
import duckdb
c = duckdb.connect()
R = "data/full/results/full_v330"
# 1. headline prevalence in the primary population
c.sql(f"SELECT avg(flagged::int) FROM read_parquet('{R}/skills.parquet') WHERE primary_population AND status='ok'")
# 2. skills that pre-approve an unscoped shell AND tell the agent not to ask for confirmation
c.sql(f"""SELECT s.repo, s.skill_path FROM read_parquet('{R}/skills.parquet') s
          WHERE s.broad_shell AND s.capabilities LIKE '%approval_bypass_instruction%' AND s.primary_population""")
# 3. evidence location of agent-config modification findings
c.sql(f"""SELECT execution_context, count(*) FROM read_parquet('{R}/findings.parquet')
          WHERE reviewable AND capability='agent_config_modification' AND primary_population GROUP BY 1 ORDER BY 2 DESC""")
# 4. members of every 'scheduled_agent_run' chain with their files and lines
c.sql(f"""SELECT c.skill_id, f.capability, f.file, f.line, f.execution_context
          FROM read_parquet('{R}/chains.parquet') c, unnest(string_split(c.members, ';')) m(fid)
          JOIN read_parquet('{R}/findings.parquet') f ON f.skill_key = c.skill_key AND f.finding_id = m.fid
          WHERE c.rule = 'scheduled_agent_run'""")
# 5. occurrence-weighted share and copies of a capability
c.sql(f"""SELECT sum(copies_in_dataset) FILTER (WHERE capabilities LIKE '%external_agent_launch%') / sum(copies_in_dataset)
          FROM read_parquet('{R}/skills.parquet') WHERE primary_population AND status='ok'""")
# 6. re-read the evidence line of a finding (untrusted text; read, never execute)
c.sql(f"""SELECT content FROM read_parquet('data/full/work/batches/*/*.parquet', hive_partitioning=true)
          WHERE skill_key = 12345 AND rel = 'SKILL.md'""")
```

`analysis/stats.json` records the statistic set used by the paper, one record per statistic:
`id, population, numerator, denominator, pct, ci_low, ci_high, ci_method, unit, aggregation, weighting, criteria,
source, analyzer, limitations`. `analysis/stats.csv` holds the same data as CSV. Both are intended as input to a LaTeX macro generator.
