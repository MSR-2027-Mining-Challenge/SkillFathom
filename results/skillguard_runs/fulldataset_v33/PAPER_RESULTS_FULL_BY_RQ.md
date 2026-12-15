# Paper results on the full GitSkills release, by research question (concise)

*Beyond Code: Mining Security-Relevant Behaviors in Agent Skills.* Analyzer: SkillFathom (= frozen SkillGuard V3.3.0,
sha256 `e40dc4dd…`).
- Population: 1,622,117 distinct eligible, non-corpus skills in 240,911 repositories (3.32 M occurrences), from all
  1,877,981 distinct SKILL.md contents in GitSkills 1.0.0.
- Numbers are machine-readable in `analysis/stats.json` (ids in brackets) and `analysis/population_stats.json`. Do not
  copy them by hand; generate macros.
- CIs: repository-cluster bootstrap. All rates are detector-observed.
- Labels: **New** = this investigation; **Prior** = earlier reports, confirmed here.

## RQ1: How prevalent are security-relevant behaviors, which kinds, and where are they located?

1. **One in seven skills (14.5%, CI 13.9–15.1) shows a reviewable behavior; 12.7% an agent-specific one; 3.1% a
   general software-security one; 0.83% are high priority** [`prev.*`]. *Prior* (census 13.7%), now with the full
   release; the full estimate is 0.8 pp higher, explained by composition differences of the official sample.
2. **Agent-specific behaviors dominate:** 88% of flagged skills show at least one, and 78.5% show only agent-specific
   behaviors. Autonomy and oversight (T2, 8.8%) and agent environment and persistence (T3, 4.8%) are the largest
   categories. *Prior, confirmed.*
3. **The evidence is mostly not code:** 90% of reviewable findings are in instructions, metadata, examples or
   configuration; 8.1% of flagged skills have any code-level evidence. The exception is cross-file chains (T8), whose
   member findings are 48% in code. *Prior for findings; new for T8.*
4. **Reach:** 31% of repositories with a skill contain a flagged skill. Repository-weighted prevalence is 17.6%;
   occurrence-weighted 14.8%. Flagged skills are copied slightly more often than others (21.1% vs 18.1%). *New.*
5. **Not driven by a few repositories:** the top-100 repositories hold 11.8% of flagged skills, versus 13.2% of all
   skills. High-priority skills are more concentrated (25.5%), and single templates can account for thousands of
   copies of one pattern. *New.*
6. **Rare behaviors become measurable at full scale:** for example credential access + network send (154 skills),
   scheduled agent runs (207), fetch-execute with persistence (435). Several are absent from the 13k sample. *New.*
7. **Combinations are workflow patterns:** nested-agent guard removal co-occurs with agent launch 55× more often than
   expected, approval bypass with agent launch 11.6×. 2.0% of skills combine ≥ 2 agent themes. *New.*

## RQ2: How do scanners compare? (no new Cisco or MalSkills runs)

1. **Where scanners look determines what they see.**

   | Tool and set | SKILL.md only | Full folder |
   |---|---|---|
   | Cisco, main1000, default analyzers | 1.7% | 8.2% |
   | Cisco, main1000, + behavioral analyzer | 2.6% | 9.6% |
   | Cisco, next1000 (SKILL.md: default; folder: behavioral)\* | 1.9% | 8.0% |
   | SkillFathom, full release | 12.0% | 14.5% |

   \*Corrected 2026-12-06 (paper pipeline verification, `paper/VERIFICATION_REPORT.md`): the earlier table paired
   main1000 SKILL.md-only/default (1.7%) with full-folder/behavioral (9.6%), and for next1000 combined the subset
   excluding research corpus (1.9%) with the all-usable subset (8.1%). Rows now use one configuration per row where
   it exists and the corpus-excluded subset throughout; next1000 has no same-configuration pair.

   82.6% of SkillFathom's flags are visible from SKILL.md alone. *New framing of prior runs.*
2. **Held-out lockbox** (prior):

   | Tool | Alerts correct | Alerts security-relevant | Behaviors found (of 73) |
   |---|---|---|---|
   | SkillFathom | 87.3% | 70.6% | 9 |
   | Cisco | 72.6% | 10.9% | 3 |
   | MalSkills | 92.6% | 16.6% | 10 |

   Low recall for all tools: the audited behaviors are mostly instruction-level and compositional.
3. **Scale:** SkillFathom analyzed the full release in 2.4 h on 8 cores (36 ms mean per skill). *New.*

## RQ3: How does composition relate to findings, and what can be analyzed?

1. **Composition gradient:**

   | Stratum | Flagged | High priority |
   |---|---|---|
   | skills with scripts | 25.1% | 3.9% |
   | supporting files without scripts | 16.9% | 0.60% |
   | SKILL.md only | 11.2% | 0.25% |

   Flag rates rise with SKILL.md length (6.6% to 24.5% across quintiles) and with file count. *Prior gradient,
   confirmed; length confounder new.*
2. **Coverage:** 40% of listed sibling files have no stored text. 5.9% of primary skills have incomplete folders, and
   those findings are lower bounds. Restricting to complete folders gives 13.5% (high priority 0.55%). *New.*
3. **Eligibility is not neutral:** the notebook-03 rule removes 13% of skills, mostly truncated listings from 723
   aggregator repositories (53% of mega-repository skills). Including them lowers the headline to 13.7%.
   Conclusions are unchanged across the population variants V0–V9 (13.5–15.1%) and occurrence weighting (14.8%); repository weighting gives 17.6% (corrected 2026-12-06: previously "12 variants (13.5–15.1%)", which excluded the repository-weighted variant). *New.*
4. **Research corpora are widespread:** 14,233 adversarial, benchmark and fixture skills in 230 repositories (45%
   flagged, 19% high priority) must be removed, or rare-behavior and malware statistics are inflated. *New.*

## Exploratory findings worth a paragraph or case study (New; qualitative)
- Self-modifying memory pipelines: hooks log all tool I/O, then an unattended headless agent writes persistent
  "instincts" (CS-1).
- Script output that addresses the agent: tool-output steering (CS-2).
- Autonomy conditional on passwordless sudo in an official vendor skill (CS-3).
- A vendor template telling agents to follow server-returned instructions, copied 2,970 times (CS-4).
- False positives concentrate in defensive threat catalogs and in tools reading their own state (CS-8).

## Statements to avoid
- "X% of skills are malicious" or "insecure". The data measure the textual presence of security-relevant
  *behaviors*, most of them legitimate capabilities.
- Any claim that Cisco or MalSkills miss a behavior on the full dataset; they were not run there.
- Treating occurrence-weighted rates as exact for bundled-file findings; copies were not listed.
