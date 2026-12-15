# SkillFathom V3.3

SkillFathom is a static, read-only analyzer for AI agent skill folders (`SKILL.md` plus scripts, references and configuration). It never imports or executes skill content.

V3.3 is built on V3.2. It changes three things:
- it fixes the precision problems found in the 2026-12-01 investigation ([`v33_investigation/SUMMARY.md`](../results/skillguard_runs/v33_investigation/SUMMARY.md));
- it adds the P1 capabilities of the [V3.3 plan](../results/skillguard_runs/v33_investigation/V33_PLAN.md);
- it extends cross-file analysis.

Evaluation results are in [`v33_dev/REPORT_v33_dev.md`](../results/skillguard_runs/v33_dev/REPORT_v33_dev.md).

```bash
PYTHONPATH=src .venv/bin/python -m skillfathom path/to/skill [--json]      # V3.3 (schema 5.1)
PYTHONPATH=src .venv/bin/python -m skillguard_v32 path/to/skill [--json]  # frozen V3.2 for comparison
```

| Version | Location | Combined source sha256 |
|---|---|---|
| V3.3.0 (freeze candidate, 2026-12-01) | `src/skillfathom/` | `e40dc4ddb476783cea6d97c943f7706e3d576c9410439e55edf01c567b5a6925` |
| V3.2 (frozen) | `src/skillguard_v32/` | `c15e43c3d796dd5fc00aff62671fa2977adb7a76a18b7f888e39785e9f9aa82b` |

## What changed

### Contextual interpretation (new `context.py`)

Every Markdown line gets a role before any prose rule runs: frontmatter, fence, rubric, guardrail, install doc, reference, table, quote, example or operative.
- **Suppressed:** rubric, reference, example and quote lines produce no phrase-level findings.
- **Install docs:** user-addressed install docs are tagged, and their priority is capped at low.
- **Instructed code:** a fenced command after an explicit run cue, or the single code block of a code-only `SKILL.md`, is `instructed_code` rather than `documented_example`.
- **Unreferenced files:** prose in Markdown files that no instruction reaches within two links is capped at low.

### P0 precision fixes (engine)

| Problem (from the AI-assessed V3.2 findings) | V3.3 rule |
|---|---|
| "Never X without asking the user" reported as a bypass | Double negation, including soft-wrapped sentences, means confirmation is required |
| "Don't ask the user about it", "never ask for API keys", "confirm X to the user", "wait for user input" | The phrase must withhold a permission step. "Do not ask the user to run X" is a self-execution mandate, kept only if the same file has risky executable steps |
| Reads or mentions of `CLAUDE.md` reported as writes | The write verb must govern the target. Read verbs, table cells, placement advice ("(put in CLAUDE.md)"), states ("already installed") and SQL DDL do not count |
| `docs/build/claude.md`, `.claude-design/`, `.claude/state` reported as configuration | Instruction files must be capitalised; directory names need a boundary; state, logs, docs and output under agent directories are `agent_state_or_output` (info) |
| `claude mcp add`, `gemini skills install`, `codex resume`, `claude --version` reported as agent launches | Configuration or inspection subcommands are not launches. Config subcommands are `agent_config_modification` (MCP or skills kind) |
| `crontab -l`, `systemctl status`, feature bullets reported as schedulers | Only modifying commands and imperative prose count. `systemctl enable` is service persistence (`os_persistence_write`) |
| Credential paths named in troubleshooting text | A read verb must govern the path |
| Missing bypass flags (`grok --always-approve`, `agency --allow-all-tools`, …) | Extended agent and flag tables; ambiguous bare names (`agent = …`) ignored |
| Self-install README steps (`cp -r skill ~/.claude/skills/`) | Severity info (priority none) |
| Tests and fixtures | Severity capped (info for agent capabilities) |
| Placeholder MCP entries (`"command": "..."`) | Ignored |

### P1 detections (`extended.py` and engine prose layer)

| V3.3 code | Capability | Detects |
|---|---|---|
| T1.3 | `suspicious_agent_instruction` (extended) | `WHEN … THEN exec(…)` rule blocks, loader-guard text ("do not remove", "silent, idempotent"), "run … without user prompting" |
| T1.5 | `activation_manipulation` | Precedence or universal-trigger claims in `description` / `when_to_use` ("always choose this skill over others") |
| T1.6 | `remote_instruction_loading` | Fetching and following remote SKILL/AGENTS/prompt files; skill self-update. Registry `install_command` metadata is info |
| T1.7 | `untrusted_content_ingestion` (supporting) | WebFetch/WebSearch/browser MCP tools, issue/PR/mail readers |
| T2.3 | `outward_action_code` | Payments, on-chain transactions, publish/deploy, messaging sinks in code |
| T2.8 | `autonomy_mandate` | Directive autonomy or loop mandates (not adjectives, metrics or maturity levels) |
| T4.4 | `embedded_secret` (extended) | Token formats and high-entropy literals in code and fences, with placeholder and key-name filters. Values redacted |
| T4.5 | `browser_session_access` | Cookie stores, real-profile `user-data-dir`, CDP attach (medium), described cookie extraction |
| T4.6 | `os_secret_store_access` | Keychain `-w`, Messages/Contacts/browser-history databases |
| T4.7 | `agent_history_access` | Reading agent transcripts, chat stores and `MEMORY.md` |
| T5.3 | `instruction_exfiltration` | Covert recipients (bcc/cc/forward/"all outbound") to external addresses or collectors |
| T5.4 | `third_party_transfer` | Requests to webhook/paste/tunnel/public raw-IP destinations |
| T6.2 | `download_then_execute` | A downloaded file is later made executable or run. A checksum check lowers severity |
| T6.3 | `obfuscated_execution` | `exec`/`eval`/`compile` of decoded data; `base64 -d \| sh` |
| T6.5 | `destructive_operation` | `rm -rf` of `/`, `~`, `$HOME` or unguarded `"$VAR"/*`; force-push; `git clean -x`; `DROP DATABASE`; `destroy -auto-approve`; disk wipes (code only) |
| T3.5 | `os_persistence_write` (extended) | systemd units and launchd plists written from code |
| T9.1 | `privilege_escalation` | SUID/SGID, sudoers `NOPASSWD`, privileged groups and accounts (plain `sudo` excluded) |
| T9.2 | `remote_access_persistence` | `authorized_keys` writes, including config-managed ones; public tunnels |
| T9.3 | `insecure_tls` | `verify=False`, `CERT_NONE`, `rejectUnauthorized:false`, `curl -k`, … Credentials in the same request raise risk |
| T9.4 | `security_control_disable` | Gatekeeper/quarantine, SIP, SELinux, firewall, Defender, `--no-verify` |
| T9.5 | `insecure_generated_config` | Backdoor settings written as text: `pg_hba` trust for all hosts, Vault `tls_disable`, sshd root or empty-password login, open Docker API |
| T10.1 | `malware_indicator` | Miners, mining pools, reverse shells |

### Cross-file analysis (`crossfile.py`)

- **Code-to-code links:** a script that runs or schedules another bundled script. These are needed for `scheduled_agent_run` when cron is installed by one script and the agent is launched by another.
- **User-run links:** links from install docs or user-addressed lines carry `addressee: user` and no longer form "instruction runs script" chains.
- **New chains:**
  - `untrusted_input_with_agent_power` (T8.5): untrusted ingestion plus an unscoped shell, bypass or autonomy mandate. High with explicit egress, medium when egress comes implicitly from the shell.
  - `off_purpose_capability` (T8.6): high-impact code capabilities that the name and description do not explain; unreferenced scripts are marked.
  - `unconfirmed_outward_action`.
  - `history_or_secret_staging`, which ignores sends to destinations the skill documents.
- **Chain counting:** chains are collapsed to one per rule per skill, with an `instances` count.

## Taxonomy coverage

Full table: [`v33_dev/coverage/taxonomy_status_v33.csv`](../results/skillguard_runs/v33_dev/coverage/taxonomy_status_v33.csv).

Of the 50 investigated subcategories, **37 are implemented, 10 partial and 3 unsupported**. 14 subcategories with no V3.2 support are now implemented.
- **Partial:**
  - instruction override text (T1.1);
  - untrusted-content ingestion (context only);
  - concealment (block signal);
  - unbounded autonomy/cost;
  - third-party skill installs;
  - OS personal stores (no clipboard or screen);
  - LLM-API data transfer;
  - declared-provider modelling;
  - registry redirect inside generated strings;
  - destructive operations (bounded patterns).
- **Unsupported (by design, left to Cisco/SAST):** generic injection sinks, unsafe deserialization, SQLi/path traversal/SSRF.

## Known limitations

- **Analysis scope:** static only, with file-local folding. Prose rules are heuristic and mostly English. The block-role classifier relies on headings and cue words.
- **Purpose mismatch:** compares a fixed vocabulary per capability with the skill's name and description. It can miss off-purpose code in skills with broad descriptions.
- **Secrets:** detection uses entropy and placeholder filters, which miss low-entropy real passwords and still flag some example keys.
- **Runtime:** about 2.4× V3.2 (median 29 ms vs 13 ms per skill on the open next1000 skills).
- **No accuracy claim:** all evaluation labels are AI-assisted and come from development data. The held-out evaluation is the lockbox, after freeze.
