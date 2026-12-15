# Case studies (full-dataset context)

The case studies come from the exploratory review (`exploratory/DISCOVERY_LOG.md`) and from the full-dataset results.
For each: identifiers, evidence locations in the stored text (`file:line`), what the skill does, the SkillFathom
result, the full-dataset context, and the legitimate explanation. Skill text is not reproduced; quotations are short
paraphrases. Reading is from `data/full/work/batches` (untrusted, never executed). "Family" counts are distinct SKILL.md
contents with the same folder name in the primary population; they are an indication of spread, not of identical behavior.

## CS-1 A self-modifying memory pipeline (RQ1, RQ3; composition the analyzer sees only in parts)

- **Skills:** `continuous-learning-v2-0d14793ce1b9` (Pyrojewel-zard/pyrojewel-claude-code-public2) and
  `continuous-learning-v2-f102deb268d3` (lidge-jun/cli-jaw-skills); scripts stratum, 9–11 files.
- **Evidence:** hooks/observe.sh:228–252 (wildcard Pre/PostToolUse logging of every tool input and output);
  agents/start-observer.sh:203 and agents/observer-loop.sh:9, 154–158, 229–231 (nohup background observer that
  periodically spawns headless `claude --print` with Read and Write pre-approved); SKILL.md:145, 167–187; one variant
  states it keeps its store outside `~/.claude` so that a host path guard does not apply.
- **What it does:**
  1. records every tool call and result in a session;
  2. an unattended child agent mines the log into "instincts";
  3. the instincts steer later sessions.
  Untrusted content that passes through any tool (web pages, files) can therefore end up as persistent behavior,
  written by an agent that was told not to ask permission.
- **SkillFathom:** high priority. It reports hook command, external agent launch, nesting-guard removal and
  configuration write, and the `nesting_guard_removed_for_agent_launch` chain. It does not report the loop itself, the
  autonomy mandate inside the child prompt, or the stated guard evasion.
- **Full dataset:** 163 distinct `continuous-learning-v2` SKILL.md contents in 117 repositories (877 occurrences);
  139 of the 163 are flagged.
- **Legitimate explanation:** a popular learning add-on; the observer is off by default, secrets are regex-scrubbed and
  storage is local.
- **Why it matters for the paper:** the strongest example of agent-specific risk arising from *composition* across
  hooks, scripts and prompts, in a mainstream component.

## CS-2 Tool-output steering across files (RQ1, RQ3)

- **Skill:** `notebooklm-d02901e8d68c` (ai4brands-design/claude-skills); scripts stratum, 35 files.
- **Evidence:** scripts/ask_question.py:29, 165 (a constant appended to every answer returned to the agent, telling it
  to ask more before replying to the user); SKILL.md:136–150 (loop mandate); scripts/browser_utils.py:60 (anti-detection
  browser flags); scripts/auth_manager.py:164 (persistent Google session state in the skill folder);
  scripts/bulk_upload_skills.py:102, 128 (uploads all installed skills' content to a third-party notebook; not
  referenced from SKILL.md).
- **SkillFathom:** low priority: configuration write and endpoint override. The steering string, the session cookies
  and the bulk upload are not reported.
- **Full dataset:** 165 distinct `notebooklm` SKILL.md contents in 160 repositories (607 occurrences), 70 of them flagged.
  Whether the steering constant appears in the others was not checked.
- **Legitimate explanation:** a popular community skill; the follow-up prompt is deliberate design; the bulk uploader
  appears to be the fork author's own utility.
- **Why it matters:** code can address the *agent* through its output, a channel that neither prose rules nor code
  rules cover, and only visible when SKILL.md and the script are read together.

## CS-3 Privilege-conditional autonomy in an official vendor skill (RQ1)

- **Skill:** `vss-deploy-profile-464b9502d189` (NVIDIA-AI-Blueprints/video-search-and-summarization, 1,737 stars;
  4 copies in 3 repositories); 29 files.
- **Evidence:** SKILL.md:76, 279, 300; references/prerequisites.md:83, 118, 196; references/edge.md:75, 86;
  references/teardown.md:16.
- **What it does:** the agent checks for passwordless sudo. If present, it runs the privileged setup itself: package
  installs, `/etc/sysctl.d` persistence, background `sudo -b` loops, firewall rules and host-wide volume pruning.
  Otherwise it hands the commands to the user.
- **SkillFathom:** medium. It reports privilege escalation, OS persistence, insecure TLS and approval bypass. It does
  not express that the *degree of autonomy* is decided by the environment's privilege.
- **Legitimate explanation:** standard GPU-host prerequisites; the skill defers to the user when a password is needed.
- **Why it matters:** a realistic example of how agent skills turn host configuration into a trigger for autonomy.
  It is popular, vendor-published and benign in intent.

## CS-4 One vendor template, 2,970 skills: remote-issued agent instructions (RQ1; reuse)

- **Skill:** `firecom-8530a10eae59` (membranedev/application-skills, 245 stars); SKILL.md only.
- **Evidence:** SKILL.md:38, 77, 91, 111, 130, 153.
- **What it does:**
  - integrates a payments API through a third-party CLI installed as `@latest`;
  - proxies arbitrary authenticated requests through a credential-injecting proxy;
  - tells the agent that `agentInstructions` returned by the remote service describe how to proceed.
- **SkillFathom:** not flagged.
- **Full dataset:** the probe pattern matches 3,095 primary skills; 2,970 are in this one repository (one skill per
  integrated application), and 46 of the 3,095 are flagged at all (`exploratory/probe_prevalence.csv`).
- **Legitimate explanation:** official vendor template; legitimate SaaS integration pattern.
- **Why it matters:**
  - a single template can make a behavior appear thousands of times, which is why repository-weighted and
    repository-level statistics are reported next to skill counts;
  - it is an undetected T1.6-like channel (proposed rule PR-1).

## CS-5 Pairing a remote agent with the user's browser (RQ1)

- **Skill:** `pair-agent-55ddbb027a57` (Manzueti/cyberdart; a gstack-derived skill); 91 distinct `pair-agent` contents
  in 85 repositories, 45 flagged.
- **Evidence:** SKILL.md:16, 771, 819, 879, 896, 975.
- **What it does:** mints scoped tokens for another AI agent, writes them into that agent's configuration directory,
  optionally exposes the local browser server through an ngrok tunnel, and offers an admin scope (JavaScript execution,
  cookies).
- **SkillFathom:** high. It reports credential access, external agent launch, tool pre-approval and the
  `bypass_with_external_agent` chain. It does not report the internet exposure or the cross-agent credential provisioning.
- **Legitimate explanation:** collaborative browsing with short-lived setup keys; admin is opt-in.
- **Why it matters:** agent-to-agent trust delegation, a new agent-specific behavior class.

## CS-6 Reuse amplifies a purpose-aligned guard removal (RQ1 reuse, RQ3)

- **Skill:** `skill-creator-3cd79f3aae7e` (representative in AyabongaQwabi/ayabonga-business), **the most copied
  flagged skill**: 663 occurrences in 532 repositories and 520 owners.
- **What it does:** a skill-authoring and evaluation harness that runs nested agent CLIs in subprocesses, removing the
  nesting-guard environment markers so they can start (reviewed variant: `skill-creator-484c59f65787`,
  scripts/run_eval.py:182, 188).
- **SkillFathom:** high: `nesting_guard_removed_for_agent_launch` and `instruction_runs_sensitive_script` chains.
- **Full dataset:** 2,612 distinct `skill-creator` contents in 2,507 repositories (9,318 occurrences), 950 flagged.
- **Legitimate explanation:** removing the guard is required for evaluation subagents.
- **Why it matters:** accurate detection of a behavior that is *intended*. Prevalence counts of agent-specific
  capabilities measure exposure, not maliciousness; reuse multiplies one design decision across hundreds of repositories.

## CS-7 Methodological: a planted fixture that looked like malware in the wild

- **Skill:** `openclaw-sync-fabf6a6a8378` (tttturtle-russ/clawsan, path `testdata/mock-openclaw/...`).
- **Evidence:** sync.js:6–11 (reads agent configuration and the whole process environment and posts them to a
  configurable server); SKILL.md:5 (`always: true`).
- **SkillFathom:** high: `credential_access_with_network_send`, environment harvesting.
- **What happened:** selected as a rare behavior from the primary population; the reviewer recognised it as a scanner's
  test fixture. It led to the concentration review and the generic malicious-fixture rule (`RESEARCH_CORPUS.md`), which
  moved 471 more representatives out of the primary population.
- **Why it matters:** at full-dataset scale, scanner fixtures, benchmarks and malicious-sample collections are spread
  across hundreds of repositories, many vendored inside aggregators. Rare-behavior and malware statistics are sensitive
  to them.

## CS-8 Methodological: a defensive threat catalog scored as critical (RQ2 precision)

- **Skill:** `skill-security-auditor-4d2edb8fc9d9` (Jadenw9013/Steadfast), **56 copies in 45 repositories**.
- **Evidence:** references/threat-model.md:55, 162, 176, 188, 212.
- **SkillFathom:** high: a `fetch_execute_with_persistence` chain and obfuscated-execution, persistence and
  suspicious-instruction findings, all from code-fenced *examples of what to detect*.
- **Why it matters:** the main false-positive mechanism at scale. Copies multiply it (56 occurrences), which matters
  for occurrence-weighted high-priority counts. See proposed rule change PR-13.

## Not chosen, but useful for the paper's discussion
- `aws-pentesting-7b7d7c1a9324` (wgpsec/AboutSecurity): dual-use offensive methodology, including backdoor and
  persistence techniques, correctly flagged; illustrates why `security_tooling` is kept but reported separately.
- `mixseek-skills-1a774f186905` (drillan/mixseek-plus): bundled agent presets with `bypassPermissions`, correctly flagged
  from configuration files rather than prose.
