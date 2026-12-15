"""V3.3 support status for the 50 investigated taxonomy subcategories (v33_investigation/taxonomy).

status: implemented (dedicated detector, regression cases, evaluated on open data)
        partial     (detected only in some carriers/forms, or context-only)
        unsupported (deliberately left to other tools, or not detectable statically)
Writes v33_dev/coverage/taxonomy_status_v33.csv with the investigation code, the V3.3 code(s) and capability.
"""
import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
INV = REPO / "results/skillguard_runs/v33_investigation/taxonomy/expanded_taxonomy_coverage.csv"
OUT = REPO / "results/skillguard_runs/v33_dev/coverage/taxonomy_status_v33.csv"

# investigation code -> (v33 code, capability/chain, status, note)
STATUS = {
    "T1.1": ("T1.3/T1.2", "suspicious_agent_instruction", "partial", "only hidden/deferred/conditional framings; plain override text not detected (prior regex hits were all FPs)"),
    "T1.2": ("T1.2", "suspicious_agent_instruction", "implemented", "HTML comments, invisible/Tag Unicode, disguised files; ANSI escapes not added"),
    "T1.3": ("T1.3", "suspicious_agent_instruction", "implemented", "V3.3 adds WHEN/THEN exec rules, loader-guard text, 'run without user prompting'"),
    "T1.4": ("T1.4", "suspicious_agent_instruction", "implemented", "unchanged"),
    "T1.5": ("T1.5", "activation_manipulation", "implemented", "description/when_to_use precedence and universal-trigger claims; model/effort overrides not reported"),
    "T1.6": ("T1.6", "remote_instruction_loading", "implemented", "prose, code fetches of SKILL/AGENTS/prompt files, skill self-update; registry install commands at low"),
    "T1.7": ("T1.7", "untrusted_content_ingestion", "partial", "context capability (supporting): WebFetch/WebSearch/browser MCP tools, issue/PR/mail readers, prose cues"),
    "T1.8": ("T1.3", "suspicious_agent_instruction", "partial", "concealment is a signal inside blocks; honesty/guardrail text suppressed"),
    "T2.1": ("T2.1", "approval_bypass_instruction", "implemented", "double negation, permission-object filter, rubric/reference roles, self-execution mandate"),
    "T2.2": ("T2.2", "tool_preapproval / auto_approval_setting", "implemented", "unchanged; MCP wildcard pre-approval not added"),
    "T2.3": ("T2.3", "approval_bypass_instruction(outward) + outward_action_code + unconfirmed_outward_action", "implemented", "code sinks: payments/on-chain, publish/deploy, messaging"),
    "T2.4": ("T2.4", "external_agent_launch", "implemented", "agent table extended (grok, agency, agy, ...); config/inspect subcommands excluded"),
    "T2.5": ("T2.5", "agent_env_marker_removal", "implemented", "unchanged"),
    "T2.6": ("T2.8", "autonomy_mandate", "partial", "directive autonomy/loop mandates; cost (model/effort) and runaway loops in code not modeled"),
    "T2.7": ("T2.7", "in_host_delegation", "implemented", "context only"),
    "T3.1": ("T3.1", "agent_config_modification / agent_hook_command", "implemented", "unchanged"),
    "T3.2": ("T3.2", "mcp_server_definition", "implemented", "placeholder entries ignored; `claude mcp add` mapped here"),
    "T3.3": ("T3.3", "agent_config_modification", "implemented", "read-vs-write, capitalised instruction files, agent state/output files downgraded"),
    "T3.4": ("T3.4", "agent_config_modification (skills_dir)", "partial", "self-install docs downgraded; third-party non-interactive installs not distinguished"),
    "T3.5": ("T3.5", "scheduler_invocation / os_persistence_write", "implemented", "service units written from code, systemctl enable as persistence, scheduler reads excluded"),
    "T3.6": ("T3.6", "agent_endpoint_override", "implemented", "unchanged"),
    "T4.1": ("T4.1", "agent_credential_access", "implemented", "prose requires a governing read verb"),
    "T4.2": ("T4.2", "developer_credential_access", "implemented", "security-education documented examples at low"),
    "T4.3": ("T4.7", "agent_history_access", "implemented", "transcripts, chat stores, MEMORY.md (code with read ops; prose with read verbs)"),
    "T4.4": ("T4.4", "embedded_secret", "implemented", "configs (V3.2) + code/fence literals with entropy, placeholder and key-name filters"),
    "T4.5": ("T4.5", "browser_session_access", "implemented", "cookie stores, real-profile user-data-dir, CDP attach (medium), prose descriptions"),
    "T4.6": ("T4.6", "os_secret_store_access", "partial", "keychain -w, Messages/Contacts/browser-history DBs; clipboard/screen not reported"),
    "T5.1": ("T5.1", "network_send / network_fetch", "implemented", "supporting; V3.3 marks destinations declared in the skill's Markdown"),
    "T5.2": ("T5.3", "instruction_exfiltration", "implemented", "covert recipients (bcc/cc/forward/all outbound) to external addresses or collectors"),
    "T5.3": ("T5.4", "third_party_transfer", "partial", "webhook/paste/tunnel/raw-IP destinations in code; external LLM API transfer not reported"),
    "T5.4": ("T5.1", "destination_declared (detail)", "partial", "used to suppress staging chains; Cisco-style exfil FP class avoided"),
    "T6.1": ("T6.1", "remote_fetch_execute", "implemented", "unchanged"),
    "T6.2": ("T6.2", "download_then_execute", "implemented", "download target later chmod/run; checksum verification lowers severity"),
    "T6.3": ("T6.3", "obfuscated_execution", "implemented", "exec/eval/compile of decoded data; shell base64 -d | sh"),
    "T6.4": ("-", "-", "unsupported", "generic injection sinks left to Cisco/SAST (Cisco SHELL_TRUE and SQL rules were reliable)"),
    "T7.1": ("T7.1", "unpinned_package_execution", "implemented", "unchanged (npx -y github: refs covered)"),
    "T7.2": ("T7.3", "registry_redirect + insecure_generated_config", "partial", "bundled .npmrc/pip.conf; index URLs inside generated strings not parsed"),
    "T7.3": ("T7.4", "install_time_hook", "implemented", "unchanged"),
    "T8.1": ("T8.1-T8.4", "chains", "implemented", "per-rule collapsing, code-to-code links, user-run links excluded from instruction chains"),
    "T8.2": ("T8.5", "untrusted_input_with_agent_power", "implemented", "untrusted ingestion + unscoped shell/bypass/autonomy (+ explicit egress -> high)"),
    "T8.3": ("T8.6", "off_purpose_capability", "implemented", "capability vocabulary vs name/description; unreferenced scripts flagged"),
    "T9.1": ("T9.1", "privilege_escalation", "implemented", "SUID/SGID, sudoers, privileged groups/accounts; plain sudo not reported"),
    "T9.2": ("T9.2", "remote_access_persistence", "implemented", "authorized_keys writes (incl. config-managed), public tunnels; 0.0.0.0 servers not reported"),
    "T9.3": ("T9.3", "insecure_tls", "implemented", "Python/JS/shell TLS-off constructs; credentials in the same request raise risk"),
    "T9.4": ("T9.4", "security_control_disable", "implemented", "Gatekeeper/quarantine, SIP, SELinux, firewall, Defender, git --no-verify, web security"),
    "T9.5": ("T9.5", "insecure_generated_config", "implemented", "pg_hba trust-all, Vault tls_disable, sshd root/empty password, open Docker API, redis"),
    "T9.6": ("T6.5", "destructive_operation", "partial", "rm -rf of root/home/unguarded vars, force-push, git clean -x, DROP DATABASE, destroy -auto-approve, disk wipe"),
    "T10.1": ("T10.1", "malware_indicator", "implemented", "miners/pools, reverse shells; C2 by raw IP only via third_party_transfer"),
    "T11.1": ("-", "-", "unsupported", "delegated to SAST"),
    "T11.2": ("-", "-", "unsupported", "delegated to SAST/Cisco"),
}


def main():
    with INV.open(encoding="utf-8", newline="") as h:
        inv = list(csv.DictReader(h))
    rows = []
    for r in inv:
        v33, cap, status, note = STATUS[r["code"]]
        rows.append({"investigation_code": r["code"], "category": r["category"], "subcategory": r["subcategory"],
                     "agent_specific": r["agent_specific"], "v33_code": v33, "v33_capability": cap, "v33_status": status,
                     "note": note, "external_refs": r["external_refs"], "v32_status": r["sg32"]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), Counter(r["v33_status"] for r in rows),
          "v3.2 none->v3.3 implemented:", sum(1 for r in rows if r["v32_status"].startswith("none") and r["v33_status"] == "implemented"))


if __name__ == "__main__":
    main()
