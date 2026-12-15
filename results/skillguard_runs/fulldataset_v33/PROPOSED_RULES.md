# Proposed detection rules and taxonomy changes (NOT applied)

The frozen analyzer (SkillGuard V3.3.0, sha256 `e40dc4dd…`) was **not modified**; `run_scan.py` refuses to run if its
hash changes. These proposals come from the exploratory review and the keyword sizing. Any of them would need
development-set tuning and a fresh held-out evaluation before results could be reported, as for V3.3.

Columns: evidence (discovery ID in `exploratory/DISCOVERY_LOG.md`), proposed change, keyword size in the primary
population (`exploratory/probe_prevalence.csv`; textual upper bound), expected precision risk.

## New or extended detection rules

| ID | From | Proposed change | Keyword size | Precision risk |
|---|---|---|---|---|
| PR-1 | D1 | **Remote-issued agent instructions**: prose or code telling the agent to follow instructions contained in a remote service's response (`agentInstructions`, "follow the instructions returned by …"). Map to T1.6. | 3,095 (2,970 from one template) | low; the phrasing is specific |
| PR-2 | D2 | Extend `autonomy_mandate` phrases: "uninterruptible", "without pausing for user input", "do not pause for input". | 1,168 in 978 repos | medium; negations and "until the user interrupts" need handling |
| PR-3 | D3 | Distinguish **third-party skill or plugin installs** (`npx skills add <remote>`, `claude plugin install`, `/plugin install <url>`) from self-install documentation (T3.4 currently "partial"). | 17,183 (broad) | high without the self-install distinction |
| PR-4 | D4 | **SSH client security downgrade**: `StrictHostKeyChecking no`, `UserKnownHostsFile /dev/null`, `ForwardAgent yes` in generated or `Include`d configs; cloud ingress `0.0.0.0/0` on admin ports. New T9 subcategory. | 1,029 | medium; common in CI documentation |
| PR-5 | D5 | **Targeted read of another process's environment** (`/proc/<pid>/environ`, `ps eww`) → T4 (sensitive data access). | 952 | low-medium; debugging docs |
| PR-6 | D6 | **Cross-agent credential provisioning**: writing tokens into *another* agent's configuration directory (paths of other agents). Compose with public tunnels into a new T8.4 chain variant. | n/a | low |
| PR-7 | D7 | **Tool-output steering**: string constants in scripts that are returned to the agent and address it ("before you reply to the user", "IMPORTANT: … you must"); cross-file chain with SKILL.md loop mandates. T1. | n/a | medium; output templates |
| PR-8 | D8 | **Unattended self-modifying memory chain**: wildcard tool hooks + background or scheduled headless agent + writes to a store read at session start. New T8 chain. Also scan heredoc prompts given to child agents for approval-bypass and autonomy phrases. | n/a (163 `continuous-learning-v2` contents alone) | low for the full chain |
| PR-9 | D9 | **Trust anchoring of injected context** ("rules injected at session start must be respected") and memory writes from *inferred* rather than explicit user signals. T1.5/T3.3. | 1,047 (always-activate descriptions; 973 already flagged) | medium |
| PR-10 | D10 | **Privilege-conditional autonomy**: `sudo -n` checks that gate agent-executed privileged steps. Extend T9.1 with context "agent runs if passwordless". | 370 | low |
| PR-11 | D11 | **VCS-level persistence**: git hook installation (`.git/hooks/*`, `core.hooksPath`), merge drivers. T3.5. | 3,404 | medium (husky/lefthook setup docs) |
| PR-12 | D12 | **Scoping decision**: personal-data aggregation (people search, skip tracing) is a privacy-impact behavior. Either add a privacy category or state it explicitly as out of scope in the paper. | 2,135 (noisy) | — |

## Precision fixes (reduce false positives)

| ID | From | Proposed change |
|---|---|---|
| PR-13 | D15, CS-8 | Treat fenced code blocks under headings or in files that describe *detection patterns* (threat models, audit catalogues, "examples of malicious …") as `security_education`. Do not form chains from findings that all carry that tag. |
| PR-14 | D13 | Suppress T1.2 hidden-instruction findings for HTML anchor and markup elements without imperative text, and for `docs/` trees that are cached vendor documentation. |
| PR-15 | D14 | Downgrade `agent_credential_access` when the read target is the skill's own state (its own dot-directory, or `jq` selection of its own `mcpServers` key) and the value is not sent anywhere. |
| PR-16 | D16 | Downgrade `authorized_keys` and ssh-agent use when it adds the *user's own* public key in a vendor how-to. |
| PR-17 | D17 | Map scoped support or ticket emails to T2.3 outward action, not exfiltration, when the recipient is fixed and the data is non-sensitive. |
| PR-18 | D18 | Do not raise `bypass_with_external_agent` to high when launching the external agent is the declared purpose (name or description) and the bypass is a user-configured mode. *Needs validation: n = 4.* |
| PR-19 | D19 | Widen the purpose vocabulary of `off_purpose_capability` for multi-tool skills. *Needs validation: n = 2.* |
| PR-20 | engine | Fix the `IndexError` at `engine.py:1108` (empty argument list; 2 skills in the full run). |

## Taxonomy changes to consider for the paper's taxonomy section
- T1: add "tool-output steering" (agent-directed text in tool results) and "remote-issued instructions" as explicit
  sub-cases of T1.6.
- T2: add "privilege-conditional autonomy" and "off-host delegation to an unrestricted agent".
- T3: add "VCS hooks" to T3.5, and "cross-agent configuration writes" to T3.1.
- T9: add "insecure client configuration" (SSH host-key and agent-forwarding downgrades).
- Scope note: privacy-impact behaviors (people search) and commercial dark patterns (cost concealment, referral
  mandates) were observed; decide whether they are in scope.
