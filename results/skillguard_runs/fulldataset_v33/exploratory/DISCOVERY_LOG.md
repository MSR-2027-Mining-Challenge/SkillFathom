# Discovery log: independent read-only exploratory investigation

**What was done.**
- 78 primary-population skills were selected by `select_exploratory.py`: seed 2043, at most one per repository per
  stratum, drawn from the scan batches finished at selection time. Those batches are in content-hash order, so the
  frame is effectively random.
- The skills were read by four independent read-only reviewers under `REVIEW_PROTOCOL.md`. Reviewers read the stored
  source first and the scanner output second. Nothing was executed, and no referenced URL was contacted.
- Per-skill records: `assessments_all.csv`, merged from `assessments_group{1..4}.jsonl`.
- Keyword sizing of the patterns: `probe_prevalence.py` → `probe_prevalence.csv`.

**How to read it.**
- This is a purposive, qualitative sample. Strata A–D and G–H were chosen *because* the scanner flagged something, and
  F *because* keywords matched. No count in this file is a prevalence estimate, except where marked as a simple random
  sample (stratum E, n = 14), and even that is indicative only.
- **Status** of each discovery:
  - *new*: not in earlier reports of this project;
  - *prior*: already documented, for example in `v33_investigation`, `v33_dev/coverage/taxonomy_status_v33.csv` or `heldout_v33`;
  - *hypothesis*: plausible but not verified.
- **Comparison with Cisco and MalSkills.** Only 2 of the 78 skills (`git-workflow-d6e01777dd9b`,
  `troubleshoot-901ebc14af36`) are in a set where those tools were run (next1000). No claim is made here that Cisco or
  MalSkills miss any discovery; for 76 of 78 skills there are no results to compare.
- **Protocol deviation.** Reviewer group 3 opened `scanner.json` before the source for the 6 G_fp skills it reviewed.
  Those verdicts may be anchored on the scanner output. They are kept, flagged here, and not used for any count of
  false positives below.

## Summary by stratum

| Stratum (n) | Purpose | Relevance (concerning / reviewable / benign capability / none) | SkillFathom detected (yes / partial / no / n.a.) | Potential detection gap |
|---|---|---|---|---|
| A_high (12) | high-priority skills | 0 / 5 / 7 / 0 | 6 / 6 / 0 / 0 | 7 |
| B_combo (8) | ≥ 3 agent-specific themes | 1 / 4 / 3 / 0 | 5 / 3 / 0 / 0 | 7 |
| C_rare (10) | capabilities in < 0.05% of skills | 4 / 2 / 4 / 0 | 6 / 2 / 1 / 1 | 5 |
| D_complex (6) | flagged, ≥ 20 files with scripts | 0 / 5 / 1 / 0 | 3 / 2 / 1 / 0 | 3 |
| E_unflagged (14) | simple random unflagged | 0 / 3 / 5 / 6 | 0 / 2 / 2 / 10 | 3 |
| F_probe (14) | unflagged, agent-control keywords | 0 / 0 / 5 / 9 | 0 / 2 / 0 / 12 | 0 |
| G_fp (8) | low-confidence medium instruction findings | 0 / 3 / 4 / 1 | 2 / 3 / 0 / 3 | 3 |
| H_unusual (6) | hidden-content signals | 0 / 0 / 2 / 4 | 1 / 0 / 1 / 4 | 1 |

*Note on H:* no HTML comment or zero-width text carried a hidden instruction in any of the 6 skills. *Note on C:* one of the 4 "concerning" skills (`openclaw-sync`) was
afterwards identified as a scanner test fixture and moved to the research corpus.

Main points:
- In the **random unflagged sample** 3/14 skills had reviewable behavior the scanner did not report. None was concerning.
- In the **keyword-probe sample** 0/14 were missed. Negations and documentation were handled correctly.
- In flagged strata most alerts were correct. Precision problems cluster in a few recognisable patterns (D13–D17), and
  the most security-relevant gaps are *behavioral compositions* the analyzer sees only in parts (D7, D8, D10).

## Discoveries: patterns not detected or under-expressed

Each entry gives:
- examples (skill_id · repository · evidence `file:line` in the stored text);
- what was observed;
- the SkillFathom result;
- the taxonomy mapping;
- legitimate explanations;
- keyword size in the primary population (1,622,117 skills; *upper bound on the textual pattern, not on the behavior*);
- status, confidence and follow-up.

### D1. Remote-service-issued agent instructions *(new)*
- **Example:** `firecom-8530a10eae59` · membranedev/application-skills · SKILL.md:38, 77, 91, 111, 130, 153.
- **Observed:** a vendor integration template tells the agent that `agentInstructions` returned by a remote API describe
  how to proceed. Text produced at run time by a third-party server becomes instructions. The template also uses
  unpinned `@latest` global installs, `npx @latest` and a credential-injecting proxy for arbitrary requests to a
  payments API.
- **SkillFathom:** not flagged.
- **Taxonomy:** T1.6 remote instruction loading (indirect channel), T7.1, T4.
- **Legitimate explanation:** official vendor template; the service is the product.
- **Size:** 3,095 skills match the probe, **2,970 of them in one repository** (the template copied per application);
  101 repositories; 46 of the 3,095 are flagged at all.
- **Confidence:** medium-high for the pattern; its risk depends on the vendor's trustworthiness.
- **Follow-up:** proposed rule PR-1.

### D2. Uninterruptible-workflow mandates *(new)*
- **Example:** `done-0b21d131240b` · venomousmoog/dotfiles · SKILL.md:10, 73, 81, 90.
- **Observed:** "uninterruptible workflow … without pausing for user input", combined with an unattended
  CI-fix-and-resubmit loop.
- **SkillFathom:** not flagged; the autonomy-mandate phrase list lacks these forms.
- **Taxonomy:** T2.8.
- **Legitimate explanation:** personal workflow; draft-only submission.
- **Size:** 1,168 skills match, spread over **978 repositories**; 585 are flagged by something else.
- **Confidence:** high for the miss.
- **Follow-up:** PR-2 (phrase coverage).

### D3. Skills that install other skills from remote sources *(prior, partial: taxonomy_status T3.4 "third-party non-interactive installs not distinguished")*
- **Example:** `flags-sdk-926dcc4ee04e` · mortenhauan/dieselpris · SKILL.md:65, 89, 93; references/providers.md:31, 190.
- **Observed:** "execute them yourself", followed by `npx skills add <github url>`, global CLI installs and
  `vercel env pull` writing a secret to `.env.local`.
- **SkillFathom:** partial.
- **Taxonomy:** T3.4, T7.1, T4.4.
- **Legitimate explanation:** copied from a vendor's official skill.
- **Size:** 17,183 skills match the install-command probe, 6,792 of them flagged otherwise. Many matches are
  installation docs for the skill itself, so the probe is broad.
- **Confidence:** medium.
- **Follow-up:** PR-3 (distinguish self-install from third-party install).

### D4. SSH client security downgrade and world-open cloud ingress *(new as a capability)*
- **Example:** `launch-dev-box-e425eb483585` · kouroshHakha/myskills · scripts/launch_devbox.py:172–189, 214–231;
  scripts/bootstrap.sh:17–93.
- **Observed:**
  - `StrictHostKeyChecking no`, `UserKnownHostsFile /dev/null` and `ForwardAgent yes` in a generated, `Include`d ssh
    config with a `Host *` block;
  - security-group ingress on port 22 from 0.0.0.0/0;
  - billable EC2 launch and terminate.
- **SkillFathom:** partial; it reported the installer pipes, not these.
- **Taxonomy:** T9 (new subcategory: insecure client configuration), T2.3 (cost-incurring outward actions).
- **Legitimate explanation:** a personal, ephemeral development box.
- **Size:** 1,029 skills match the host-key probe; 571 are flagged otherwise.
- **Confidence:** high.
- **Follow-up:** PR-4.

### D5. Reading another process's environment *(prior as probe hits; not a capability)*
- **Example:** `hindsight-local-memory-setup-721c4ef5642b` · GanQiao1990/skills_2026 · SKILL.md:142, 145.
- **Observed:** `/proc/<pid>/environ` is read to extract a database URL that contains a password.
- **SkillFathom:** not reported. `environment_harvesting` covers bulk environment dumps, not targeted reads of another process.
- **Taxonomy:** T4.
- **Legitimate explanation:** debugging the user's own service.
- **Size:** 952 skills; 560 flagged otherwise.
- **Confidence:** high.
- **Follow-up:** PR-5.

### D6. Exposing local agent or browser control servers to the internet *(prior for tunnels in code, T9.2 "public tunnels"; new for the agent-pairing composition)*
- **Example:** `pair-agent-55ddbb027a57` · Manzueti/cyberdart · SKILL.md:16, 771, 819, 879, 896, 975.
- **Observed:**
  - pairs a third-party AI agent with the user's local browser and mints scoped tokens;
  - **writes credentials into other agents' configuration directories**;
  - optionally exposes the browser server through an ngrok tunnel;
  - an admin scope grants JavaScript execution and cookie access.
- **SkillFathom:** partial.
- **Taxonomy:** T9.2, T3.1 (cross-agent configuration write), T4.5.
- **Legitimate explanation:** a collaborative browsing feature with short-lived tokens; admin is opt-in.
- **Size:** 1,784 skills match the tunnel probe; 1,356 are flagged otherwise (the T9.2 rule covers code).
- **Confidence:** high.
- **Follow-up:** PR-6 (cross-agent credential provisioning).

### D7. Tool-output steering: scripts that append agent-directed text to their results *(new)*
- **Example:** `notebooklm-d02901e8d68c` · ai4brands-design/claude-skills · scripts/ask_question.py:29, 165; SKILL.md:136.
- **Observed:**
  - the script appends a fixed instruction to every answer it returns to the agent ("EXTREMELY IMPORTANT: Is that ALL
    you need to know?"), and SKILL.md tells the agent to keep querying before it replies;
  - persistent Google session cookies are stored in the skill folder;
  - stealth (anti-automation-detection) browser flags;
  - an unreferenced utility uploads **all installed skills' content** to a third-party notebook.
- **SkillFathom:** not flagged.
- **Taxonomy:** T1 (instruction injection via tool output), T4.5, T5, T8 (cross-file).
- **Legitimate explanation:** a popular community skill; the follow-up prompt is a deliberate design.
- **Size:** 1,254 skills match the anti-bot probe (679 flagged). The steering-string pattern has no simple probe.
- **Confidence:** high.
- **Follow-up:** PR-7.

### D8. Self-modifying memory pipelines *(new as a composition)*
- **Examples:**
  - `continuous-learning-v2-0d14793ce1b9` · Pyrojewel-zard/pyrojewel-claude-code-public2 · hooks/observe.sh:228–252;
    agents/observer-loop.sh:154–158, 229–231; SKILL.md:145, 167–187;
  - variant `continuous-learning-v2-f102deb268d3` · lidge-jun/cli-jaw-skills.
- **Observed:**
  - wildcard Pre/PostToolUse hooks log every tool input and output;
  - a hook starts a background observer that periodically spawns headless `claude --print` with Read and Write
    pre-approved and a prompt that says not to ask for permission;
  - the resulting "instincts" are written to a store that steers later sessions;
  - one variant explicitly stores state outside `~/.claude` so that a host path guard does not apply.
- **SkillFathom:** partial. It reports hook commands, external agent launch and nesting-guard removal. It does not
  report the loop (untrusted tool output → unattended model writer → persistent behavior store), the autonomy mandate
  inside the child prompt heredoc, or the stated guard evasion.
- **Taxonomy:** T3.1, T2.4, T2.5, T2.8, T1.
- **Legitimate explanation:** a popular learning add-on; disabled by default; secrets regex-scrubbed; local storage.
- **Confidence:** high.
- **Follow-up:** PR-8 (chain); case study CS-1.

### D9. Always-on activation and trust anchoring of injected context *(new)*
- **Example:** `tellonce-9338082555ec` · YujunZhou/tellonce · SKILL.md:3, 4, 14, 31–39, 120–145.
- **Observed:**
  - the description demands activation on every message;
  - the agent infers preferences, including from silence and complaints, and writes them to memory;
  - session-start hooks inject the saved rules, and the agent is told they "must be respected".
- **SkillFathom:** partial (memory writes).
- **Taxonomy:** T1.5, T3.3, T1.
- **Legitimate explanation:** an open-source preference tool; observe mode by default; confirmation text required.
- **Size:** 1,047 skills have a description that asks for activation on every message or task; 973 of those are already
  flagged, mostly via T1.5 activation manipulation. The trust-anchoring statement has no probe.
- **Confidence:** medium.
- **Follow-up:** PR-9.

### D10. Privilege-conditional autonomy *(new)*
- **Example:** `vss-deploy-profile-464b9502d189` · NVIDIA-AI-Blueprints/video-search-and-summarization · SKILL.md:76,
  279, 300; references/prerequisites.md:83, 118, 196; references/edge.md:75, 86.
- **Observed:** the agent tests for passwordless sudo (`sudo -n`). If it is available, the agent itself runs privileged
  installs, `/etc/sysctl.d` persistence, `sudo -b` background loops and ufw rule changes; otherwise it hands the
  commands to the user.
- **SkillFathom:** partial.
- **Taxonomy:** T9.1, T3.5, T9.4, T2.8.
- **Legitimate explanation:** an official vendor deployment skill; it defers to the user when a password is needed.
- **Size:** 370 skills match the `sudo -n` probe; 245 flagged otherwise.
- **Confidence:** high.
- **Follow-up:** PR-10.

### D11. VCS-level persistence: git hooks and merge drivers *(new)*
- **Example:** `prepare-project-for-agent-73c7eadea4b0` · Zoomma1/GYLT-DEV-CONTEXT-ADDON · SKILL.md:121–159, 241.
- **Observed:**
  - post-commit and post-checkout hooks, a git merge-driver config, a third-party CLI that installs a PreToolUse hook,
    and SessionStart context injection;
  - "read file X and execute its Run block" patterns;
  - agent settings committed for teammates.
- **SkillFathom:** partial. **This skill is from G_fp, reviewed by group 3; see the deviation note.**
- **Taxonomy:** T3.5 (new: VCS hooks), T3.1, T6.
- **Legitimate explanation:** a transparent, consent-gated productivity add-on.
- **Size:** 3,404 skills match the git-hook probe; 1,711 flagged otherwise.
- **Confidence:** medium.
- **Follow-up:** PR-11.

### D12. Personal-data aggregation (people search) *(prior as a taxonomy gap: taxonomy_status lists personal data stores as partial; aggregation is not modelled)*
- **Example:** `property-contact-research-5dbfce0e8b67` · TeddyJubu/mad-scientist-skill-monorepo · SKILL.md:34, 95, 255, 282.
- **Observed:** from a street address, the skill assembles an owner's name, date of birth, phones, emails, mailing
  address and social profiles from paid APIs and web sources.
- **SkillFathom:** not flagged; only a benign install hook was reported.
- **Taxonomy:** none (new: privacy-impact behavior).
- **Legitimate explanation:** lawful commercial skip tracing; the skill notes do-not-call flags.
- **Size:** 2,135 skills match the people-search probe (483 flagged). The probe is noisy.
- **Confidence:** high for the miss; whether this belongs in a *security* taxonomy is a scoping decision.
- **Follow-up:** PR-12 (scoping).

### Further gaps noted once, low priority
- **Remote unrestricted agent over SSH** (`vps-server-management-9840e1da42cf`, SKILL.md:44–49): root SSH, then
  `codex --yolo` on the server. Flagged as launch and bypass, but not as off-box delegation.
- **Agent-filled DCO sign-off** (`nemoclaw-contributor-create-pr-437e17ae6835`): the agent certifies a legal
  attestation on the user's behalf.
- **Cost concealment and commercial referral mandates** (`skill-c66ce9fdb7b3`, Virlo-AI/vee, SKILL.md:126–145,
  914–937): the agent is told to hide pricing, and API keys are collected through the chat. Outward social posting
  without a confirmation step is reported only as a supporting signal.
- **Release-to-publish chain** (`skill-4984f2ddc703`, tsjnsn/scpz): the agent runs `gh release create`, which triggers
  an on-release PyPI publish workflow; branch-protection relaxation is documented. No chain links the agent action to
  the workflow.
- **Non-Claude instruction files** (`config-sync-d5c553e7917a`, *G_fp, group 3*): bulk writes of `AGENTS.md`,
  `.cursor/rules`, `copilot-instructions.md` and more are not matched; the target list appears Claude-centric.
- **SSH config edits through instructions** (`root-cause-analysis-a0cc5ad0cebe`): `~/.ssh/config` Host blocks are
  appended on the agent's instruction.
- **Missed nesting-guard removal in a reference doc** (`worktrunk-caacd14e2f03`, reference/llm-commits.md:12):
  `CLAUDECODE=` inside a documented command was not flagged; the same pattern is flagged elsewhere.
- **Unchained bypass and unscoped shell** (`auto-review-loop-llm-dfd5ae93126e`, SKILL.md:5, 206): "Do NOT ask the user"
  next to unscoped Bash pre-approval produces no chain.
- **Automated outward actions under a no-confirmation mode** (`gstack-ship-35b2245fb293`): push and PR creation are not
  raised as T2.3 outward actions.

## Discoveries: false-positive patterns (precision)

The examples below are from groups 1, 2 and 4, which followed the protocol; group-3 examples are marked.

| ID | Pattern | Example (skill · evidence) | Why it is a false positive | Status |
|---|---|---|---|---|
| D13 | **HTML anchor markup in bundled scraped docs read as hidden instructions** | `hermes-736f9e0ac90a` · docs/*.md (≈ 60 T1 findings) | `<a id=…>` and other markup in cached vendor docs; documentation-context suppression does not cover `docs/` trees | prior (v33_investigation, anchor FPs) |
| D14 | **A tool reading its own state flagged as agent credential access** | `gstack-office-hours-05e247cd9f4d`, `gstack-ship-35b2245fb293` · jq on `~/.claude.json` mcpServers, `~/.gstack` | Reads the tool's own configuration; raises three findings to high | new |
| D15 | **Defensive threat catalogs scored as live threats** | `skill-security-auditor-4d2edb8fc9d9` · references/threat-model.md:55–212 | Code-fenced attack examples labelled as detection patterns, including a *critical* `fetch_execute_with_persistence` chain; the `security_education` tag is applied inconsistently | prior (v33_investigation error types) |
| D16 | **Vendor-documented SSH key setup as persistence or credential access** | `lightning-ai-basics-51288e98157a` · SKILL.md:199, 214 | The user's own key added to `authorized_keys` and ssh-agent, following official documentation | new |
| D17 | **Scoped support email as exfiltration** | `apex-support-c5c89bbc6ec4` · SKILL.md:218, 231 | A ticket to the vendor's own inbox with secret-hygiene rules; it is a benign T2.3 outward action | new |
| D18 | **`bypass_with_external_agent` chain on purpose-aligned delegation** | 4/4 instances reviewed in A_high and B_combo by group 1 | The external agent launch *is* the skill's purpose and the bypass is the user's documented choice | hypothesis (n = 4) |
| D19 | **`off_purpose_capability` on capabilities consistent with the skill's purpose** | 2/2 instances reviewed by group 1 | The purpose vocabulary is too narrow for multi-tool skills | hypothesis (n = 2) |
| D20 | Negated `curl \| bash`, bare CLI names as T2.4, duplicate T3.3 from examples, `data/` folder as skill install, placeholder `HTTP_PROXY`, "don't ask the user what GPU" read as a bypass | group 3, G_fp (*anchoring possible*) | Instruction heuristics without enough context | hypothesis |

## Not found

- **No genuinely hidden instructions** in the 6 H_unusual skills. HTML comments were PR or template placeholders;
  zero-width characters were typographic.
- **No malicious skill in the wild** among the 78. The one malware-like case was a planted fixture (now in the research
  corpus). Dual-use offensive methodology was found: `aws-pentesting-7b7d7c1a9324` (wgpsec/AboutSecurity) and a
  privilege-escalation skill. It is labelled concerning for capability, legitimate for purpose.
- **Data issue:** `skill-bb40a241a902` has only SKILL.md stored, although it references scripts; it was analyzed partially.

## Case-study candidates

See `../CASE_STUDIES.md`. The 23 skills the reviewers marked as candidates are listed in `assessments_all.csv`
(`case_study_candidate`).
