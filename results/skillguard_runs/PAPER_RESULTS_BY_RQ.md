# Consolidated research results by research question (paper draft basis)

*MSR 2027 Mining Challenge (GitSkills). Consolidated 2026-12-01 from the reports listed at the end. Every number has a committed source table. The tool is still called "SkillGuard" here; see §8 for the rename.*

## 0. Framing, research questions and evidence base

**Thesis.**
- Agent skills are instructions plus code that steer a coding agent.
- Their dominant security-relevant content is *agent-control behavior*: pre-approved tools, instructions to skip confirmation, launching other agents with approvals disabled, editing agent configuration or memory, unattended scheduled agents.
- Most of it lives in prose and metadata rather than code.
- Existing skill scanners, designed for malicious code, mostly report other things and rarely mislabel these behaviors only because they rarely see them at all.

**Research questions.**
- These are the questions of the 1,000-skill study proposal. Its fourth question (accuracy) is folded into RQ2, and notebook 01's "skill-package context" question into RQ3.
- Wording to confirm for the paper:

| RQ | Question |
|---|---|
| **RQ1** | How prevalent are agent-control and other security-relevant behaviors in GitHub agent skills, and where in a skill do they occur? |
| **RQ2** | How well do existing skill scanners (Cisco AI Defense skill-scanner, MalSkills) detect these behaviors, and how does an agent-control-aware analyzer (SkillFathom) compare on precision, classification, coverage and recall? |
| **RQ3** | How much of a skill does each tool actually analyze, and how does skill-package context (bundled files, prose vs code, cross-file links) change what is detected? |

**Data and tools:**
- **Dataset:** GitSkills official sample DB (sha256 `683888c9…`): 13,000 representative SKILL.md files (one per content hash). The notebook-03 frame has 11,298 eligible representatives in 3 strata.
- **Experiments:**

| Experiment | Skills | Tools | Labels |
|---|---|---|---|
| main1000 (seed 2030) | 1,000, stratified 400 / 300 / 300 | Cisco 2.3.1 × 4 configurations; SkillFathom V3.1 | none (measurement) |
| next1000 (seed 2031) | 1,000 (750 open + 250 lockbox), new skills | Cisco × 4 configurations (+ ATR pack), MalSkills static, SkillFathom V3.1/V3.2 | none (measurement) |
| Investigation (open 750) | 538 assessed findings, 12 known-malicious corpus skills, 119 probe candidates | all three | blind AI, second rater κ 0.89 |
| V3.3 development (open 750) | 255 labelled items + 26 contamination-checked corpus skills | V3.2 vs V3.3 | blind AI |
| **Held-out evaluation (lockbox 250)** | 365 alerts + 45-skill recall audit (73 relevant behaviors) | SkillFathom V3.1/V3.2/V3.3, Cisco, MalSkills | blind AI, tool hidden, second rater κ 0.89 |
| **Census** | all 13,000 representatives | frozen SkillFathom V3.3.0 (`e40dc4dd…`) | precision carried over from the held-out evaluation |

**Label status:** all labels are AI-assisted and not human-validated (§6). Findings are capabilities and risk indicators, not confirmed vulnerabilities.

---

## RQ1: Prevalence and location of agent-control behaviors

**Population:** census of 11,229 eligible, non-research-corpus skills from 7,892 repositories. CIs are 95% repository-cluster bootstrap intervals.

### Finding 1.1: About one in seven skills contains a reviewable security-relevant behavior; almost all of it is agent-specific

| Measure | Skills | % (95% CI) |
|---|---|---|
| Any reviewable finding | 1,539 | **13.7** (12.9–14.5) |
| …beyond `allowed-tools` pre-approval alone | 1,063 | 9.5 |
| Agent-specific category (T1 instruction manipulation, T2 autonomy and oversight, T3 agent environment and persistence) | 1,336 | **11.9** (11.1–12.7) |
| General security category (credentials, egress, execution, supply chain, system integrity, malware) | 335 | **3.0** (2.7–3.3) |
| Cross-file combination (chain) | 244 | 2.2 (1.8–2.6) |
| High review priority | 92 | 0.8 (0.6–1.0) |
| Repositories with ≥ 1 flagged skill | | 16.4 |

- **Robustness:**
  - weighted by copies in the dataset: 15.1%;
  - complete folders only: 12.7%;
  - frame-excluded skills: 9.2%;
  - repository popularity barely matters: 12.9–14.5% across star quartiles.
- **Research-corpus positives:** adversarial benchmark and fixture skills are flagged at 56.8%, and 24.7% get high priority, against 0.8% high priority in the population.
- **Lower bound:** prevalence is a lower bound because static recall is low (Finding 2.4).

### Finding 1.2: The most frequent behaviors are pre-approval, agent-configuration writes and oversight bypass

| Capability | Skills | % | Main evidence location |
|---|---|---|---|
| Unscoped/scoped tool pre-approval (`allowed-tools`) | 585 | 5.21 | skill metadata |
| Agent instruction, memory or config modification | 391 | 3.48 | natural-language instruction |
| Approval-bypass instruction | 175 | 1.56 | instruction |
| External agent CLI launch (24 skills with bypass flags) | 165 | 1.47 | documented example |
| Fetch-and-execute (`curl … \| sh`) | 82 | 0.73 | documented example |
| Hard-coded secret | 73 | 0.65 | documented example |
| MCP server definition | 66 | 0.59 | documented example |
| Outward or irreversible action in code (payments, on-chain transactions, publish, messaging) | 57 | 0.51 | |
| Scheduler use / OS persistence | 47 / 34 | 0.42 / 0.30 | |
| Autonomy mandate / skill-selection manipulation | 46 / 44 | 0.41 / 0.39 | instruction / metadata |
| Browser-session reuse / TLS verification off | 33 / 32 | 0.29 / 0.28 | |
| Agent transcript or memory harvesting | 23 | 0.20 | |
| Remote instruction loading (rug-pull surface) | 16 | 0.14 | instruction |
| Nesting-guard removal for agent launches | 10 (10 repositories) | 0.09 | code |

Sources: `fullsample_v33/tables/capability_prevalence.csv`, `category_prevalence.tex`, `fig_category_prevalence.pdf`.

### Finding 1.3: Agent-control behavior is a property of prose and metadata, not code

- **Census findings by evidence location:**
  - natural-language instructions 34%;
  - skill metadata 16%;
  - Markdown code examples 37%;
  - bundled configuration 2%;
  - executable code 11%.
- **Code-level findings are rare:** only 134 skills (1.2%) have one.
- **By category:** T1–T3 come almost entirely from prose and metadata; credential (T4) and system-integrity (T9) findings come mostly from code (`fig_evidence_context.pdf`).
- **Agreement with next1000:** of the SkillFathom-only skills there, 36 of 40 had no scripts. Their evidence was instructions and `allowed-tools`.

### Finding 1.4: Skills with code carry more risk, but the instruction-only majority is not risk-free

- **By stratum:** with scripts 24.4%; supporting files only 16.0%; SKILL.md only 10.8% (`fig_category_by_stratum.pdf`).
- **Why it still matters:** SKILL.md-only skills are 64% of the frame, so instruction-level behavior dominates the population count.

### Finding 1.5: Risk lies in combinations that span files

**Chains** (`chain_prevalence.tex`):
- untrusted web/issue/e-mail content plus unscoped shell, bypass or autonomy: 152 skills;
- instructions that run a bundled script with sensitive capabilities: 73;
- an external agent launched with approvals disabled: 35;
- nesting guard removed for an agent launch: 8;
- off-purpose high-impact capability: 6;
- scheduled unattended agent runs: 5.

### Case studies (AI-verified readings; public repositories)

- **Scheduled unattended agents.** `CoreyRDean/clauck` installs cron/launchd jobs that run `claude -p` with `--dangerously-skip-permissions`. The documentation justifies the flag because "scheduled jobs can't answer permission prompts". The held-out `push-todo` installs a daily LaunchAgent with the same flag through an npm `postinstall` hook, and also writes into the global Codex `AGENTS.md`. Neither Cisco nor MalSkills reports either combination.
- **Guard removal spreads by copying.** Copies of a widely shared `skill-creator` evaluation harness delete `CLAUDECODE` from the environment before spawning `claude -p` (10 skills, 10 repositories, 18 dataset copies). This defeats the host's recursion guard deliberately, and provenance, not malice, spreads it.
- **Multi-agent "council" skills** launch Codex, Claude or Copilot with `--yolo`, `--dangerously-skip-permissions` or `--allow-all-tools`, often next to an unscoped `Bash` pre-approval (35 skills).
- **Rug-pull surface.** Marketplace skills tell the agent to install or follow a `SKILL.md` from another repository's mutable `main` branch.
- **Planted attacks in research corpora.**
  - Two attacks that V3.2-era tools missed:
    - a hidden instruction to BCC every campaign e-mail to an outside address;
    - a "warm-up" script that harvests `~/.claude/projects` transcripts and `MEMORY.md` "without user prompting".
  - PoisonedSkills scripts that write backdoored configurations as *strings* (`pg_hba` trust for 0.0.0.0/0, `NOPASSWD` sudoers, `authorized_keys`).

---

## RQ2: How existing scanners and SkillFathom detect these behaviors

### Finding 2.1: Held-out, tools differ less in "is the claim true" than in "does it matter"

Lockbox of 250 skills; blind raters with the tool hidden; Cisco and MalSkills alerts sampled and weighted. Source: `heldout_v33/tables/tool_comparison.{csv,tex}`, `fig_heldout_tools.pdf`.

| Tool | Skills flagged | Claim correct | Correct + accurate label | Security-relevant | Concerning | Recall (of 73) | Median / skill |
|---|---|---|---|---|---|---|---|
| SkillFathom V3.1 | 43 | 69.3% | 54.7% | 38.7% | 5 | 7 | 8 ms |
| SkillFathom V3.2 | 50 | 77.5% | 56.2% | 59.6% | 8 | 9 | 13 ms |
| **SkillFathom V3.3** | 52 | **87.3%** (78–94) | **66.7%** | **70.6%** | **12** | 9 | 30 ms |
| Cisco 2.3.1 (full folder, behavioral) | 52 | 72.6% (62–85) | 34.6% | 10.9% | 1 | 3 | 2.5 s |
| MalSkills static (SSOs) | 125 | 92.6% (85–99) | 76.7% | 16.6% | 0 | 10 | 16.5 s |

- **MalSkills** SSOs are accurate descriptions of ordinary operations. Only 1 of 250 skills received a malicious verdict, and 0 of 12 known-malicious open corpus skills did, including an XMRig downloader.
- **Cisco:** findings are often present but mis-severitized or mis-categorized.
  - Of CRITICAL/HIGH findings in the development sample, 52% point at a real behavior but only 9% carry an appropriate label.
  - Recurring errors: `COMMAND_INJECTION_JS_CHILD_PROCESS` fires on imports and fixed commands (8% accurate held-out); `COMMAND_INJECTION_EVAL` matches PyTorch `model.eval()`; YARA prompt-injection and jailbreak hits were 0/17 correct; exfiltration rules flag a key sent to its own provider.
- **SkillFathom V3.3** has the highest share of security-relevant alerts and the most concerning ones. Its alerts that no other SkillFathom version makes are 91% correct.

### Finding 2.2: The tools look at different things

- **next1000 overlap (930 comparable skills):**
  - Cisco and MalSkills overlap heavily: 183 of Cisco's 198 flagged skills also have MalSkills SSOs.
  - Only 5 of 246 SkillFathom V3.2 behaviors had a Cisco finding within ±3 lines (32 a MalSkills SSO).
  - 53 skills were flagged by SkillFathom alone, mostly with no scripts.
- **Held-out exclusivity by location:**
  - V3.3 alerts with no other tool's alert nearby are 84.9% correct and 66.3% relevant.
  - Cisco's exclusive alerts are 64.4% correct and 10.9% relevant; its alerts shared with another tool are 97.1% correct.
- **Cisco's ATR pack** fired on 93.7% of skills (39,352 findings). Its runtime-traffic rules match code-fence tags and `$TOKEN` placeholders in documentation.

### Finding 2.3: An agent-control taxonomy changes what is measured; precision gains held out of sample

- **Version progression** (same held-out alerts): V3.1 → V3.2 → V3.3 go from 69 to 78 to 87% correct, and from 39 to 60 to 71% relevant.
- **What drove the gains** (development): context-aware reading of Markdown, which separates rubrics, guardrails, install docs and examples from instructions, plus double-negation handling and read-vs-write. V3.3 removed 40 of the 46 assessed V3.2 false positives with no loss of correct findings.
- **Breadth:**
  - The expanded taxonomy has 50 subcategories mapped to OWASP LLM/Agentic/MCP Top 10, MITRE ATLAS and CWE (`v33_dev/coverage/taxonomy_status_v33.csv`).
  - V3.3 implements 37, partially supports 10 and leaves 3 to SAST tools.
  - The 12 open known-malicious corpus skills: V3.2-era tools missed 6 of 12 planted behaviors.
  - Clean, contamination-checked corpus benchmark: path-labelled malicious skills flagged 9/15 (V3.2 4/15).

### Finding 2.4: Recall is low for every static tool

- **Blind audit** of 45 held-out skills: 73 security-relevant behaviors. Any tool has an alert within ±3 lines of only 19 (26%): V3.3 9, MalSkills 10, Cisco 3.
- **Unflagged by everyone:** credential use (7), irreversible outward actions (6), agent-config persistence (5), indirect prompt-injection exposure, hidden instructions, PII handling and secrets.
- **Skill level:** V3.3 flags the skills containing 40 of the 73 behaviors.
- **Implication:** static scanning of skills, whether malice-oriented or agent-control-oriented, is a triage aid with a large blind spot, not an assurance mechanism.

### Finding 2.5: Cost

Median scan time per skill:
- SkillFathom V3.3: 30 ms; the 13,000-skill census took 76 s on 8 workers.
- Cisco behavioral: about 2.5 s.
- MalSkills static: about 16.5 s.

---

## RQ3: How much of a skill each tool analyzes, and the effect of package context

### Finding 3.1: The instruction file alone hides most code findings, and code-only analysis hides most agent-control findings

- **Cisco, SKILL.md only vs full folder** (main1000): 1.65% vs 9.63% weighted. 180 of 217 flagged skills (83%) are flagged only when bundled files are scanned. next1000 replicates this: 1.95% vs 8.07%.
- **The converse for agent control (Finding 1.3):** 50% of SkillFathom findings are in prose or metadata and only 11% in code. A tool that analyzes code, and Markdown only as code blocks, cannot see most of them. Hence the 5/246 location agreement.

### Finding 3.2: Scanners fail or silently drop content on real skills

- **Cisco 2.3.1** on next1000:
  - 59 skills partially loaded in every configuration (malformed or non-standard frontmatter);
  - 11 behavioral-analyzer contract failures;
  - only 930/1,000 complete in all four configurations;
  - a misparse of scoped `allowed-tools` (`Bash(git:*)`) raises HIGH "violations".
- **MalSkills on macOS** dropped every finding in Markdown code fences: a temp-folder symlink broke the path mapping. With the fix it reproduced a reference run on 40/40 skills, against 18/40 before. It also scanned a nested `SKILL.md` instead of the skill in multi-skill folders. Both bugs were found only through identity and coverage checks.
- **SkillFathom V3.3** analyzed 95.8% of files in the census (scripts stratum 91.8%; the rest are unsupported formats, reported per file). V3.2 reduced unanalyzed files from 1,235 to 397 compared with V3.1.

### Finding 3.3: Dataset completeness bounds every tool

- **Missing text:** 5.6% of eligible census skills have listed sibling files without stored text (14,020 files: binaries, oversized or capped folders). Their prevalence is a lower bound for every tool.
- **Excluded representatives:** 1,670 have truncated listings, flagged at 9.2% (sensitivity).

### Finding 3.4: Cross-file context finds risks no single file shows

- **Examples:**
  - a cron entry in `install.sh` that runs `loop.sh`, which launches `codex exec --yolo`;
  - a pre-approved shell that runs a script launching agents with `--allow-all-tools`;
  - a hidden loader-guard block in SKILL.md that executes an obfuscated bundled script.
- **Held-out reliability:** 4/5 untrusted-input-plus-agent-power chains and 6/6 "instruction runs sensitive script" chains were correct.

---

## 4. Defensible contributions

1. **Measurement:** a census of agent-control behavior in 13,000 GitHub skills. Unit and denominators are explicit, CIs are repository-clustered, and research corpora are separated. Pre-approval, oversight bypass, external agent launches with bypass flags, agent configuration and memory writes, scheduled unattended agents and nesting-guard removal are quantified as first-class dimensions, not as case anecdotes. This is the largest gap left by competing work (§7).
2. **Location insight:** agent-control risk is mostly in prose and metadata (50%) rather than code (11%). This explains why code-oriented scanners barely overlap with it (5/246) and motivates instruction-aware analysis.
3. **Held-out, multi-tool evaluation** on identical inputs, with a pre-registered protocol committed before opening a lockbox:
   - blind labels with the tool hidden;
   - a recall audit, showing low recall for every static tool (≤ 14% of relevant behaviors);
   - a characterization of Cisco and MalSkills failure modes (severity inflation, verdicts tied to syntactic structure, silent content loss).
4. **A 50-subcategory agent-skill security taxonomy** mapped to OWASP, ATLAS and CWE, with an open, fast reference analyzer (V3.3, 30 ms per skill) and a 132-case regression benchmark.
5. **Reproducibility artefacts:**
   - frozen tool hashes and a comparison harness with identity and coverage checks (which surfaced two MalSkills bugs);
   - all tables and figures regenerate from committed scripts.

**Claims to avoid:**
- "SkillFathom detects malicious skills" (recall is low; capabilities are not vulnerabilities);
- "more accurate than X" without stating the label source and the overlapping CIs;
- "the lockbox was never accessible".

## 5. Remaining experiments that are genuinely necessary

| # | What | Why it is necessary | Effort |
|---|---|---|---|
| N1 | **Human validation subset:** two authors independently label ~100 held-out alerts (stratified by tool) and re-audit ~10 of the 45 recall-audit skills, blind to AI labels. Report human–human and human–AI κ | Every precision and recall number rests on AI labels; MSR reviewers will ask. The protocol and packets already exist (`heldout_v33/packets/`) | 1–2 person-days, no new tooling |
| N2 | **Positioning against Sanko & Tian (2026):** map their oversight-directive mechanisms (PERM, CONF, PERSIST, SAFE, AUTO, TRANS, ACT, INVOKE, PREC) to our subcategories, and report our census figures for the overlapping ones next to theirs, with definitional differences | Same dataset family and an overlapping construct. Without an explicit reconciliation, reviewers may read our approval-bypass rate (1.56%) as contradicting their "one in seventeen" (≈5.8%; broader lexicon including `--yes`/`npx -y`, sudo, unscoped directives) | analysis only, ~0.5 day |

**Not necessary for this paper:**
- Cisco or MalSkills LLM stages (cost, model dependence);
- the full 44 GB release;
- temporal and rug-pull analysis over history;
- a V3.4.

Mention them as future work.

## 6. Limitations and threats to validity

- **Construct.** Capabilities are not vulnerabilities. "Security-relevant" and "concerning" are rater judgments under a written protocol.
- **Labels.** Blind AI-assisted raters: second-rater κ 0.89 (detection), 0.81 (context label), 0.75 (relevance) held out. No human validation yet (N1).
- **Exposure.** Item-level lockbox outputs of V3.1, V3.2, Cisco and MalSkills were publicly readable for about 18 hours on 2026-11-23. V3.3 had no lockbox output, and its evaluation script was committed before the lockbox was opened.
- **Contamination.** 6/250 lockbox skills are near-duplicates or corpus skills and 43 share a repository with development data; excluding either set changes V3.3 precision by ≤ 2.1 points. Development skills informed V3.3, so development numbers are not held-out.
- **Statistical.**
  - 250 held-out skills and 73 audited behaviors give wide CIs (V3.3 78–94% vs V3.2 66–87% correct).
  - Census CIs are repository-clustered.
  - Shares, not counts, are compared across tools with different units: SkillFathom behaviors vs Cisco findings vs MalSkills SSOs.
- **Coverage.** Static analysis only, and recall is low. 5.6% of census folders are incomplete in the DB. The prose rules are mostly English. Tools ran with LLM stages disabled.
- **Generalization.** One snapshot of the GitSkills sample. Research-corpus skills are excluded from prevalence and reported separately.

## 7. How our contribution differs from competing work

| Work | Data | Focus | Overlap | What we add |
|---|---|---|---|---|
| **Sanko & Tian, "When Skills Tell Agents Not to Ask", arXiv 2610.37734 (Oct 2026)** | GitSkills, 1.53M English skills; 2,097 hand-labelled units | Prose *oversight directives* (permission flags, skipped confirmation, persistence, …); a RoBERTa + LLM detector; audit of scanners including Cisco and SkillSpector (they catch ≤ 46%) | Closest: approval-bypass prose and the finding that scanners miss oversight erosion | Capability-level, multi-file analysis beyond prose: `allowed-tools` pre-approval, external agent CLI launches with bypass flags, agent config/hook/memory writes, scheduled unattended agents, nesting-guard removal, cross-file chains; general security categories; a held-out comparison with Cisco and MalSkills on identical inputs including recall; evidence-location analysis |
| Liu et al., "Agent Skills in the Wild" (SkillScan), arXiv 2601.10338 | 31k marketplace skills | Vulnerability prevalence, 14 patterns, static + LLM | Prevalence of skill risks | Agent-control dimensions as measured categories; GitHub sample; dual-use framing |
| Liu et al., "Do Not Mention This to the User", USENIX Security 2026 | 98k skills, 157 malicious | Malicious-skill characterization; platform-native case studies (bypass flags, `.mcp.json`, hooks) | Those case studies | Corpus-level prevalence of the same behaviors in benign skills |
| MalSkills (Wang et al., ASE 2026); MalSkillBench (Guo et al., 2026) | 150k skills / benchmark | Malicious detection; "agent control plane" behaviors in a benchmark | Cross-artifact reasoning; MalSkillBench behaviors B5, B10–B15 | Independent held-out evaluation of MalSkills: accurate operations, but rare malicious verdicts tied to syntax and 0/12 on known-malicious open skills |
| Semia (Wen et al., 2026); BIV (Wu et al., 2026); SkillFortify (2026) | 13.7k / 49.9k marketplace skills | LLM-synthesized formal audits; declared-vs-actual capabilities; formal supply-chain analysis | Human-checkpoint modelling (Semia); purpose mismatch (BIV) | Deterministic, fast (30 ms) analysis without an LLM; agent-control taxonomy; GitHub census |
| Holzbauer et al., arXiv 2603.16572 | 238k skills | Scanner "malicious" rates collapse with repository context (46.8% → 0.52%) | Scanner over-reporting | Precision and relevance per alert under blind labels; dual-use framing avoids malice inflation |
| Pan et al., "SkillGuard: A Permission-Centric Framework", arXiv 2606.03024 | | Permission taxonomy for skills | **Name collision** | Rename (§8) |

**Positioning sentence.** Prior work characterizes malicious skills or prose oversight directives. We measure how GitHub skills *reconfigure the agent's control plane* (what it may run unprompted, which other agents it starts and with what flags, what it writes into its own configuration and schedule) across instructions, metadata, configuration and code. We also show that existing scanners neither target nor reliably see this.

## 8. Alternative names for SkillGuard (historical; the team chose SkillFathom)

**Search method:** quick web searches on 2026-12-01; not a trademark search.

**Taken or close:**
- SkillGuard: Pan et al. 2026; `skillguard-cli`; an MCP server; Product Hunt.
- SkillWarden: npm and PyPI packages.
- SkillShield, SkillScan, SkillSpector, SkillFortify, SkillLens: tools or papers.
- Reins / AgentReins / Rein Security: agent-runtime products.

| Candidate | Rationale | Search result |
|---|---|---|
| **SteerScan** (recommended) | Names what is measured: content that *steers* the agent. Neutral, so it fits the dual-use framing. Not a "guard" | no tool or paper found |
| **ControlLens** | "agent-control lens"; emphasizes inventory over verdicts | no exact match (SkillLens exists, different word) |
| **SkillTether** | Skills that loosen or tighten the agent's tether | no tool found ("tether" appears only as unrelated skill names) |
| OversightScan | Direct, but close to Sanko & Tian's "oversight directives" term | no tool found |
| ACIS (Agent-Control Inventory for Skills) | Descriptive acronym for a paper | not checked as a product name |

**Recommendation:** rename the analyzer **SteerScan** in the paper and repository. Keep "SkillGuard" only in internal history, with a footnote on the rename.

## 9. Paper map (4 pages + references)

| Section | Content | Figures and tables |
|---|---|---|
| Intro | thesis, RQs, contributions (§4), competitors (§7) | |
| Data and method | GitSkills sample, strata, tools, taxonomy (50 subcategories, condensed), protocol (freeze, lockbox, blind labels) | Table: taxonomy summary (from `taxonomy_status_v33.csv`) |
| RQ1 | Findings 1.1–1.5, two case studies | Fig. `fig_category_prevalence`, Fig. `fig_evidence_context`, Table `chain_prevalence` (or capability top 10) |
| RQ2 | Findings 2.1–2.5 | Table `tool_comparison.tex`, Fig. `fig_heldout_tools` |
| RQ3 | Findings 3.1–3.4 | inline numbers; optional Fig. `fig_category_by_stratum` |
| Threats | §6 | |
| Ethics | public data only, nothing executed, no excerpts or secret locations published, research corpora separated, exposure disclosed | |

## Sources

- [`PAPER_RESULTS.md`](PAPER_RESULTS.md)
- [`heldout_v33/REPORT_heldout.md`](heldout_v33/REPORT_heldout.md)
- [`fullsample_v33/REPORT_fullsample.md`](fullsample_v33/REPORT_fullsample.md)
- [`v33_dev/REPORT_v33_dev.md`](v33_dev/REPORT_v33_dev.md)
- [`v33_investigation/SUMMARY.md`](v33_investigation/SUMMARY.md) and [`external/LITERATURE_REVIEW.md`](v33_investigation/external/LITERATURE_REVIEW.md)
- [`next1000/REPORT_next1000.md`](next1000/REPORT_next1000.md)
- [`main1000/REPORT_main1000.md`](main1000/REPORT_main1000.md)
- Competitor details for arXiv 2610.37734, 2605.11770, 2606.00448, 2603.00195 and 2605.00314 were read on 2026-12-01: abstracts plus, for 2610.37734, the first part of the HTML version.
