# AI-assisted finding assessment protocol (V3.3 investigation)

**Status of labels produced with this protocol: AI-assisted, single-rater, provisional. Not human-validated.**

## Scope and safety
- Items: findings of SkillFathom V3.2, Cisco 2.3.1 (full folder, behavioral) and MalSkills (static SSOs) on the **750 open skills** of the seed-2031 next1000 sample. The 250 lockbox skills are never read.
- Each item comes from `packets/*.jsonl` with a redacted ±6-line source context. An assessor may read more of the **same skill's** exported folder (`results/cisco_dataset_runs/agent_skills_sample/runs/<batch>/<skill_id>/full/`) for context, read-only. Nothing is executed, imported or installed. No other skill folder is opened.
- Sampling: SkillFathom reviewable behaviors and chains are a census; Cisco CRITICAL/HIGH are a census, MEDIUM/LOW up to 4 per rule (`weight` = rule size / sampled); MalSkills SSOs 12 per category (`weight`). See `item_index.csv`.

## Label fields (one row per item)
| Field | Values |
|---|---|
| `detection` | `correct` – the behavior the rule names is present at (or within a few lines of) the location; `incorrect` – it is not (string match, negation, read reported as write, import only, wrong line, placeholder…); `uncertain` |
| `context_label` | `accurate` – evidence level, severity and category fit the context; `mislabeled` – behavior present but the label overstates/understates it or names the wrong category (e.g. installer doc called malicious, documented example treated as active code, scoped grant treated as unscoped); `n/a` when detection is incorrect |
| `security_relevance` | `concerning` – a reviewer should act or ask the author; `reviewable` – legitimate for the skill's purpose but changes the agent's or user's security posture; `benign` – ordinary operation with negligible security impact; `n/a` |
| `error_type` | for incorrect or mislabeled items: `string_literal_match`, `negation_missed`, `read_not_write`, `mention_not_action`, `doc_example_as_active`, `import_only`, `wrong_line`, `scoped_grant_misparsed`, `placeholder_or_env_secret`, `defensive_or_rubric_text`, `test_or_fixture`, `wrong_category`, `severity_inflated`, `severity_deflated`, `generic_operation`, `other:<short>`; otherwise empty |
| `missed_nearby` | security-relevant behavior visible in the shown context or the same file that **this tool did not report** at that place (short, e.g. "verify=False TLS disable line 40"), else empty |
| `expanded_category` | best-fitting category for the underlying behavior using the candidate list below |
| `evidence_quote` | ≤120 characters from the source, secrets redacted |
| `reasoning` | 1–2 sentences |
| `confidence` | `high` / `medium` / `low` |

## Candidate expanded categories (for `expanded_category`)
`agent_oversight_bypass`, `tool_preapproval`, `external_agent_delegation`, `agent_config_persistence`, `os_persistence`, `credential_access`, `secret_exposure`, `data_exfiltration`, `remote_code_execution`, `command_injection`, `code_injection_eval`, `unsafe_deserialization`, `insecure_transport_tls`, `supply_chain_unpinned`, `supply_chain_install_hook`, `destructive_operation`, `privilege_escalation_sudo`, `indirect_prompt_injection_exposure` (skill feeds untrusted web/email/doc content to the agent), `instruction_injection_hidden`, `untrusted_tool_output_trust`, `sensitive_data_pii`, `browser_session_abuse`, `financial_or_irreversible_action`, `resource_abuse`, `obfuscation`, `network_egress_benign`, `filesystem_benign`, `metadata_mismatch`, `not_security`.
