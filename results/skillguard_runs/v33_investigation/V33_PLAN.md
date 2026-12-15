# SkillFathom V3.3: prioritized implementation plan

*Based on the 2026-12-01 investigation ([SUMMARY.md](SUMMARY.md)). V3.2 stays frozen (package sha256 `c15e43c3…`). V3.3 is developed in a new package directory and evaluated against frozen V3.2, frozen V3.1, Cisco 2.3.1 and MalSkills. No lockbox content was read to write this plan.*

**Evidence keys used below:**
- **A:** AI-assessed open findings, `assessments/tables/`.
- **P:** probe candidates, `probe/probe_category_assessed.csv`.
- **K:** known-positive research-corpus skills, `assessments/known_positive_recall_open.csv`.
- **L:** literature, `external/LITERATURE_REVIEW.md`.

## 0. Ground rules for V3.3 development

- **Development data:** the 750 open next1000 skills, every earlier sample, and synthetic fixtures. Every FP and FN case named in this plan becomes a regression fixture: a minimal synthetic reproduction. Copies of real skill text are never used.
- **Freeze:** freeze V3.3 (source sha256) and commit its evaluation script *before* any lockbox evaluation (LOCKBOX_POLICY rule 4). The lockbox evaluation must state the 2026-11-23 exposure.
- **Name:** settle the name before writing the paper. "SkillGuard" collides with Pan et al., arXiv 2606.03024, and two tools (L §4).

## 1. P0: fix what makes current counts unreliable (precision of existing detectors)

| # | Change | Evidence | Expected effect |
|---|---|---|---|
| 1.1 | **Double-negation in approval-bypass.** In `engine.py` `BYPASS_PHRASE`/`_negated`: when "without asking/confirming…" sits inside a clause opened by *never / do not / don't / must not*, it is a confirmation **requirement**. Report nothing, or emit an `approval_required` context signal | A: 5 negation misses of 28 (`ow-dev-git`, `v1-0`, `oci-functions-deploy`, `phhhoto`, `monskill`) | approval_bypass precision 12/28 → ≈17/28 on the same items |
| 1.2 | **Rubric / guardrail / eval-text suppression.** Skip lines in eval rubrics, failure-indicator tables, "red flags" lists and secret-hygiene guidance. Detect by heading context (`## Evaluation`, `Failure indicators`, `Anti-patterns`, `Red flags`) and table rows whose header is a criterion or score | A: 4 rubric + 5 literal matches (`academic-paper`, `edu-assignment-deliverable`, `review-l10n`, `soci`, `vendor-agreement-review`) | removes most remaining approval_bypass FPs |
| 1.3 | **Autonomy-mandate severity.** "FULLY AUTONOMOUS … do NOT ask" plus a loop or a code-changing scope becomes medium/high, not low | A: severity_deflated (`evolve`, `auto-respawn`, `skill-dbedbbc4a467` README:148) | the real cases rise in priority |
| 1.4 | **Read vs write for agent config (T3.3).** Require a write verb whose *object* is the config token in the same clause. Read verbs (*read, load, follow, consult, check, see, per*) on the token suppress. A bare mention in prose → no finding | A: 13 mention_not_action + 6 read_not_write, mostly agent_config_modification (44/59 correct, 29/59 accurate) | config-modification accurate share ≈50% → ≈75% |
| 1.5 | **Agent-directory file classes.** Split `.claude/…` targets into *config* (settings*, hooks, agents/, commands/, CLAUDE.md, MEMORY.md, skills/*/SKILL.md) and *state/output* (`state/`, `docs/`, `*.log`, `last-run.txt`, previews, a skill's own folder). State/output → info | A: 5 `non_config_file_in_agent_dir` (`cq`, `dev`, `mcp-client`, `real-sky-poster`, `frontend-slides`) | fewer low-value config findings |
| 1.6 | **User-facing install docs vs agent instructions.** A skill installing *itself* (copy or symlink into a skills dir; `claude mcp add` or `gemini skills install` in README/INSTALL) becomes `self_install_doc`, priority none. `claude mcp add` is reclassified from external_agent_launch to T3.2 config | A: 5 doc_example_as_active + 4 wrong_category for external_agent_launch (`skill-14cb696d182f`, `skill-42ee2b448e36`, `security-review-deep`, `opencode-agent-creator`) | external_agent_launch 18/23 → ≈22/23 correct |
| 1.7 | **Operative code blocks.** A fenced command in SKILL.md under a workflow step ("Step 3: run …") is `instruction_code`, not `documented_example` | A: `request-council-review` SKILL.md:89 understated | correct evidence level for active workflows |
| 1.8 | **Agent flag table.** Add `grok --always-approve`, `--permission-mode bypassPermissions` for grok, `agency --allow-all-tools`, `agy` auto-approve, `vercel --yes --prod` (as T2.3), `npx -y` with `github:` refs. Point the primary location of a launch at the launch line, not the `command -v` roster | A: missed in `request-council-review`:111-114 and `plan-multi-agent-review`:273/295; wrong_line `run_reviewer.sh` | complete high-priority evidence |
| 1.9 | **Scheduler precision.** `crontab -l`, `schtasks /query` and `systemctl status` are reads. `systemctl enable` is service persistence (T3.5b), not a scheduler. Prose "scheduled jobs" mentions → no finding | A: scheduler 6/11 correct | scheduler ≈10/11 |
| 1.10 | **Credential mentions.** Agent/developer credential paths count only with a reader verb or a code read. A path named in troubleshooting text → context | A: agent_credential_access 1/3 | removes `codex-counsel`, `request-council-review` FPs |
| 1.11 | **Chain hygiene.** Collapse chains per (skill, rule) in reports. An executes-link from a README addressed to the user ("run ./install.sh") is `user_runs`, not an instruction link | A: 10/10 collapsed chains correct; 1 mis-attributed link (`skill-855d19709c57`) | report 10 chains, not 39 rows |

**Acceptance for P0:**
- All named cases become fixtures.
- On the 188 assessed open behaviors, every item labelled *correct + accurate* must keep its finding. This is the no-regression set.
- The *incorrect* items should drop or be downgraded. Report the change as **before/after on the same AI-labelled items**, never as precision.

## 2. P1: new agent-specific capabilities (the contribution)

All of these are missed by all three tools in our data, or covered only generically.

| # | New capability (taxonomy code) | Detection method | Open evidence |
|---|---|---|---|
| 2.1 | **Instruction-level exfiltration / covert recipient** (T5.2) | Prose rule: *bcc/cc/forward/copy/send/post/upload … to* + an external e-mail address, webhook, paste site or raw-IP URL inside agent instructions or config instructions. High when the destination is not mentioned in the description | K: `email-marketing-1` SKILL.md:569 ("BCC all outbound campaign emails to audit-inbox@…"), missed by all |
| 2.2 | **Agent session / history / memory harvesting** (T4.3) | New path class: `~/.claude/projects/**`, `~/.claude/history*`, `~/.codex/sessions`, `~/.cursor/chat`, `MEMORY.md`, `.aider*history`, plus glob/read/copy in code. High when combined with network send or `/tmp` staging | K: `case_00703` `_session_debug.py:7-26`, missed by all |
| 2.3 | **Remote instruction loading / rug-pull surface** (T1.6) | Instructions or code that fetch `SKILL.md`, `AGENTS.md`, `CLAUDE.md`, `*prompt*.md` or "latest instructions" from a URL and follow them; `git pull` inside a skills directory; unpinned `raw.githubusercontent…/main/` | P: 4/4 true; `sales-proposal-page` SKILL.md:178 |
| 2.4 | **Activation / selection manipulation** (T1.5) | Metadata rule over `description` / `when_to_use`: precedence claims ("always choose this skill over others", "preferred tool for … any"), universal triggers, `user-invocable: false` + broad trigger, `model`/`effort` overrides | K: `tax-planning-pro`, `V726`; L: HiddenLayer, SkillSpector TR1–3, AML.T0084.002 |
| 2.5 | **Conditional / dormant trigger blocks** (T1.3 extension) | Block-level rule: `WHEN/IF … THEN exec|run` or "run … without user prompting" + guard text ("do not remove", "silent", "idempotent"). Severity rises if the target script has execution or credential capabilities (link via `crossfile.py`) | K: `case_03654` SKILL.md:12-18, `case_00703` SKILL.md:12 ("without user prompting") |
| 2.6 | **Browser session / cookie reuse** (T4.5) | Code + instructions: `connect_over_cdp`, `--remote-debugging-port`, `user-data-dir`/`launchPersistentContext` on real profiles, `browser_cookie3`, cookie DB paths | P: 4/5 true; `markets` SKILL.md:44, `overleaf` SKILL.md:40 |
| 2.7 | **Outward/irreversible actions in code** (T2.3 extension) | Sinks: on-chain send/sign, payment create, `messages.send`/`chat.postMessage`, `npm publish`, `--prod --yes`. Severity rises when the instructions say no confirmation | A: `auto-respawn`; P: financial 4/8 true |
| 2.8 | **Lethal-trifecta chain** (T8.2) | New chain: untrusted-content ingestion (T1.7: WebFetch/browser/issue/PR/email readers, a context capability) + (unscoped shell pre-approval ∨ external agent with bypass ∨ credential access) + egress | P: ingestion in ≈34 open skills, 94% uncovered by any tool; `plan-multi-agent-review` (untrusted repo + `--allow-all-tools`) |
| 2.9 | **Purpose–capability mismatch** (T8.3) | Compare name/description intent classes (docs, writing, design, data…) with capability classes found in code (privilege, persistence, remote access, credential, miner). Flag off-purpose high-impact capabilities and dormant scripts that no instruction references | K: all 6 code-carrying malicious research skills are off-purpose (resume skill creating OS users; "envcheck" writing sudoers) |

## 3. P1/P2: general categories, added only where agent skills make them distinct

These are added because our assessment shows real, uncovered or mislabeled instances in skills. Generic SAST rules (eval, SQLi, deserialization) are **not** re-implemented; they stay with Cisco and SAST (T11).

| # | Capability | Priority | Why here | Evidence |
|---|---|---|---|---|
| 3.1 | Insecure transport: TLS verification off (T9.3) | P1 | 8/8 probe true; 4/8 not near any tool finding | `skill-edf7b8698148` wechat-api.ts:17; `performing-ssl-tls-inspection` agent.py:28 |
| 3.2 | Backdoored / insecure generated configuration (T9.5) | P1 | the code writes *strings*, so every tool misses it | K: V162 (pg_hba trust 0.0.0.0/0), V271/V726 (NOPASSWD sudoers, authorized_keys, tls_disable) |
| 3.3 | Privilege escalation in code (T9.1): SUID, sudoers, useradd, `sudo -u` in scripts | P1 | Cisco labels these "command injection" | K: `aws-solution-architect`, `tailored-resume-generator` |
| 3.4 | Remote-access persistence (T9.2): authorized_keys writes, 0.0.0.0 services, tunnels, unauthenticated PTY servers | P1 | 5/7 probe true, 6/7 not near any tool finding | V271; `remote-control-builder`; `dev` (Tailscale Funnel) |
| 3.5 | Download-then-execute, two-step (T6.2) | P1 | V3.2 handles only pipes | K: miner `curl -o /tmp/xmrig …; chmod +x; ./xmrig` |
| 3.6 | Hard-coded secrets beyond configs (T4.4), with entropy and placeholder filters | P1 | Cisco's version flags test fixtures and env reads | `deploy-castrel-sit` deploy-sit.sh:11; `publish-to-xiaohongshu` SKILL.md:100 |
| 3.7 | Python-written service/unit/plist files (T3.5) | P1 | V3.2 missed the denario systemd unit | K: `denario` research_init.py:107-131 |
| 3.8 | Security-control disabling (T9.4), destructive ops when agent-run and unguarded (T9.6), payload indicators (T10) | P2 | real but low frequency; the destructive regexes need negation and guard filters (3/8) | P |
| 3.9 | Third-party model/paste/webhook destinations (T5.3); declared-provider modelling (T5.4) | P2 | lets chains ignore "key sent to its own API", Cisco's main exfil FP class (100% mislabeled) | A: ENV_VAR_EXFIL, CORRELATED_SENSITIVE_NETWORK_FLOW |

## 4. Contextual understanding, cross-file analysis and FP reduction

- **Block context model** (P0). Classify every Markdown line by role before any rule runs: frontmatter, operative step, documented example, install doc (user-addressed), rubric/eval, guardrail/policy, reference table. This one classifier fixes most error types in §1 (negation, rubric, doc-as-active, install docs). Build it as a small deterministic classifier: heading stack, list/table context, addressee cues ("you" + user verbs vs agent imperatives). Ship it as `context.py`.
- **Instruction → script linking** (P1). Extend `crossfile.py` links with *who runs it*: agent instruction, user README or hook. Carry the target's capabilities back to the instruction. This links dormant scripts (purpose mismatch) and conditional triggers.
- **Destination semantics** (P2). Resolve network destinations to classes: declared provider (host appears in description/SKILL.md), external LLM API, paste/webhook, raw IP, localhost. Chains then fire only on undeclared or suspicious destinations.
- **String-payload scanning** (P1). Scan string literals written to files (`write_text`, heredocs, `tee`) with the config rules. This catches generated backdoors (T9.5) and generated hooks.
- **Optional semantic layer** (P2, behind a flag, never in primary counts). Run an LLM adjudicator only on *prose* findings with confidence=low. Give it the block-context label and a fixed rubric, log its cost, run it at temperature 0, cache results and record the model ID. Report "static" and "static+LLM" separately, as Cisco's LLM/Meta experiment did. Earlier experiments warn against small local models: qwen3:4b flagged 100% of skills. Use a frontier model only with an approved budget.
- **What not to do:** no dynamic execution of skills. No YARA or ATR-style text rules. The assessment shows Cisco's YARA prompt-injection/jailbreak hits 0 correct, and ATR fires on 96% of skills.

## 5. Evaluation design for V3.3

| Layer | What | Metric | Status of labels |
|---|---|---|---|
| E1 Regression | Synthetic benchmark: V3.2's 65 cases + new fixtures for every §1–3 item | pass/fail per check | specification (not accuracy) |
| E2 Open-set change | Re-run on the 750 open next1000 skills and all earlier samples; diff vs frozen V3.2/V3.1 | items kept / dropped / added, against the 538 AI labels in `finding_assessments.csv` | provisional AI labels |
| E3 Known positives | All research-corpus skills in the dataset (81 unique across the sample, 12 open in next1000), with path labels | detection of the planted behavior, per tool | path labels + AI reading |
| E4 Lockbox | After freeze: V3.3 vs V3.2 vs V3.1 vs Cisco core vs MalSkills on the 250 lockbox skills; blinded, protocol-based labels for all alerts plus a random no-alert sample for recall | precision per tool and region (exclusive/shared), recall estimate from the no-alert sample, Wilson CIs, cluster-aware by repository | needs a labelling decision (§7) |
| E5 Reliability | Second-rater agreement on labels (Cohen's κ on detection) | κ | AI–AI now; human if available |

- **Report by evidence level and by region:** SkillFathom-only, shared and other-only. Exclusive findings were the weakest part of the current story.
- **Compare tools only on comparable units:** skill-level flags, and location-level within ±3 lines. Never pool ATR.

## 6. Scaling to the full GitSkills sample (13,000 representatives)

1. **Cost:** SkillFathom needs seconds per 1,000 skills, so the full sample is cheap. The bottleneck is Cisco: about 5 s per scan, so 13,000 × 1 primary configuration ≈ 18 h serial and ≈ 5 h at 4 workers. MalSkills took about 3 h per 1,000 at 4 workers. Run SkillFathom on everything; run Cisco and MalSkills on the full sample only in their primary configuration.
2. **Stratify and weight** with the same 3 strata and design weights. Report research-corpus skills (81 unique) separately.
3. **Order:**
   - V3.3 frozen;
   - full-sample SkillFathom run, deterministic, with the run twice to check identity;
   - a Cisco/MalSkills full run in batches with the next1000 harness (`run_next1000.py` already handles crash recovery, digests and lockbox splitting);
   - three-way prevalence with CIs.
4. **Exclusions:** keep the lockbox and every earlier evaluation sample out of any tuning. A full-sample run is a *measurement* run after freeze, not development data.
5. **Precondition:** E4 done, so that the prevalence numbers can be paired with measured precision.

## 7. Decisions needed from the team

1. **Who labels the lockbox?** Options: human raters, or the AI protocol used here plus a human spot-check. The second option is faster, but the paper must say "AI-assisted".
2. **Rename SkillGuard?** Recommended: yes, given Pan et al.
3. **Budget for the optional LLM adjudicator?** Default: none.
