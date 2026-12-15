# Sensitivity analysis

Source: `analysis/tables/sensitivity.csv`, `stats.json` (`sens.*`), figure `figures/fig_sensitivity_full`.
All variants use the same scan; only the population or the weighting changes. Values are % of skills (repositories
for V11), primary population unless stated.

| Variant | Skills | Any | Agent-specific | General | High | Chain | Beyond pre-approval |
|---|---|---|---|---|---|---|---|
| V0 primary (eligible, not research corpus) | 1,622,117 | **14.47** | **12.72** | **3.11** | **0.83** | **2.18** | **10.12** |
| V1 all non-corpus (include frame-excluded) | 1,863,746 | 13.70 | 12.02 | 2.93 | 0.74 | 1.99 | 9.57 |
| V2 eligible incl. research corpus | 1,634,592 | 14.71 | 12.81 | 3.31 | 0.98 | 2.33 | 10.39 |
| V3 census corpus definition (12 repositories) | 1,624,082 | 14.49 | 12.71 | 3.12 | 0.84 | 2.18 | 10.14 |
| V4 complete folders only | 1,526,645 | 13.49 | 11.91 | 2.62 | 0.55 | 1.81 | 9.11 |
| V5 excluding security tooling | 1,599,225 | 14.47 | 12.78 | 3.04 | 0.83 | 2.18 | 10.11 |
| V6 standard locations only | 1,202,191 | 14.71 | 13.15 | 2.68 | 0.67 | 2.12 | 9.72 |
| V7 excluding mega repositories (> 1,000 reps) | 1,427,471 | 15.13 | 13.38 | 3.17 | 0.87 | 2.24 | 10.67 |
| V8 excluding repository-root SKILL.md | 1,596,861 | 14.13 | 12.43 | 2.94 | 0.76 | 2.09 | 9.74 |
| V9 excluding test/example paths | 1,607,501 | 14.53 | 12.77 | 3.12 | 0.83 | 2.19 | 10.18 |
| V10 occurrence-weighted | 3,322,179 occ. | 14.75 | 12.67 | 3.61 | 0.83 | 2.19 | 10.80 |
| V11 repository-weighted (each repository weight 1) | 240,911 repos | 17.64 | 15.35 | 4.39 | 1.32 | 2.61 | 14.41 |

## Reading

- **Robust:** under every population variant (V1–V9) the headline stays in **13.5–15.1%**, agent-specific in
  11.9–13.4%, and agent-specific flags outnumber general flags about 4:1. No reasonable eligibility, corpus or path
  choice changes a conclusion.
- **Eligibility (V1).** Including the 241k frame-excluded skills lowers every rate by ≈ 0.8 pp, because truncated-listing
  skills come from aggregators with a low flag rate (8.4%) and are often only partly analyzable.
- **Research corpus (V2, V3).** The research corpus moves high-priority from 0.83% to 0.98% but the headline by only
  0.24 pp. The census's narrower corpus definition gives the same results as ours (V3 ≈ V0).
- **Folder completeness (V4)** has the largest effect on *high-priority* (0.83 → 0.55%). Skills whose folders are
  incomplete in the dataset are flagged twice as often (30.2% vs 13.5%). Incomplete folders are much larger, and flag
  rates rise with folder size, so this is most likely a size effect. The analysis of an incomplete folder can only
  undercount its own findings. This was not separated formally from other differences.
- **Weighting.**
  - Occurrence weighting (V10) changes almost nothing (+0.3 pp); flagged skills are copied slightly more often
    than unflagged ones (21.1% vs 18.1%).
  - Repository weighting (V11) raises every rate. Small repositories, especially single-skill repositories (21.1%
    flagged), have higher flag rates than large collections (9.7% in repositories with > 1,000 representatives).
  - At repository level, 31.0% of repositories with a primary skill contain at least one flagged skill.
- **Detector-observed vs true prevalence.** Every value is the share of skills *flagged by SkillFathom*. The held-out
  evaluation estimates 87.3% alert correctness and 70.6% security relevance per assessed alert (`heldout250` in
  `population_stats.json`). The recall audit found only 9 of 73 independently identified behaviors. The rates therefore
  combine some false positives with substantial under-detection, and should not be read as true prevalence; low recall
  suggests the true textual presence of these behaviors is higher. No correction factor is applied: precision was
  measured per alert rather than per skill, and recall on a small purposive audit.
