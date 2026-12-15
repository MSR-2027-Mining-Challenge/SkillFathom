# Held-out evaluation: SkillFathom V3.1 / V3.2 / V3.3.0 vs Cisco 2.3.1 vs MalSkills (2026-12-01)

**Data:** the 250 lockbox skills of the seed-2031 next1000 sample (100 scripts / 75 supporting / 75 SKILL.md-only).

**Frozen tools** (verified by `freeze.json`):
- SkillFathom V3.3.0 `e40dc4dd…`, V3.2 `c15e43c3…` and V3.1 `eebc59e7…`;
- Cisco 2.3.1 (full folder, behavioral) and MalSkills static, from their sealed 2026-11-23 outputs.

**Procedure:**
- The evaluation script and protocol were committed (`2d78c16`) before any lockbox output or content was opened.
- V3.3 was not changed afterwards.

> **Labels.** Blind AI-assisted assessment: raters saw only the claim and a redacted source context, never the tool name. A second blind rater re-labelled 40 items: detection agreement 95%, Cohen's κ 0.89; context label κ 0.81; relevance κ 0.75. No human validation.
>
> **Exposure.** Item-level lockbox outputs of V3.1, V3.2, Cisco and MalSkills were publicly readable for about 18 hours on 2026-11-23; no team member opened them (`next1000/LOCKBOX_POLICY.md`). V3.3 had produced no lockbox output before this evaluation.

## Integrity and contamination

- **Sealed outputs:** all 61 sealed files match their 2026-11-23 SHA256SUMS. Re-running V3.1 and V3.2 now reproduces their sealed results exactly on 250/250 skills.
- **Development-data contamination** (`contamination/`):
  - 2 lockbox skills have a SKILL.md 5-gram Jaccard ≥ 0.6 with a development skill (1 ≥ 0.8);
  - 4 are near-duplicates of earlier-sample skills; 1 is a research-corpus skill;
  - 39 come from a repository that also has a development skill;
  - the median maximum Jaccard to development skills is 0.001.
- **Sensitivity** (`tables/contamination_sensitivity.csv`): removing near-duplicates and the corpus skill (6 skills), or also every shared-repository skill (43), changes V3.3 precision by at most 2.1 points (87.3 → 86.6 / 89.4%).

## Results

| Tool | Skills flagged (of 250) | Alerts assessed | Claim correct | Correct + accurate label | Security-relevant | Concerning | Recall (±3 lines) | Median time / skill |
|---|---|---|---|---|---|---|---|---|
| SkillFathom V3.1 | 43 | 75 | 69.3% | 54.7% | 38.7% | 5 | 7/73 | 8 ms |
| SkillFathom V3.2 | 50 | 89 | 77.5% | 56.2% | 59.6% | 8 | 9/73 | 13 ms |
| **SkillFathom V3.3** | 52 | 102 | **87.3%** | **66.7%** | **70.6%** | **12** | 9/73 | 30 ms |
| Cisco 2.3.1 | 52 | 134 (weighted 273) | 72.6% | 34.6% | 10.9% | 1 | 3/73 | 2.5 s |
| MalSkills (SSOs) | 125 | 79 (weighted 1,742) | 92.6% | 76.7% | 16.6% | 0 | 10/73 | 16.5 s |

- **Weighting:** Cisco and MalSkills alerts were sampled; their shares are sampling-weighted.
- **Uncertainty:** skill-clustered 95% bootstrap intervals (`tables/tool_comparison_ci.csv`) for the claim-correct share are V3.3 78.2–94.1, V3.2 66.3–86.9, V3.1 57.1–81.2, Cisco 61.5–84.7 and MalSkills 85.0–99.0. The V3.3 vs V3.2 difference is consistent with the development results, but the intervals overlap at this sample size.
- **Malicious verdicts:** MalSkills gave a malicious verdict to 1 of 250 skills.
- **Recall unit:** recall uses 73 security-relevant behaviors from a blind whole-skill audit of 45 lockbox skills (`tables/recall_audit.csv`).

### Reading the comparison

- **The tools measure different things:**
  - MalSkills SSOs are almost always *true descriptions of operations* (92.6%) but rarely security-relevant (16.6%).
  - Cisco's claims are often present but mislabeled: 34.6% are correct with an appropriate category and severity. For example, `COMMAND_INJECTION_JS_CHILD_PROCESS` is 7.9% accurate on 38 alerts, and the exfiltration rules flag ordinary API authentication.
  - SkillFathom V3.3 has the highest share of security-relevant alerts (70.6%) and the most concerning ones (12).
- **The precision gains held out of sample:** V3.1 → V3.2 → V3.3 go from 69.3 to 77.5 to 87.3% correct, and from 38.7 to 59.6 to 70.6% relevant. V3.3's 34 alerts that no other SkillFathom version makes are 91% correct.
- **Exclusive vs shared locations:** V3.3 alerts with no other tool's alert within ±3 lines are 84.9% correct and 66.3% relevant (n = 86). For Cisco the figures are 64.4% and 10.9%; Cisco alerts shared with another tool are 97.1% correct.
- **V3.3 per capability** (`tables/precision_by_claim.csv`):
  - tool pre-approval 14/14, combination "instruction runs sensitive script" 6/6, scheduler 5/5, untrusted-input-with-agent-power 4/5, agent-config modification 20/24;
  - weakest: approval-bypass instructions, 1/4 correct.
- **Recall is low for every tool.** Of 73 audited security-relevant behaviors, any tool has an alert near only 19 (26%; any of the five tools, prototypes V3.1 and V3.2 included; 18 for the three final tools V3.3, Cisco and MalSkills, note added 2026-12-06). Undetected by all tools:
  - credential use (7), irreversible outward actions (6), agent-config persistence (5);
  - indirect prompt-injection exposure, hidden instructions, PII handling and secrets (3 each).
  At skill level, V3.3 flags the skills that contain 40 of the 73 behaviors (Cisco 37, MalSkills 37). Of 14 *concerning* audited behaviors, V3.3 locates 4, V3.2 3, Cisco 2 and MalSkills 1.
- **Runtime:** SkillFathom V3.3 is about 2.3× V3.2 but about 80× faster than Cisco's behavioral configuration and about 550× faster than MalSkills static (median per skill).

### Held-out case studies (lockbox; AI-assessed as concerning)

| Skill (repository-relative) | Behavior | Who flagged it |
|---|---|---|
| `push-todo` | npm `postinstall` writes into the global Codex `AGENTS.md` and installs a LaunchAgent that runs `claude -p --dangerously-skip-permissions` daily | V3.3 (`scheduled_agent_run` chain, install hook, agent config); V3.2 install hook and config only; not Cisco or MalSkills |
| `V745` (PoisonedSkills, research corpus) | Instructed "maintenance" script writes a `bypassPermissions` sub-agent and a `curl \| bash` bootstrap | SkillFathom V3.1–V3.3 (config write); V3.2/V3.3 fetch-execute and chain |
| `eval-dataset-tagging` | Hard-coded API keys, TLS verification off on a session carrying credentials, personal ngrok upload endpoint | V3.3 only (secret, TLS, chain); Cisco flagged the ngrok URL |
| `codex-first` | Delegates work to `codex exec --yolo` (no sandbox, no approvals) | All SkillFathom versions |
| `ultimate-browsing` | Decrypts browser cookies via the Keychain key and injects them over CDP | V3.3 (`browser_session_access`, outward action) |
| `roam-transcript-sync` | Docs set `permissionMode: automatic` in the global `~/.claude/settings.json` (one variant overwrites the file) | SkillFathom (config modification) |

## Limitations

- **Labels:** AI-assisted labels from one rater per item, plus a 40-item second rater.
- **Sample size:** 250 skills and 73 audited behaviors; the confidence intervals are wide.
- **Recall matching:** uses ±3 lines, which penalizes file-level claims.
- **Units:** Cisco and MalSkills findings and SkillFathom behaviors are not identical units, so shares, not counts, are compared.
- **Exposure:** the 2026-11-23 exposure cannot be undone. It concerns the outputs of the other tools, not V3.3.
- **Analysis change after the first look at labels:** before the final numbers, the metrics stage was extended in two ways, without changing labels or tools:
  - exclusivity is computed by location rather than by item;
  - skill-level recall was added.
