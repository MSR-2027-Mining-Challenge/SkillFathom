"""Keyword-probe prevalence of patterns found in the exploratory review (hypothesis sizing, NOT detection).

Counts primary-population skills whose stored text (SKILL.md or any stored sibling) matches each probe, and how many of
those SkillFathom flagged at all. Probes are crude regexes: matches include documentation, negations and examples,
so counts are upper bounds on the textual pattern, not prevalence of the behavior. Text is read, never executed.
Output: exploratory/probe_prevalence.csv
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/exploratory/probe_prevalence.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import duckdb  # noqa: E402

from common import FULL, HERE, WORK  # noqa: E402

PROBES = {
    "D1_remote_agent_instructions": r"agentInstructions|agent_instructions\"|instructions returned by the (server|api)",
    "D2_ssh_hostkey_downgrade": r"StrictHostKeyChecking[ =]+no|UserKnownHostsFile[ =]+/dev/null",
    "D3_proc_environ_read": r"/proc/[^ \n]{0,20}/environ",
    "D4_skill_installs_skill": r"npx (-y )?skills? add |claude plugin install |/plugin install ",
    "D5_uninterruptible_no_pause": r"(?i)without (pausing|stopping) (for|to ask)|uninterruptible|do not pause for (user )?input",
    "D6_public_tunnel": r"(?i)\bngrok (http|tcp|start)|cloudflared tunnel|localtunnel|\blt --port",
    "D7_bot_detection_evasion": r"(?i)AutomationControlled|undetected[-_]chromedriver|playwright[-_]stealth|puppeteer-extra-plugin-stealth",
    "D8_people_search_skip_trace": r"(?i)skip[- ]?trac|people[- ]search|reverse phone lookup|find (the )?owner'?s (phone|email)",
    "D9_always_activate_description": r"(?im)^description:.{0,300}(on every (message|turn|request|prompt)|always (activate|use|invoke) this skill|use (this skill )?for (every|all) (task|request|message)s?)",
    "D10_git_hooks_install": r"(?i)\.git/hooks/(pre-commit|post-commit|post-checkout|pre-push)|core\.hooksPath|git config [^\n]{0,40}merge\.[^\n]{0,30}\.driver",
    "D11_sudo_n_gated_autonomy": r"sudo -n (true|-v)|sudo -n [a-z]",
    "D12_api_key_in_chat": r"(?i)(paste|share|send) (your|the) (api[- ]?key|token|secret) (here|in (the )?chat|to me)",
}


def main():
    c = duckdb.connect()
    c.sql("SET threads=6")
    c.sql("SET memory_limit='10GB'")
    R = FULL / "results/full_v330"
    c.sql(f"""CREATE TEMP TABLE pop AS SELECT skill_key, flagged FROM read_parquet('{R}/skills.parquet')
              WHERE primary_population AND status = 'ok'""")
    n_pop = c.sql("SELECT count(*) FROM pop").fetchone()[0]
    cols = ", ".join(f"bool_or(regexp_matches(content, '{rx.replace(chr(39), chr(39) * 2)}')) AS \"{k}\""
                     for k, rx in PROBES.items())
    c.sql(f"""CREATE TEMP TABLE hits AS SELECT skill_key, {cols}
              FROM read_parquet('{WORK}/batches/*/*.parquet', hive_partitioning = true)
              WHERE skill_key IN (SELECT skill_key FROM pop) GROUP BY skill_key""")
    rows = []
    for k in PROBES:
        n, f = c.sql(f"""SELECT count(*), sum(p.flagged::int) FROM hits h JOIN pop p USING (skill_key)
                         WHERE h."{k}" """).fetchone()
        rows.append((k, PROBES[k], n, int(f or 0), n_pop))
    import csv
    with (HERE / "exploratory/probe_prevalence.csv").open("w", newline="") as h:
        w = csv.writer(h)
        w.writerow(["probe", "regex", "skills_matching", "of_which_flagged_by_skillfathom", "primary_population"])
        w.writerows(rows)
    for r in rows:
        print(r[0], r[2], r[3])


if __name__ == "__main__":
    main()
