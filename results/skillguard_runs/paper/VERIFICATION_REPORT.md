# Verification report (generated; do not edit)

Produced by `results/skillguard_runs/paper/verify_stats.py`. Each check re-derives a statistic from the saved results. Status: **ok**; **documented** (a real discrepancy, explained here and handled explicitly by the macros; no saved result was changed); **error** (unexplained; the build stops).

Summary: 81 ok, 18 documented, 0 error.

## A. Arithmetic (pct = 100 x numerator / denominator)

| Check | Status | Detail |
|---|---|---|
| arithmetic:stats.json | ok | 224 proportions recomputed; mismatches: [] |
| arithmetic:population_stats.json | ok | 44 proportions recomputed; mismatches: [] |

## B. Confidence intervals contain the estimate

| Check | Status | Detail |
|---|---|---|
| ci_contains_estimate:stats.json | ok | 160 intervals checked; violations: [] |
| ci_contains_estimate:population_stats.json | ok | 56 intervals checked; violations: [] |

## C. Denominators

| Check | Status | Detail |
|---|---|---|
| primary_denominators | ok | 136 unweighted primary-skill proportions use 1622117; others: [] |
| occurrence_weight_denominator | ok | occurrence-weighted denominators: {3322179.0} |

## D. Partitions

| Check | Status | Detail |
|---|---|---|
| agent_specific + general_only = any | ok | 234793 vs 234793 |
| code_level + flagged_without_code = any | ok | 234793 vs 234793 |
| skillmd_only_flag + flagged_only_outside = any | ok | 234793 vs 234793 |
| primary + excluded_noncorpus + research_corpus = scanned_ok | ok | 1877979 vs 1877979 |
| scanned_ok + errors = all representatives | ok | 1877981 vs 1877981 |
| evidence shares sum to reviewable findings | ok | 624356 vs 624356 |
| excluded groups sum to excluded_noncorpus | ok | 241629 vs 241629 |
| security tooling + primary without tooling = primary | ok | 1622117 vs 1622117 |
| strata sum to primary | ok | 1622117 vs 1622117 |
| complete + incomplete folders = primary | ok | 1622117 vs 1622117 |
| incomplete folders = coverage record | ok | 95472 vs 95472 |
| evidence buckets sum to flagged skills | ok | 234793 vs 234793 |

## E. Analysis tables vs stats.json

| Check | Status | Detail |
|---|---|---|
| category_prevalence.csv = cat.* | ok | mismatching categories: [] |
| subcategory_prevalence.csv = sub.* | ok | mismatching subcategories: [] |
| populations.csv = pop.* | ok | mismatches: [] |
| groups_eligibility_corpus.csv = group.* | ok | mismatches: [] |
| sensitivity.csv = sens.* | ok | mismatches: [] |
| sample_vs_full.csv full columns = stats.json | ok | mismatches: [] |
| chain_prevalence.csv = chain.* | ok | mismatches: [] |
| agent_themes.csv = theme.* | ok | mismatches: [] |
| evidence_location_by_category.csv rows sum to n | ok | mismatches: [] |
| figure data fig_category_prevalence_full.csv = cat.* | ok | mismatches: [] |

## F. Per-population files vs each experiment's results

| Check | Status | Detail |
|---|---|---|
| population_stats full.* = stats.json | ok | mismatches: [] |
| population_stats census13k.* = fullsample_v33/stats.json | ok | mismatches: [] |
| population_stats heldout250.* = heldout_v33/summary.json | ok | mismatches: [] |
| heldout tool_comparison.csv = summary.json | ok | mismatches: [] |
| heldout tool_comparison.tex = tool_comparison.csv | ok | rows not found in .tex: [] |
| population_stats next1000.* = next1000 prevalence.csv (excluding corpus) | ok | mismatches: [] |
| population_stats main1000.* = cisco_by_configuration.csv | ok | mismatches: [] |
| population_stats exploratory78 relevance = assessments_all.csv | ok | mismatches: [] |
| 13k census reproduced exactly | ok | 13000 identical, 0 differing |
| full run contains the 13k reproduction exactly | ok | 13000 matched, 0 differing |
| run_performance ok/errors = stats.json | ok | run_performance ok=1877979 errors=2 |
| run_performance scan seconds = stats.json runtime | ok | 35.90 ms vs 35.90 ms |
| held-out recall by family | ok | recall_audit.csv reproduces summary.json recall_by_category and recall_audit for all five tools; family rows add up to 73 behaviors, analyzer 9, Cisco 3, MalSkills 10, any of the three 18; unmapped categories: filesystem_benign, resource_abuse |

## G. Numbers quoted in the reports

| Check | Status | Detail |
|---|---|---|
| claim: 'One in seven skills (14.5%, CI 13.9' | ok | quoted 14.5, data 14.4740 |
| claim: '12.7% an agent-specific one' | ok | quoted 12.7, data 12.7160 |
| claim: '3.1% a general software-security one' | ok | quoted 3.1, data 3.1080 |
| claim: '0.83% are high priority' | ok | quoted 0.83, data 0.8280 |
| claim: '88% of flagged skills show at least one' | ok | quoted 88, data 87.8544 |
| claim: '78.5% show only agent-specific' | ok | quoted 78.5, data 78.5305 |
| claim: '(T2, 8.8%)' | ok | quoted 8.8, data 8.8300 |
| claim: '(T3, 4.8%)' | ok | quoted 4.8, data 4.7750 |
| claim: '90% of reviewable findings are in instructions' | ok | quoted 90, data 90.2580 |
| claim: '8.1% of flagged skills have any code-level evidenc' | ok | quoted 8.1, data 8.0624 |
| claim: 'are 48% in code' | ok | quoted 48, data 48.2506 |
| claim: '31% of repositories with a skill' | ok | quoted 31, data 31.0040 |
| claim: 'Repository-weighted prevalence is 17.6%' | ok | quoted 17.6, data 17.6380 |
| claim: 'occurrence-weighted 14.8%' | ok | quoted 14.8, data 14.7520 |
| claim: '(21.1% vs 18.1%)' | ok | quoted 21.1, data 21.0800 |
| claim: 'top-100 repositories hold 11.8%' | ok | quoted 11.8, data 11.7600 |
| claim: 'versus 13.2% of all' | ok | quoted 13.2, data 13.2000 |
| claim: 'more concentrated (25.5%)' | ok | quoted 25.5, data 25.4900 |
| claim: 'credential access + network send (154' | ok | quoted 154, data 154.0000 |
| claim: 'scheduled agent runs (207)' | ok | quoted 207, data 207.0000 |
| claim: 'fetch-execute with persistence (435)' | ok | quoted 435, data 435.0000 |
| claim: 'agent launch 55× more often' | ok | quoted 55, data 55.0400 |
| claim: 'approval bypass with agent launch 11.6×' | ok | quoted 11.6, data 11.6200 |
| claim: '2.0% of skills combine ≥ 2 agent themes' | ok | quoted 2.0, data 2.0240 |
| claim: "82.6% of SkillFathom's flags" | ok | quoted 82.6, data 82.6417 |
| claim: '/ SkillFathom, full release / 12.0% / 14.5% /' | ok | quoted 12.0, data 11.9620 |
| claim: '(36 ms mean per skill)' | ok | quoted 36, data 35.9000 |
| claim: '/ skills with scripts / 25.1% / 3.9% /' | ok | quoted 25.1, data 25.0840 |
| claim: '/ SKILL.md only / 11.2% / 0.25% /' | ok | quoted 11.2, data 11.2480 |
| claim: '(6.6% to 24.5% across quintiles)' | ok | quoted 24.5, data 24.5420 |
| claim: '5.9% of primary skills have incomplete folders' | ok | quoted 5.9, data 5.8860 |
| claim: 'Restricting to complete folders gives 13.5%' | ok | quoted 13.5, data 13.4930 |
| claim: 'removes 13% of skills' | ok | quoted 13, data 12.8664 |
| claim: 'lowers the headline to 13.7%' | ok | quoted 13.7, data 13.7020 |
| claim: '14,233 adversarial, benchmark and fixture skills i' | ok | quoted 14233, data 14233.0000 |
| claim: '(45% flagged, 19% high priority)' | ok | quoted 45, data 45.3240 |
| claim: 'the full estimate is 0.8 pp higher' | ok | quoted 0.8, data 0.7640 |
| claim: sensitivity range (corrected wording) | ok | V0–V9 13.493–15.131%, V11 17.636% |
| claim: RQ2 SKILL.md-only vs full-folder table (corrected rows) | ok | rows not found: [] |
| figure data fig_skillmd_vs_full_folder.csv = main1000 / next1000 tables | ok | Cisco rows of the figure data match the committed experiment tables |

## K. Known definitional discrepancies (documented, values unchanged)

| Check | Status | Detail |
|---|---|---|
| K1 sample population size | documented | census13k primary = 11229 (13k corpus list, 12 repositories); sample skills in the full-release primary population = 11220 (full-release corpus list). The 9 skills are in repositories added to the corpus list for the full release. Macros keep both: \SamplePrimarySkills and \SampleInFullPrimarySkills. |
| K2 two repository weightings | documented | prev.*.w_repository weights each primary skill by 1/(all representatives in its repository) (sum of weights 240421.9 < 240911 repositories); sens.V11 weights by 1/(primary skills in its repository), so every repository counts 1. Results agree (17.638% vs 17.636%). Macros use prev.*.w_repository (it has a CI); \FullSensVElevenReviewablePct is the other definition. |
| K3 sample repository level | documented | census13k repos_with_flagged_skill = 16.36% of the sample's 7892 repositories (about 1.4 skills each); the full-release repository level (31.004%) counts all skills of each repository. They are not comparable; the macro meaning says so. |
| K4 exploratory detection denominators | documented | population_stats.json reports skillfathom_detected yes/partial/no over 78 skills, but 30 reviewed skills are 'n/a' (no behavior to detect). Macros use the applicable skills as denominator (\ExploreDetectionApplicable). population_stats.json is left unchanged. |
| K5 duplicate record | documented | stats.json has both scan.status_ok and scan.status.ok with identical values; macros use scan.status.ok. |
| K6 dangling reference | documented | stats.json 'criteria' fields say 'see ELIGIBILITY_AUDIT.md'; the file is DATASET_AND_ELIGIBILITY.md. No value is affected. |
| K7 chain skills vs T8 | documented | prev.chain = 35357 skills with any chain; cat.T8 = 35085: chain rules script_installs_agent_config (T3.1) and unconfirmed_outward_action (T2.3) map to other categories. Both are correct for their definition. |
| K8 eligible count | documented | audit strata give 1634594 eligible representatives before scanning; stats.json pop.eligible = 1634592 counts only successful scans (2 analyzer errors). |
| K9 weighted samples | documented | main1000 and next1000 records carry unweighted skill counts as numerator and denominator but a design-weighted percentage; numerator/denominator is not the reported rate by design. Macros expose them separately (...Flagged / ...N counts, ...Pct weighted). |
| K10 held-out CI file | documented | heldout_v33/tables/tool_comparison_ci.csv column 'skills' counts skills with assessed alerts (Cisco 40, MalSkills 37), not skills flagged (52, 125); the alerts were sampled. |
| K11 truncated-listing repositories | documented | audit: 723 repositories (all representatives); analysis groups: 722 (non-corpus only). Both exist as macros with explicit names. |
| K12 exploratory concerning count | documented | One of the 5 skills assessed 'concerning' (openclaw-sync, C_rare) was later identified as a scanner test fixture and moved to the research corpus (DISCOVERY_LOG.md). The assessment counts are reported as assessed. |
| K14 corrected: sensitivity range | documented | PAPER_RESULTS_FULL_BY_RQ.md said 'across 12 sensitivity variants (13.5–15.1%)'; the range covers V0–V10 only, V11 (repository-weighted) is 17.6%. The sentence was corrected on 2026-12-06 with a note; macros \FullSensPopulationVariantsMin/MaxReviewablePct cover V0–V9. |
| K15 corrected: SKILL.md-only vs full-folder contrast | documented | The RQ2 tables (PAPER_RESULTS_FULL_BY_RQ.md, REPORT_fulldataset.md) and fig_skillmd_vs_full_folder paired main1000 SKILL.md-only/default (1.7%) with full-folder/behavioral (9.6%), and for next1000 mixed the corpus-excluded (1.9%) and all-usable (8.1%) subsets; the figure also had the main1000 values typed in. Corrected on 2026-12-06 with notes: one configuration per main1000 row, corpus-excluded next1000 subset, values read from the tables. |
| K16 corrected: figure label rounding | documented | figures_full.py printed labels with Python's binary rounding; three labels were one unit lower than the half-up macros (0.73 vs 0.74, 0.35 vs 0.36). Labels now round half up; PDFs carry no timestamp; the script fails on a figure error instead of printing and exiting 0. |
| K17 corrected: supplementary figure labels | documented | fig_category_prevalence_full coloured T8 like a general category without a legend entry; fig_prevalence_by_composition_full called chain_pct (any chain, single-file chains included) 'Cross-file chain'. Both relabelled on 2026-12-06; values unchanged. |
| K18 corrected: any-tool recall | documented | summary.json recall_audit.any_tool (19 of 73) counts behaviors found by any of five tools, including prototypes V3.1 and V3.2. PAPER_RESULTS.md quoted it next to the three final tools; the three final tools together locate 18 (\HeldoutRecallFinalAnyFound, recomputed from recall_audit.csv). PAPER_RESULTS.md corrected and REPORT_heldout.md annotated on 2026-12-06. |
| K13 counts stored with value | documented | findings.*, chains.total and runtime records store a count as numerator and the statistic in 'value'; their numerator/denominator is not a proportion. |
