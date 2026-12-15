# Official 13,000-skill sample vs the full GitSkills release

Source: `analysis/tables/sample_vs_full.csv`, `sample_vs_full_composition.csv`, figure `figures/fig_sample_vs_full`.
Same analyzer (frozen V3.3.0), same data rows (the sample is an exact subset of the release; `validation/`), same
definitions. For comparability, the sample column applies **the full-release research-corpus list** to the sample
(11,220 primary sample skills). The committed census used the 12-repository list (11,229; 1,539 flagged).

## Headline measures

| Measure | Full release (n = 1,622,117) | 13k sample (n = 11,220) | Sample 95% Wilson CI | Full inside sample CI? |
|---|---|---|---|---|
| Any reviewable | 14.47% | 13.70% | 13.07–14.35 | no (+0.8 pp) |
| Agent-specific (T1–T3) | 12.72% | 11.89% | 11.30–12.50 | no (+0.8 pp) |
| General (T4–T10) | 3.11% | 2.98% | 2.68–3.31 | yes |
| Cross-file or capability chain | 2.18% | 2.17% | 1.92–2.46 | yes |
| High priority | 0.83% | 0.82% | 0.67–1.00 | yes |
| Flagged beyond tool pre-approval | 10.12% | 9.47% | 8.94–10.02 | no (+0.7 pp) |
| Flag from SKILL.md evidence alone | 11.96% | 11.63% | 11.05–12.24 | yes |
| Finding outside SKILL.md | 3.82% | 3.29% | 2.97–3.64 | no (+0.5 pp) |
| T2 Autonomy & oversight | 8.83% | 8.24% | 7.74–8.76 | no (+0.6 pp) |
| T6 Code execution | 1.20% | 0.98% | 0.81–1.18 | no (+0.2 pp) |
| T10 Malware indicators | 0.059% | 0.036% | 0.014–0.092 | yes |
| All other categories (T1, T3, T4, T5, T7, T8, T9) | | | | yes |

**Every category T1–T10 observed in the full release is also present in the sample.** At finer
levels, five rows have `absent_in_sample = True` in `sample_vs_full.csv`: capabilities `environment_harvesting` (49
skills) and `insecure_generated_config` (113), and chains `fetch_execute_with_persistence` (435, 0.027%),
`history_or_secret_staging` (58) and `script_installs_agent_config` (18). At these rates a 11,220-skill sample is
expected to contain 0–3 cases, so these absences are expected.

## Why the full-release rates are slightly higher

The sample and the release differ in composition (`sample_vs_full_composition.csv`):

| Share of primary skills | Full | Sample |
|---|---|---|
| scripts stratum | 13.4% | 12.1% |
| skill_md_only stratum | 62.3% | 64.5% |
| from mega repositories (> 1,000 representatives) | 12.0% | 18.1% |
| copied at least once | 18.5% | 25.0% |
| complete folders | 94.1% | 94.4% |

- The sample has **fewer skills with scripts** and **more skills from mega repositories** than the release. Flag rates
  rise with composition (scripts 25.1% vs SKILL.md-only 11.2%) and fall in mega repositories (9.7% vs 14–21%
  elsewhere). Both differences push the sample estimate down, consistent with the observed ≈ 0.8 pp gap.
- This difference was not tested formally. The 13k "official" sample was drawn by the dataset authors, not by us, and
  its design is not documented in enough detail to reweight it.

## What this means for the paper

- The census conclusions hold on the full release. The ranking of categories is identical, high-priority and chain
  rates agree to within 0.01 pp, and the agent-specific share of flags is unchanged.
- Point estimates should be quoted from the full release (narrower CIs, no sampling error with respect to the
  release). The 13k census remains the reproducible, human-checkable subset.
- Statements about rare behaviors (< 0.05%) should use the full release only.
