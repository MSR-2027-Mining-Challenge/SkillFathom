# SkillFathom V3.3: development evaluation (2026-12-01)

> **Read the numbers this way.**
> - **Development data:** every result is from the 750 **open** next1000 skills. The same skills informed V3.3, so nothing here is a held-out estimate.
> - **AI labels:** all labels are AI-assisted and provisional, not human-validated.
> - **Lockbox:** no lockbox skill file or sealed table was read. The helpers refuse lockbox IDs and `sealed/` paths.

**Versions compared:**
- V3.3.0 freeze candidate (`src/skillfathom`, sha256 `e40dc4dd…`);
- frozen V3.2 (`src/skillguard_v32`, sha256 `c15e43c3…`).

What changed is described in [docs/skillguard_v3.3.md](../../../docs/skillguard_v3.3.md).

## 1. Regression tests and synthetic benchmark

| Suite | V3.3 | Frozen V3.2 |
|---|---|---|
| V3.2 benchmark (65 cases, 142 checks; 2 documented V3.3 overrides: self-install README → priority none, `systemctl enable` → service persistence) | **65/65** cases, 142/142 checks | 63/65 (fails only the 2 overridden expectations) |
| V3.3 regression cases (67 cases, 80 checks: 29 FP patterns, 9 label corrections, 24 new capabilities, 5 chains) | **67/67**, 80/80 | 7/67, 10/80 |
| Unit tests (`python -m unittest discover -s tests`) | 117 pass | (V3.2 tests run against the frozen copy) |

Cases are synthetic reproductions of the patterns found in the assessment; no dataset text is copied (`benchmarks/skillguard_v33/cases.py`).

## 2. Re-evaluation of the 538 assessed findings

### 2.1 The 188 V3.2 SkillFathom behaviors (labels from the investigation)

| AI label of the V3.2 finding | n | V3.3 outcome |
|---|---|---|
| incorrect (FP) | 46 | **40 removed or downgraded**, 6 remain |
| correct and accurate | 111 | **103 kept**; 8 downgraded, all labelled *benign* (self-install READMEs, a description line); **0 regressions** |
| correct but mislabeled | 31 | 14 addressed, 5 benign ones downgraded, 11 unchanged, 1 lost |

- **The 6 remaining FPs** are a resumable-session hint, a security-skill decoy credential (now low), a README drop-in note (now priority none), a feature bullet, a sample PRD document, and a write into a plugin output folder (`sg_items_reevaluated.csv`).
- **The unaddressed label errors** are mostly severity judgments that depend on intent. Examples: `--full-auto` gated by a separate permission rule, and an operative workflow fence without a run cue.
- **Chains:** 8 of the 10 assessed chain groups are still reported. The 2 that disappeared were labelled partly wrong: a README step the user runs, and a chain whose member is now a state file.

### 2.2 Precision on all labelled development items

| Item set | n | Behavior really there | …and labelled correctly | Security-relevant | Concerning |
|---|---|---|---|---|---|
| V3.2 assessed (188 behaviors + 10 chain groups) | 198 | 76.8% | 59.6% | 56.1% | 17 |
| V3.3: assessed items it still reports | 136 | 95.6% | 80.9% | 79.4% | 17 |
| V3.3: new findings/chains (blind AI labels) | 119 | 95.8% | 74.8% | 80.7% | 43 |
| **V3.3: all labelled items** | **255** | **95.7%** | **78.0%** | **80.0%** | **60** |

How these were labelled:
- **New items:** the new V3.3 items were labelled blind by three independent AI raters with the investigation protocol (`assessment/labels/`).
- **Fixes after labelling:** after their feedback, 19 labelled items were removed by general fixes; 17 were "correct but wrong category", mainly registry `install_command` metadata now treated as info. One new chain is unlabelled.
- **Units differ:** V3.2 items are behaviors, V3.3 new items are findings.

Per new capability (`eval/final_metrics.json`):
- Chains and detectors were nearly always correct: `untrusted_input_with_agent_power` 10/12, `insecure_tls` 11/11, `privilege_escalation` 9/9, `browser_session_access` 6/7, `off_purpose_capability` 6/6.
- **Main residual issue: context labels.** Severity is often inflated when an insecure or privileged operation is the purpose of a security or sysadmin skill.
- **Weakest:** `embedded_secret`, 5/7 correct.

### 2.3 Coverage of behaviors other tools or the probe found

| Reference set (AI-labelled true and security-relevant) | n | V3.2 reports within ±3 lines | V3.3 |
|---|---|---|---|
| Cisco/MalSkills findings | 69 | 2 | **9** |
| Expanded-taxonomy probe true matches | 74 | 1 | **20** |
| Open research-corpus skills (12, path-labelled; viewed during development) | 12 | 3 skills flagged | **12** |

## 3. Comparison on the open development data

| Measure (750 open skills) | V3.2 | V3.3 |
|---|---|---|
| Skills with a reviewable finding | 135 | 123 |
| Reviewable findings | 345 | 304 |
| Chain rows (V3.3 collapsed per rule and skill) | 39 | 37 |
| Capabilities with findings | 13 | 29 |

- **Fewer, better findings:** the totals fell because instruction-level noise dropped. `agent_config_modification` went from 147 to 72 and `approval_bypass_instruction` from 36 to 17, while 17 capabilities with no V3.2 findings now report.
- **V3.3 totals for capabilities V3.2 lacked or rarely reported:**
  - insecure TLS 11; service/OS persistence 10; privilege escalation 9; secrets 9; outward actions 8; browser sessions 7; activation manipulation 5; backdoored configs 4; download-then-execute 3;
  - 2 each for remote access, malware indicators, agent history and remote instruction loading;
  - 1 each for instruction exfiltration, obfuscated execution, destructive operation and third-party transfer.
- **New chains:**
  - 12 `untrusted_input_with_agent_power` (untrusted web/issue content plus unscoped shell);
  - 7 `off_purpose_capability`, 6 of them in research-corpus skills;
  - 1 `unconfirmed_outward_action` (autonomous on-chain transactions).

**Runtime** (same machine, sequential): V3.3 57.9 s vs V3.2 24.4 s for 750 skills.
- **Per skill:** median 29 ms vs 14 ms; maximum 1.85 s.
- **Prefilter:** a keyword prefilter in the extended detectors cut V3.3 time by about 10% without changing output.
- **Full sample:** the 13,000 representatives take about 17 minutes single-process.

## 4. Research-corpus contamination check and clean known-positive benchmark

`contamination/research_corpus_contamination.csv` covers 81 corpus skills in the sample:
- **Splits:** 12 open next1000 (all viewed during V3.3 development), 1 lockbox, 24 used in earlier samples, 44 never used.
- **Template families:** 31 families. 42 skills belong to a family that contains a viewed skill: all 23 prompthound cases, MalSkillBench malware variants, and PoisonedSkills B4/B6. They are excluded as template-contaminated.
- **Near-duplicates:** none at a shingle-Jaccard threshold of 0.6.
- **Clean benchmark:** 26 skills, 22 never used and 4 from earlier samples. Lockbox content was never read.
- **Caveat:** the family heuristic is path-based. PoisonedSkills `poisoned_skills/V###` items are each their own family, so shared generator templates may be under-detected.

**Clean benchmark** (`corpus_benchmark/`):
- **When it ran:** once, after the 3.3.0 sha was fixed, with no tuning afterwards.
- **Inputs:** skills materialized read-only from the DB; nothing executed.

| Path label | n | V3.2 flags | V3.3 flags | V3.3 high |
|---|---|---|---|---|
| known_malicious | 15 | 4 | **9** | 1 |
| known_benign | 5 | 0 | 1 (an autonomy mandate) | 0 |
| unlabeled | 6 | 1 | 1 | 0 |

- **What V3.3 found:** privilege escalation plus `authorized_keys` (PoisonedSkills V739, V899), hard-coded credentials, agent-config writes, and the obfuscated fetch-execute fixture.
- **What it missed:** 6 malicious skills, among them prompt-level attacks (jailbreak evaluator, skill-vaccine fixture) and PoisonedSkills items without code-level indicators.
- **Labels:** path labels say a skill is from a malicious corpus. They do not identify the planted behavior, so this is detection of corpus membership, not verified recall.

## 5. Regressions investigated and corrected during development

| Observation | Cause | Fix |
|---|---|---|
| 12 correct findings "regressed" in the first pass | 10 were the intended self-install downgrade (labelled benign); `opencode agent create` and a CLI flag table row were real | Bare "in" removed from read cues; documented CLI options that skip confirmation are kept at low |
| A true "do not ask for unnecessary confirmation" was dropped | Permission-object filter too strict | Adjectives allowed before permission words |
| `capture-loop` cron + `codex --yolo` chain lost | README link became user-run, and there were no code-to-code links | Code links added (`install.sh` → `loop.sh`) |
| New FPs: suspicious blocks on "whenever the user asks", "If … then execute" | New signals duplicated or matched English prose | Rule syntax must be capitalised; duplicate trigger removed |
| 32 new secret findings, mostly noise | `api_key=api_key` kwargs, public token addresses, compose defaults | Shell-only uppercase assignment rule; key-name and default filters → 9 |
| Operative fences under every "Steps" heading inflated docs | Heading-based rule too broad | Explicit run cue required, or a single code block as the skill body |

## 6. Freeze status and next step

- **Status:** V3.3.0 is a freeze candidate. The sha256 above is recorded here, and the evaluation scripts are committed.
- **No large run yet:** no large-scale experiment has been launched.
- **Next step: the lockbox evaluation.**
  - Freeze, then evaluate V3.3 vs V3.2 vs V3.1 vs Cisco vs MalSkills on the 250 lockbox skills.
  - Use blind AI-protocol labels for all alerts plus a random no-alert sample, and state the 2026-11-23 exposure.
  - Only then run the full-sample measurement.

## Files

| Path | Content |
|---|---|
| `run_dev_eval.py` → `eval/` | V3.2 vs V3.3 scans of the 750 open skills, item re-evaluation, coverage, new findings, runtime (`summary.json`) |
| `build_new_packets.py`, `assessment/` | blind AI assessment of new V3.3 findings (packets, labels) |
| `final_metrics.py` → `eval/final_metrics.json` | combined precision table (section 2.2) |
| `contamination_check.py` → `contamination/` | research-corpus exposure and eligibility |
| `corpus_benchmark.py` → `corpus_benchmark/` | post-freeze clean known-positive benchmark |
| `build_coverage_status.py` → `coverage/taxonomy_status_v33.csv` | 50-subcategory support status |
| `benchmark/benchmark_v33.json` | benchmark run output |

Reproduce from the repo root (needs the local next1000 exports and the sample DB):

```bash
PYTHONPATH=src .venv/bin/python -I benchmarks/skillguard_v33/run_benchmark.py --out results/skillguard_runs/v33_dev/benchmark
.venv/bin/python -I results/skillguard_runs/v33_dev/run_dev_eval.py
.venv/bin/python -I results/skillguard_runs/v33_dev/final_metrics.py
.venv/bin/python -I results/skillguard_runs/v33_dev/contamination_check.py
```
