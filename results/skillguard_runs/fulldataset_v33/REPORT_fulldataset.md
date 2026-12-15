# Full GitSkills release × frozen SkillFathom V3.3.0 (formerly SkillGuard): comprehensive report

Branch `fulldataset-v33`. Analyzer frozen (sha256 `e40dc4dd…`, formerly SkillGuard; the frozen source files and
saved artifacts keep the old name). Every number below is in `analysis/stats.json` / `stats.csv` (id given in
brackets), `analysis/tables/*.csv` or `analysis/population_stats.json`. Denominators are stated in every table.

**Labels used in this report**
- **[new]**: a finding of this full-dataset investigation.
- **[prior]**: already in the census, held-out or comparison reports, and confirmed here.
- **[hypothesis]**: plausible, not tested.

All prevalence values are **detector-observed** shares (skills flagged by SkillFathom), not true prevalence (§8).

## 1. Data, populations and run

| Item | Value |
|---|---|
| Dataset | GitSkills 1.0.0 (Zenodo 10.5281/zenodo.21875637), via HF Parquet mirror rev `ebab174`, checksummed ([DATASET_AND_ELIGIBILITY.md](DATASET_AND_ELIGIBILITY.md)) |
| Units | 3,797,117 SKILL.md occurrences → 1,877,981 distinct contents (representative skills) in 242,732 repositories |
| Scanned | all 1,877,981 representatives; 1,877,979 `ok`, 2 analyzer errors ([BENCHMARK_AND_PERFORMANCE.md](BENCHMARK_AND_PERFORMANCE.md)) |
| Eligible (notebook-03 rules) | 1,634,592 (87.0%) |
| Research corpus (removed) | 14,233 in 230 repositories ([RESEARCH_CORPUS.md](RESEARCH_CORPUS.md)) |
| **Primary population** | **1,622,117 skills, 240,911 repositories, 3,322,179 occurrences** [`pop.primary.skills`] |
| Reproduction | 13,000/13,000 sample skills identical to the committed census; full run identical to the reproduction (`validation/`) |
| Reviewable findings / chains (primary) | 624,356 findings; 41,404 chains |

## 2. RQ1: prevalence and location

### 2.1 Headline (primary population, repository-cluster bootstrap 95% CI, B = 1,000)

| Measure | Skills | % | 95% CI |
|---|---|---|---|
| ≥ 1 reviewable finding ("flagged") [`prev.any_reviewable`] | 234,793 | **14.47** | 13.95–15.05 |
| Agent-specific (T1–T3) [`prev.agent_specific`] | 206,276 | **12.72** | 12.23–13.29 |
| General (T4–T10) [`prev.general`] | 50,409 | 3.11 | 2.97–3.25 |
| Flagged beyond tool pre-approval [`prev.beyond_preapproval`] | 164,212 | 10.12 | 9.79–10.43 |
| Cross-file or capability chain (T8) [`prev.chain`] | 35,357 | 2.18 | 2.04–2.34 |
| High priority (finding or chain) [`prev.high_priority`] | 13,435 | 0.83 | 0.77–0.89 |
| Occurrence-weighted any [`prev.any_reviewable.w_occurrences`] | 490,081 of 3,322,179 occ. | 14.75 | 13.99–15.52 |
| Repository-weighted any [`prev.any_reviewable.w_repository`] | | 17.64 | 17.52–17.77 |
| Repositories with ≥ 1 flagged skill [`prev.any_reviewable.repo_level`] | 74,691 of 240,911 | 31.0 | |

- **[prior, confirmed at scale]** About one in seven distinct skills shows a security-relevant behavior. **88% of
  flagged skills show an agent-specific behavior** (206,276 / 234,793), and 78.5% show *only* agent-specific
  behaviors [`prev.agent_specific_only`]. General software-security behaviors alone account for 1.8% of skills
  [`prev.general_only`].
- **[new]** At repository level, almost a third of repositories with a skill contain at least one flagged skill.

### 2.2 Categories, subcategories and themes (`category_prevalence.csv`, `subcategory_prevalence.csv`, `agent_themes.csv`)

| Category | % of skills | | Category | % of skills |
|---|---|---|---|---|
| T2 Autonomy & oversight | 8.83 | | T6 Code execution | 1.20 |
| T3 Agent environment & persistence | 4.78 | | T1 Instruction & context manipulation | 0.58 |
| T8 Composition (chains) | 2.16 | | T9 System integrity & privilege | 0.52 |
| T4 Credentials & sensitive data | 1.30 | | T7 Supply chain | 0.34 |
| | | | T5 Data egress 0.09 · T10 Malware indicators 0.06 | |

- **Top subcategories:**
  - T2.2 permission flags and tool pre-approval, 5.65%;
  - T3.1 agent settings and hooks, 1.60%;
  - T3.3 instruction and memory files, 1.59%;
  - T2.4 launching external agents, 1.48%;
  - T8.5 untrusted input with agent power, 1.30%;
  - T2.1 approval-bypass instructions, 1.28%;
  - T3.4 skill installation, 1.02%;
  - T6.1 remote fetch-and-execute, 0.91%.
- **Agent themes:**
  - tool pre-approval 5.32%;
  - persistent agent configuration or memory 4.17%;
  - approval or confirmation bypass 1.67%;
  - agent-to-agent launch 1.48%;
  - outward actions without confirmation 0.78%;
  - scheduling 0.74%;
  - instruction manipulation 0.58%;
  - autonomy mandates 0.48%;
  - nested-agent guard removal 0.09%;
  - security-control disabling 0.09%.
- **[new] Theme combinations** (`agent_theme_pairs.csv`): 2.0% of skills combine ≥ 2 agent themes and 0.52% combine ≥ 3.
  The most over-represented combinations relative to independence are:

  | Combination | Lift | Skills |
  |---|---|---|
  | nested-agent guard removal + agent launch | 55 | 1,242 |
  | guard removal + persistent configuration | 16 | |
  | approval bypass + agent launch | 11.6 | 4,649 |
  | approval bypass + autonomy mandate | 9.9 | |
  | agent launch + persistent configuration | 9.6 | 9,604 |

  These are meaningful workflow patterns: orchestration skills that spawn other agents, remove guards and write
  configuration. Some high-lift capability pairs are partly **by construction**, for example MCP server definitions with
  unpinned `npx` packages (lift 156; the same line) and malware indicators with obfuscation (lift 558), and should not
  be read as independent co-occurrence (`capability_cooccurrence.csv` gives Jaccard and the maximum repository share).
- **Rare behaviors** (`rare_behaviors.csv`, < 0.05%): about 20 capabilities and chains, each with CIs, repository counts
  and top-repository shares. Examples:
  - credential access with network send: 154 skills, 136 repositories;
  - scheduled agent runs: 207;
  - fetch-execute with persistence: 435;
  - instruction exfiltration: 254;
  - environment harvesting: 49.

  Only the full release supports estimates at this level; several of them are absent from the 13k sample.

### 2.3 Where the evidence is (`evidence_location_by_category.csv`, figure `fig_evidence_location_full`)

- **[prior, confirmed]** 90.3% of reviewable findings are outside executable code:
  - documented examples 41.8%;
  - natural-language instructions 32.0%;
  - skill metadata 14.7%;
  - bundled configuration 1.3%;
  - instructed commands 0.5%;
  - **executable code 9.7%** [`evidence.share.*`].
- Agent-specific findings are 92.1% outside code; general findings 83.3% [`evidence.*.outside_code`].
- Skill-level: 60.3% of flagged skills have prose or metadata evidence only, and **8.1% have any code-level evidence**
  (`skill_evidence_buckets.csv`).
- **[new] T8 is now included.** The earlier census figure lacked T8 because chains are not findings. T8 is computed from
  the locations of chain member findings: 48% executable code, 28% metadata, 23% instructions. **Chains are the one
  category where code is the main location**, as expected for cross-file compositions. 35.9% of chains span files
  [`chains.cross_file_share`]; 0.76% of skills have a cross-file chain.
- 82.6% of flagged skills would be flagged from SKILL.md evidence alone [`prev.skillmd_only_flag` 11.96 / 14.47];
  17.4% need other files [`prev.flagged_only_outside_skillmd` 2.51%].

### 2.4 Reuse and concentration (`reuse_by_group.csv`, `repository_concentration.csv`, `top_copied_flagged.csv`)

- 18.5% of primary skills are copied (copies share only the SKILL.md hash). Flagged skills are copied slightly more
  often (21.1% vs 18.1%; across repositories 17.8% vs 14.4%) [`reuse.copied_across_repos.*`].
- Occurrence weighting barely changes any category, which supports skill-level reporting. Caveat:
  - copies are assumed to share the folder, which is valid for SKILL.md evidence;
  - 64.6% of flagged skills have all their evidence in SKILL.md, and 62.6% of copied flagged skills
    [`reuse.flagged_*all_evidence_in_skillmd`].
- The most copied flagged skill (a skill-creator harness; CS-6) has 663 occurrences in 532 repositories.
- **[new] Concentration.**
  - Flagged skills are *not* more concentrated than skills in general: the top-100 repositories hold 11.8% of flagged
    skills versus 13.2% of all primary skills; Gini 0.60 vs 0.72.
  - High-priority skills are more concentrated: top-100 hold 25.5%.
  - Some capabilities are dominated by few repositories: agent credential access (top-10 = 24.8%), install-time hooks
    (top-1 = 23%), environment harvesting.
  - Single templates can dominate a pattern (CS-4).

### 2.5 Composition, popularity, size and time (`by_*.csv`)

- **Composition [prior, confirmed]:**

  | Stratum | Flagged | High priority |
  |---|---|---|
  | scripts | 25.1% | 3.9% |
  | supporting files, no scripts | 16.9% | 0.60% |
  | SKILL.md only | 11.2% | 0.25% |

  Finer detail: docs-only folders 18.7%, configuration-only 12.8%. Rates also rise with the number of listed files
  (0 files: 11.2%; 11–50 files: 36.4%).
- **Size [new]:** SKILL.md length quintiles go from 6.6% (shortest) to 24.5% (longest) flagged. Longer instructions
  contain more instructions, examples and commands, so length is a strong confounder in every comparison.
- **Popularity [new]:** no monotonic relation with repository stars (0 stars 14.6%, 100–999 stars 12.9%, ≥ 1,000 stars
  16.2%).
- **Repository size [new]:**

  | Repository size | Flagged |
  |---|---|
  | single-skill repositories | 21.1% |
  | 2–1,000 representatives | 13–16% |
  | > 1,000 representatives (mega repositories) | 9.7% |

- **Time [new, descriptive]:** first-commit cohorts, available only for skills with commit history (377,255 primary skills; standard locations plus the dataset's size-stratified sample of the rest).

  | First-commit cohort | Flagged |
  |---|---|
  | Oct–Nov 2025 (early adopters) | 24–28% |
  | Jan–Mar 2026 | ≈ 18% |
  | Jun–Jul 2026 | 14% |

  Repository creation quarters show a similar but noisier pattern. *Hypothesis:* early adopters wrote longer,
  power-user skills. Not tested; the cohorts differ in length and composition.

### 2.6 Eligibility and corpus groups (`groups_eligibility_corpus.csv`)

| Group | Skills | Flagged | High |
|---|---|---|---|
| Primary | 1,622,117 | 14.47% | 0.83% |
| Excluded: truncated listing | 235,766 | 8.40% | 0.13% |
| Excluded: program source only | 4,319 | 13.55% | 0.02% |
| Excluded: listing not captured | 1,544 | 11.66% | 0.19% |
| Research corpus | 14,233 | 45.3% | 18.9% |
| Security tooling (kept in primary) | 22,892 | 14.57% | 0.49% |

## 3. RQ2: scanner comparison (no new Cisco or MalSkills runs)

Cisco skill-scanner and MalSkills were **not** re-run; their results exist only for main1000, next1000 and the
held-out set (`population_stats.json`). The full dataset adds:
- **[new] SKILL.md-only vs full folder** (`fig_skillmd_vs_full_folder`):

  | Tool and set | SKILL.md only | Full folder | Weighting |
  |---|---|---|---|
  | Cisco, main1000, default analyzers | 1.7% | 8.2% | weighted |
  | Cisco, main1000, + behavioral analyzer | 2.6% | 9.6% | weighted |
  | Cisco, next1000 (SKILL.md: default; folder: behavioral)\* | 1.9% | 8.0% | weighted, excl. corpus |
  | SkillFathom, full release | 12.0% | 14.5% | unweighted primary |

  \*Corrected 2026-12-06 (`paper/VERIFICATION_REPORT.md`): the earlier rows mixed configurations (main1000) and
  subsets (next1000: 1.9% excluding corpus with 8.1% all usable). The figure was revised the same way.

  For Cisco, most of its detections need bundled files, with code the dominant evidence. For SkillFathom, most
  detections are visible in the SKILL.md instructions themselves. Different sets and weighting: the contrast is
  qualitative.
- **[prior]** Held-out lockbox evaluation (`heldout250`):

  | Tool | Alerts correct | Alerts security-relevant | Behaviors recalled (of 73) | Median time per skill |
  |---|---|---|---|---|
  | SkillFathom | 87.3% | 70.6% | 9 | 30 ms |
  | Cisco | 72.6% | 10.9% | 3 | 2.5 s |
  | MalSkills | 92.6% | 16.6% | 10 | 16 s |

- **[new]** At 36 ms mean per skill, the whole release takes 18.7 worker-hours (2.4 h wall on 8 cores), which makes
  ecosystem-scale analysis feasible.

## 4. RQ3: composition and analysis coverage

- Notebook-03 strata on the release:
  - SKILL.md only 54.0%;
  - supporting without scripts 21.0%;
  - scripts 12.0%;
  - excluded 13.0%, dominated by truncated listings from **723 aggregator repositories**.

  The exclusion is not neutral: mega repositories lose 53% of their representatives
  ([DATASET_AND_ELIGIBILITY.md §4](DATASET_AND_ELIGIBILITY.md)).
- **Listings ≠ contents:**
  - 40% of listed sibling files have no stored text, concentrated in 42,030 folders with none at all;
  - 5.9% of primary skills have an incomplete folder [`coverage.skills_incomplete_folder`];
  - 4.85% have files the analyzer could not analyze [`coverage.skills_with_unanalyzed_files`].

  Findings for those skills are lower bounds.
- Restricting to complete folders lowers the headline to 13.5% and high priority to 0.55% (V4). Large folders are both
  more likely to be incomplete and more likely to be flagged.

## 5. Sample vs full and sensitivity

- [SAMPLE_VS_FULL.md](SAMPLE_VS_FULL.md): the full-release headline is 0.8 pp above the 13k sample, outside the sample
  CI. The direction is explained by composition (the sample has fewer script skills and more mega-repository skills).
  Chain and high-priority rates agree to 0.01 pp. Every category ranks the same.
- [SENSITIVITY.md](SENSITIVITY.md): 13.5–15.1% across nine population variants; 14.8% occurrence-weighted; 17.6%
  repository-weighted.

## 6. Exploratory investigation (78 skills)

See [exploratory/DISCOVERY_LOG.md](exploratory/DISCOVERY_LOG.md), [CASE_STUDIES.md](CASE_STUDIES.md),
[PROPOSED_RULES.md](PROPOSED_RULES.md).
- Random unflagged skills: 3/14 had a reviewable behavior that was missed, none concerning. Keyword-probe unflagged:
  0/14 missed.
- 12 named discoveries (D1–D12), led by compositions the analyzer sees in parts:
  - self-modifying memory pipelines;
  - tool-output steering;
  - privilege-conditional autonomy;
  - remote-issued agent instructions in one template copied 2,970 times;
  - cross-agent credential provisioning.
- 7 false-positive patterns (D13–D19), led by defensive threat catalogs scored as critical and tools reading their own
  state flagged as credential access.
- Corpus contamination: a planted fixture was found among "rare behaviors". The concentration review then removed 471
  more representatives.

## 7. Figures

See [FIGURES.md](FIGURES.md) for every figure, its RQ, data file and whether it deserves paper space.

## 8. Detector-observed vs true prevalence, and other limitations

- Prevalence values are shares of skills *flagged by SkillFathom*.
  - Held-out alert correctness is 87.3% and security relevance 70.6% per assessed alert.
  - The recall audit found 9 of 73 independently identified behaviors.
  - Exploratory review: 3 of 14 random unflagged skills had missed reviewable behavior.
  - No correction is applied: precision is per alert, and recall comes from small purposive samples.
- Representatives stand for copies through SKILL.md identity only; 40% of listed sibling files lack text.
- The research-corpus filter rests on names, descriptions and paths (`RESEARCH_CORPUS.md` §Limitations).
- Temporal analysis is limited to skills with commit history (23% of primary skills, not a random subset).
- Snapshot of public GitHub, July 2026, found through code search.
- See [UNRESOLVED_ISSUES.md](UNRESOLVED_ISSUES.md).
