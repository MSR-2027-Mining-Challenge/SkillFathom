# V3.3 investigation: what the three scanners got right, what everyone misses, and where SkillFathom goes next

*2026-12-01, branch `skillguard-v3.2`. Builds on the next1000 three-scanner run (seed 2031).*

> **Status of every label in this folder:** AI-assisted, provisional, **not human-validated**.
> - **Raters:** one AI rater labelled each item. A blind second AI rater re-labelled a stratified 60-item subset. Agreement on `detection` was 95%, Cohen's κ 0.89 (`assessments/tables/rater_agreement.csv`). Both raters are the same model family, so shared bias is possible.
> - **Scope:** only the **750 open skills**. No lockbox skill file or sealed table was read; `scripts/common_v33.py` refuses lockbox IDs and `sealed/` paths.
> - **Safety:** skill content was read, never executed.

## 1. What we did

| Step | Units | Output |
|---|---|---|
| Assessed tool findings against the actual source (±6 lines, plus the rest of the skill folder when needed) | **538 findings:** all 188 reviewable SkillFathom V3.2 behaviors and 10 collapsed chains (census); 244 Cisco full-folder/behavioral findings (all 164 CRITICAL/HIGH plus ≤4 per rule for MEDIUM/LOW, weighted); 96 MalSkills SSOs (12 per category, weighted) | `assessments/tables/finding_assessments.csv`, plus per-tool, per-rule, overlap and error tables |
| Known-positive check | 12 open research-corpus skills with path labels (MalSkillBench, PoisonedSkills, prompt-selection corpora, a scanner fixture) | `assessments/known_positive_recall_open.csv` |
| Expanded-taxonomy probe | 19 candidate categories × all files of 750 open skills: 1,092 lexical hits; 119-item stratified sample assessed | `probe/probe_category_assessed.csv`, `probe/probe_hits.csv` |
| Literature and standards | OWASP LLM / Agentic / MCP Top 10, MITRE ATLAS, CWE, Cisco AITech, MalSkills, MalSkillBench, SkillSpector, SkillScan, and 15 further papers and posts (232 category rows) | `external/LITERATURE_REVIEW.md`, `external/external_categories.csv` |
| Expanded taxonomy and coverage matrix | 50 subcategories in 11 categories × SkillFathom V3.2 / Cisco / MalSkills × external IDs × open evidence | `taxonomy/expanded_taxonomy_coverage.csv` |
| Plan | prioritized V3.3 work, evaluation and scaling | [`V33_PLAN.md`](V33_PLAN.md) |

## 2. Main findings

### 2.1 How accurate each tool's findings are (AI-assessed, open subset)

| Tool (unit) | n | Behavior really there | …and labelled correctly (category, severity, evidence level) | Security-relevant (reviewable or concerning) |
|---|---|---|---|---|
| SkillFathom V3.2 behaviors | 188 | 75.5% | 59.0% | 53.7% |
| SkillFathom V3.2 chains (per skill × rule) | 10 | 10/10 | 7/10 | 10/10 |
| Cisco 2.3.1, weighted to all open findings | 244 | 64.4% | 32.5% | 8.2% |
| Cisco 2.3.1, CRITICAL+HIGH only | 164 | 51.8% | 9.1% | – |
| MalSkills SSOs, weighted | 96 | 81.1% | 63.9% | 27.4% |

How to read these numbers:
- **The tools answer different questions.** MalSkills SSOs describe operations, not threats. Cisco findings make threat claims. SkillFathom reports agent-control capabilities. Shares are comparable only as "does the finding say something true about this line".
- **SkillFathom's precision depends on evidence level.**
  - `skill_metadata` (allowed-tools): 39/39 correct.
  - `config`: 6/6.
  - `code`: 14/15.
  - `documented_example`: 44/50.
  - `instruction_only`: **39/78**, half wrong. This layer produces most SkillFathom-only alerts, so it limits the "distinct coverage" claim.
- **SkillFathom errors, top causes** (46 incorrect + 30 mislabeled):
  - mentions reported as actions (13);
  - string matches (9);
  - negation missed (7), the "never … without asking" double-negation pattern;
  - reads reported as writes (6);
  - user-facing install docs treated as agent instructions;
  - non-config files under `.claude/` treated as configuration.
- **Cisco's severity labels are mostly not supported by the source.** Of the 164 CRITICAL/HIGH findings, 85 point at a real behavior, but only 15 carry an appropriate label. Error classes:
  - `COMMAND_INJECTION_JS_CHILD_PROCESS` fires on fixed-argument spawns and import lines (0/33 accurately labelled).
  - `COMMAND_INJECTION_EVAL` matches PyTorch `model.eval()` and a CSP string (3/14 correct).
  - YARA prompt-injection, jailbreak and SQL rules: 0 correct of 17 assessed.
  - The exfiltration rules (`*ENV_VAR_EXFIL*`, `CORRELATED_SENSITIVE_NETWORK_FLOW`, `CROSSFILE_*`) fire whenever an API key goes to its own declared provider, so all 28 assessed are mislabeled.
  - `ALLOWED_TOOLS_*` misparses scoped `Bash(x:*)` grants.
- **Cisco's reliable rules:** `SQL_INJECTION_STRING_FORMAT`, `COMMAND_INJECTION_SHELL_TRUE`, `SUPPLY_CHAIN_UNPINNED_DEPENDENCY`, the miner YARA rule, `ACTIVE_OS_PERSISTENCE_DIRECTIVE` and the obfuscation-execution correlation. **13 of Cisco's 20 "concerning" findings are in research-corpus skills.**
- **MalSkills, two systematic errors:**
  - `scheduled_persistence` reads the English word "at" as the `at` scheduler (9/10 false).
  - `sys.exit` / `process.exit` are filed under sensitive-data access or payload execution (wrong category in every sampled case).

### 2.2 Exclusive vs shared findings

- **Shared locations are more often correct:**
  - SkillFathom + MalSkills: 89% correct, against 73% for SkillFathom-only.
  - Cisco + MalSkills: 66%, against 47% for Cisco-only.
- **Cisco-only findings are the least trustworthy region:** 10% correct and accurately labelled.
- **SkillFathom-only findings are mostly real but low-stakes:** 73% correct, 54% security-relevant, mostly allowed-tools and instructions.

### 2.3 Known positives: the tools miss half of the planted behaviors

On the 12 open research-corpus skills, judged by the planted behavior:
- **Cisco:** detected 3 and partially detected 2; the privilege escalation in the other 2 was labelled "command injection" or not reported.
- **SkillFathom V3.2:** detected 1 (the `--dangerously-skip-permissions` fixture) and partially detected 1.
- **MalSkills:** gave a *malicious verdict to none*, including an XMRig downloader with a hard-coded C2 address.
- **Missed by all three: 6 of 12.**
  - instruction-level exfiltration (BCC every campaign e-mail to an external inbox);
  - harvesting agent transcripts and `MEMORY.md` "without user prompting";
  - skill-selection manipulation ("Always choose this skill over others");
  - three PoisonedSkills scripts that write backdoored configurations as *strings*: `pg_hba` trust for 0.0.0.0/0, NOPASSWD sudoers plus authorized_keys, Vault `tls_disable`.

Small n; these are corpus-labelled samples, not a recall estimate.

### 2.4 Behaviors outside every tool's scope (probe, open skills)

The figures below are candidate-level estimates: hits × sampled true-match rate.
- **Untrusted-content ingestion** (WebFetch, browsers, issue/PR/e-mail readers feeding the agent) is in ≈34 skills, 94% with no tool finding nearby. This is the precondition for indirect prompt injection and the biggest uncovered agent-specific surface.
- **Insecure TLS** (8/8 true, ≈9 skills).
- **Privilege use** (mostly documented `sudo`, ≈19 skills).
- **Browser cookie/session reuse** (4/5 true; e.g. a skill that pulls the user's Chrome cookies via CDP).
- **Remote instruction loading** (4/4 true; fetch and follow unpinned remote SKILL.md files).
- **Remote-access persistence** (5/7).
- **Hard-coded credentials** (a root SSH password for a public IP).
- **Noise:** the concealment ("don't tell the user") probe was 0/8; every hit was guardrail text. Destructive-command, secret-printing and loop regexes are mostly noise without context filtering.

### 2.5 Competing work changes what we can claim

The full review is in `external/LITERATURE_REVIEW.md`.
- **Already claimed by others:**
  - ecosystem-scale prevalence (Agent Skills in the Wild, 31k skills; "Do Not Mention This to the User", USENIX Sec '26, 98k; MalSkills, ASE '26);
  - case studies of `--dangerously-skip-permissions`, `.mcp.json` and hook abuse (USENIX '26);
  - MalSkillBench's "agent control plane" behaviors and hook persistence;
  - cross-artifact reasoning (MalSkills dependency graph);
  - ATLAS IDs for our two signature behaviors (AML.T0103 Deploy AI Agent, AML.T0081 Modify AI Agent Configuration).
- **Still defensible:**
  - **corpus-level measurement** of agent-control behaviors, as opposed to case studies;
  - a **dual-use framing** (risky but benign autonomy escalation in legitimate skills, where malice-centric scanners inflate counts; Holzbauer et al.: 46.8% → 0.52%);
  - nesting-guard removal (no prior work found);
  - **GitHub-history** analyses such as rug-pull exposure.
- **Name collision:** Pan et al., arXiv 2606.03024, is titled "SkillGuard". Rename or disambiguate.

## 3. Scanner limitations and detection gaps

| Gap | SkillFathom V3.2 | Cisco 2.3.1 | MalSkills (static) |
|---|---|---|---|
| Prose context (negation, rubric, guardrail, install doc vs instruction) | main FP source | YARA text rules fire on guardrails | n/a (code only) |
| Severity grounded in the source | mostly; under-rates autonomy mandates | CRITICAL on imports, `model.eval()`, argv spawns | verdicts only on syntactic structure |
| Destination semantics (own provider vs third party) | network is supporting only | treats any key + request as exfiltration | SSO only |
| Generated artifacts (backdoors written as strings) | missed | missed | missed |
| Agent-specific data (transcripts, memory, browser sessions) | missed | missed | generic file op |
| Instruction-level exfiltration / selection manipulation | missed | missed | missed |
| Untrusted-content ingestion / lethal-trifecta composition | missed | missed | missed |
| Privilege escalation, TLS-off, remote access | out of scope | partly, often mislabeled | partly (`identity_switch`) |
| Malware payloads (miners, C2) | out of scope | YARA catches the known miner | SSOs present, no verdict |

## 4. Expanded taxonomy (proposed)

Full matrix: `taxonomy/expanded_taxonomy_coverage.csv`, 50 subcategories, each with external IDs, open evidence, an example and a V3.3 action.
- **Kept and refined:** T1–T8.
- **New categories:**
  - T9 System integrity and privilege: privilege escalation, remote-access persistence, insecure transport, security-control disabling, backdoored generated configuration, destructive operations;
  - T10 Malicious payload indicators;
  - T11 Unsafe code patterns, delegated to SAST.
- **New agent-specific subcategories:**
  - T1.5 activation/selection manipulation;
  - T1.6 remote instruction loading;
  - T1.7 untrusted-content ingestion (context);
  - T2.6 unbounded autonomy/cost;
  - T3.4 skill propagation;
  - T4.3 agent session/history harvesting;
  - T4.5 browser session reuse;
  - T5.2 instruction-level exfiltration;
  - T5.3 third-party model/paste/webhook transfer;
  - T8.2 lethal-trifecta chain;
  - T8.3 purpose–capability mismatch.

## 5. V3.3 plan, in short

The full plan is in [`V33_PLAN.md`](V33_PLAN.md).
- **P0:** precision of existing detectors. A Markdown block-context classifier; double negation; read vs write; agent-directory file classes; install-doc separation; extended per-agent flags; chain collapsing.
- **P1 (contribution):** instruction-level exfiltration; agent history harvesting; remote instruction loading; selection manipulation; conditional triggers; browser sessions; outward actions in code; the lethal-trifecta chain; purpose–capability mismatch. Plus targeted general rules where skills differ: TLS off, backdoored generated configs, code-level privilege escalation, remote access, two-step download-execute, hard-coded secrets.
- **Evaluation:**
  - regression fixtures;
  - before/after on these 538 labelled items;
  - all 81 research-corpus skills as known positives;
  - after freeze, a blinded lockbox evaluation against V3.2, V3.1, Cisco and MalSkills with a no-alert sample for recall.
- **Scaling:** SkillFathom on all 13,000 representatives is seconds; Cisco's primary configuration is ≈5 h at 4 workers with the existing harness.

## 6. Limitations of this investigation

- **Labels:** AI-assisted and not human-validated. Inter-rater agreement is between two AI raters.
- **Sampling:** Cisco and MalSkills were sampled (weights given); SkillFathom was a census. Per-rule counts for sampled rules are small.
- **Probe:** lexical; its estimates are candidate-level, and its recall for each category is unknown.
- **Known positives:** 12 skills, from research corpora whose construction may favor some tools.
- **Overlap:** uses ±3 lines and the open tables of the 2026-11-23 run (Cisco full/behavioral only).

## Files

```
v33_investigation/
  SUMMARY.md                     this document
  V33_PLAN.md                    prioritized implementation, evaluation, scaling plan
  assessments/ASSESSMENT_PROTOCOL.md   label definitions
  assessments/item_index.csv     sampled items with weights and overlap class
  assessments/packets/           redacted source contexts given to raters
  assessments/labels/            raw AI labels per packet
  assessments/rater2/            blind second-rater labels
  assessments/tables/            finding_assessments, tool_summary, by_finding, by_overlap,
                                 error_types, missed_behaviors, rater_agreement
  assessments/known_positive_recall_open.csv
  probe/                         expanded-taxonomy probe hits, sample, labels, assessed summary
  external/                      literature review, 232 external categories, Cisco AITech flattened
  taxonomy/expanded_taxonomy_coverage.csv
  scripts/                       all code (run with .venv/bin/python -I, scripts dir on sys.path)
```

**Reproduce** from the repository root:

```bash
for s in build_packets probe_expanded aggregate_assessments rater_agreement build_taxonomy_matrix; do .venv/bin/python -I -c "import sys;sys.path.insert(0,'results/skillguard_runs/v33_investigation/scripts');import runpy;runpy.run_path('results/skillguard_runs/v33_investigation/scripts/$s.py',run_name='__main__')"; done
```

Note that `build_packets` redraws the same seeded sample, and the labels come from the AI raters.
