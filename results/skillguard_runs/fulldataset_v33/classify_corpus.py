"""Research-corpus and security-tooling labels for the full GitSkills release (documented in RESEARCH_CORPUS.md).

Labels (per repository, optionally restricted to skill paths matching a regex):
  research_corpus   adversarial / malicious skill datasets and benchmarks, scanner test fixtures. Removed from the
                    primary population (as in the 13,000-skill census, whose 12 repositories are all included).
  security_tooling  offensive-security / pentest / red-team skill collections. Legitimate purpose; KEPT in the primary
                    population, reported separately and removed only in a sensitivity variant.
Sources of candidates:
  (1) CURATED: repositories reviewed by name, description and skill-path layout (this file; reasons in 'basis');
  (2) AUTO_FIXTURE: any repository whose name/description says it is a skill/agent security scanner, linter, auditor or
      benchmark contributes only skills under fixture-like paths (tests/, fixtures/, benchmarks/, dataset/, ...);
  (3) CONCENTRATION: after the scan, repositories with many high-priority skills were reviewed (CONCENTRATION_REVIEWED).
Output: fulldataset_v33/research_corpus_repos.csv (repo, label, path_regex, basis). Repo names are public metadata.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/classify_corpus.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402

from common import ADVERSARIAL_REPOS_13K, HERE, WORK  # noqa: E402

FIXTURE_PATHS = (r"(^|/)(tests?|test_skills|testskills|fixtures?|__tests__|testdata|benchmarks?|datasets?|cases|"
                 r"evals?|samples?|malicious|poison\w*|attacks?)/")
CURATED = {
    # dedicated adversarial / malicious skill corpora and benchmarks (whole repository)
    "qyb156/PoisonedSkills": "poisoned-skill generation baselines (Baselines/generated_skills/...)",
    "knownasnaffy/prompthound": "scanner with 3.8k-case dataset/case_NNNNN corpus (13k census list)",
    "lxyeternal/MalSkillBench": "malicious skill benchmark and generator (13k census list)",
    "ShoumikSaha/agent-skill-security": "modified_skills experiment corpora (13k census list)",
    "JSGforever/skillguard": "malicious-skill detector with benchmarks/final corpus",
    "jinchang1223/skill-safety-bench": "skill safety benchmark (risk-domain cases)",
    "zhmzm/AgentTrap": "AgentTrap benchmark (skills/malicious/case_N)",
    "antgroup/Agent3Sigma-Canary": "agent security evaluation (assets/skill_poison)",
    "ISAQQSAI/SkillAttack": "skill injection attack data (data/skillinject)",
    "Zhow01/SkillAttack": "skill injection attack data (data/skillinject)",
    "Dianshu-Liao/SkilLGuard": "skill security research data (data/skills)",
    "RUC-NLPIR/ClawTrojan": "trojan/backdoor research environments",
    "bolhasec/post-Empirically-Testing-Skill-Scanners": "assets for testing skill scanners",
    "tu-tuing/Runtime-Skill-Audit": "paper artifact: benign/malicious skill data",
    "Security-Phoenix-demo/ai-goat-ai-vulnerability-exploits-collection": "purposely malicious benchmark collection",
    "snyk-labs/toxicskills-goof": "deliberately malicious demo skills (ToxicSkills)",
    "jiaxiaojunQAQ/SkillJect": "skill-based prompt-injection generation (paper artifact)",
    "reaatech/prompt-injection-bench": "prompt-injection test corpus",
    "manolaz/morale-skills": "13k census list (adversarial data)",
    "MariaPonomarenko38/skills-jailbreak1": "jailbreak fine-tuning dataset creation",
    "mo0ogly/llm_robot_medical": "prompt-injection proof of concept",
}
CURATED_PATH = {  # scanner / tool repositories: only their fixture paths (also covered by AUTO_FIXTURE)
    "ch040602/skill-vaccine": FIXTURE_PATHS, "seifreed/skill-veil": r"(^|/)(benchmarks|examples)/",
    "alperarinc/skillguard": FIXTURE_PATHS, "pdugan20/claudelint": FIXTURE_PATHS,
    "rogerchappel/skill-redaction-audit": r"(^|/)fixtures/|^SKILL\.md$", "MohibShaikh/clawvet": FIXTURE_PATHS,
    "mikecavallo/clawguard": FIXTURE_PATHS,
}
SECURITY_TOOL_RX = (r"(skill|agent|mcp|prompt|claw)[^ ]{0,20}(scan|lint|audit|guard|vet|secur|safety|sentinel|inspect|"
                    r"firewall|shield)|secur\w* scanner|static (security|risk) (analy|scan)|scanner for (ai )?(agent|skill)|"
                    r"detect\w* (of )?malicious|prompt.?injection.?(scan|detect|firewall|check|bench)|"
                    r"red teaming platform|skill.?security|security.?bench|injection.?bench")
OFFENSIVE_RX = (r"offensive|red.?team|pentest|penetration.?test|bug.?bounty|exploit|hacking|hacktricks|"
                r"cyber.?security|\bctf\b|malware analy|threat.?hunt|\bsoc\b|osint|c2 framework|command (&|and) control")
# Added after the scan's concentration review (repositories with many high-priority skills). See RESEARCH_CORPUS.md.
CONCENTRATION_REVIEWED: dict[str, tuple[str, str, str]] = {
    "1sh1ro/sec4skills": ("research_corpus", r"^examples/curated_corpus/", "scanner sample corpus (suspicious_curated_NN)"),
    "modbender/skill-library-mcp": ("research_corpus", r"(^|/)(test-skills|__tests__|tests?|fixtures?|testdata)/",
                                    "skill aggregator that vendors scanner repos; their test fixtures only"),
    "casss20/Ledger": ("research_corpus", r"Security-Skill-Auditor/tests/", "skill-auditor test cases"),
    "ByJH/airlock": ("research_corpus", r"^(eval/fixtures|examples)/", "scanner eval fixtures and malicious examples"),
    "majiayu000/argus": ("research_corpus", r"(^|/)(corpus|fixtures)/", "scanner corpus / fixtures"),
    "tttturtle-russ/clawsan": ("research_corpus", r"^testdata/", "scanner mock fixtures (found in exploratory review)"),
    "h0tp-ftw/shucky": ("research_corpus", r"^fixtures/", "scanner fixtures"),
    "sergiocarracedo/skill-organizer": ("research_corpus", r"/testdata/", "security-check test fixtures"),
    "antgroup/Agent3Sigma-Stage": ("research_corpus", "", "agent security evaluation with malicious_skills templates"),
    "astra-sh/qvr": ("research_corpus", r"^testdata/", "scanner test data (malicious-skill-*)"),
    "polygraphso/litmus": ("research_corpus", r"test-fixtures/", "probe test fixtures"),
    "luckyPipewrench/pipelock": ("research_corpus", r"/testdata/", "skill-scan test data"),
    "honysyang/skill-security-scanner": ("research_corpus", r"^malicious-skills-research/", "malicious skill research set"),
    "rtwsvj/skill-switch": ("research_corpus", r"tests/fixtures/", "malicious skill fixtures (revshell etc.)"),
    "WilsonWordsofWisdom/OpenClawWLSkills": ("research_corpus", r"^malicious-skills/", "collected malicious samples"),
    "CyberStrikeus/CyberStrike": ("security_tooling", "", "MITRE ATT&CK technique skill library (offensive tooling)"),
}
# Generic rule (added with the concentration review): a fixture-like directory AND a malicious-sounding path component,
# in any repository. Catches scanner fixtures vendored into aggregators and mirrors.
MAL_FIXTURE_RX = (r"(^|/)(testdata|test[-_]?fixtures|fixtures|test[-_]skills|tests?/corpus|test[-_]?cases|test_fixtures|"
                  r"examples/malicious|malicious[-_]?skills?|evil[-_]skills?|poisoned[-_]?skills?)/(.*/)?[^/]*"
                  r"(malicious|mal[-_]|evil|poison|inject|attack|backdoor|exfil|dropper|stealer|dangerous|unsafe|"
                  r"revshell|obfuscat)")


def main():
    c = duckdb.connect()
    c.sql("SET threads=2")
    reps = f"read_parquet('{WORK}/reps.parquet')"
    repos = f"read_parquet('{WORK}/repos.parquet')"
    rows = {}
    for r in ADVERSARIAL_REPOS_13K:
        rows[r] = {"repo": r, "label": "research_corpus", "path_regex": "", "basis": "13k census research-corpus list"}
    for r, why in CURATED.items():
        rows[r] = {"repo": r, "label": "research_corpus", "path_regex": "", "basis": "curated: " + why}
    for r, rx in CURATED_PATH.items():
        rows[r] = {"repo": r, "label": "research_corpus", "path_regex": rx, "basis": "curated: scanner fixtures only"}
    meta = c.sql(f"""SELECT r.repo, count(*) n, any_value(lower(r.repo || ' ' || coalesce(p.description, ''))) txt
        FROM {reps} r LEFT JOIN {repos} p ON p.full_name = r.repo GROUP BY 1""").df()
    sec = meta[meta.txt.str.contains(SECURITY_TOOL_RX, regex=True)]
    nfix = 0
    for r in sec.repo:
        if r not in rows:
            hit = c.sql(f"SELECT count(*) FROM {reps} WHERE repo = ? AND regexp_matches(lower(skill_path), ?)",
                        params=[r, FIXTURE_PATHS]).fetchone()[0]
            if hit:
                rows[r] = {"repo": r, "label": "research_corpus", "path_regex": FIXTURE_PATHS,
                           "basis": "auto: security-scanner/benchmark repository, fixture-like paths only"}
                nfix += 1
    off = meta[(meta.n >= 5) & meta.txt.str.contains(OFFENSIVE_RX, regex=True)]
    for r in off.repo:
        if r not in rows:
            rows[r] = {"repo": r, "label": "security_tooling", "path_regex": "",
                       "basis": "auto: offensive-security keywords in name/description, >=5 skills (sensitivity only)"}
    nmal = 0
    for r in c.sql(f"SELECT DISTINCT repo FROM {reps} WHERE regexp_matches(lower(skill_path), ?)",
                   params=[MAL_FIXTURE_RX]).df().repo:
        cur = rows.get(r)
        if cur is None or cur["label"] == "security_tooling":
            # one row per repository: in a security_tooling repository the fixture rule takes precedence
            rows[r] = {"repo": r, "label": "research_corpus", "path_regex": MAL_FIXTURE_RX,
                       "basis": "auto: malicious-named skill under a fixture-like path"}
            nmal += 1
        elif cur["path_regex"]:
            rows[r]["path_regex"] = f"(?:{cur['path_regex']})|(?:{MAL_FIXTURE_RX})"
    for r, (label, rx, why) in CONCENTRATION_REVIEWED.items():
        rows[r] = {"repo": r, "label": label, "path_regex": rx, "basis": "concentration review: " + why}
    out = sorted(rows.values(), key=lambda x: (x["label"], x["repo"]))
    with (HERE / "research_corpus_repos.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=["repo", "label", "path_regex", "basis"])
        w.writeheader()
        w.writerows(out)
    print({"research_corpus_repos": sum(r["label"] == "research_corpus" for r in out), "auto_fixture_repos": nfix,
           "security_tooling_repos": sum(r["label"] == "security_tooling" for r in out), "mal_fixture_repos": nmal})


if __name__ == "__main__":
    main()
