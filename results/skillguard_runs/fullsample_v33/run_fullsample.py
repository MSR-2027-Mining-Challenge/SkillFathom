"""Frozen SkillGuard V3.3.0 over every representative skill of the official GitSkills sample (13,000).

Universe and strata: the notebook-03 sampling frame committed with the seed-2030 sample
(results/samples/agent_skills_sample_seed2030_.../sampling_frame.csv): 11,298 eligible representatives in three
strata (scripts / supporting_no_scripts / skill_md_only) plus 1,702 excluded ones (truncated or missing listings,
compiled-only), which are scanned too and reported separately.

Each skill is materialized read-only from the sample DB into a temporary folder outside the repository (SKILL.md +
every sibling file whose text is stored; paths with '..' or absolute paths are refused), scanned, and deleted.
Nothing from a skill is executed. Workers run in parallel; results are deterministic (checked on a re-run subset).

Outputs (fullsample_v33/data/):
  per_skill.csv            one row per representative: stratum, folder completeness, corpus flag, flags, priorities,
                           capabilities, chains, coverage, runtime
  findings.csv             reviewable findings (no excerpts; secret/credential rows carry no file/line)
  chains.csv               chains (rule, severity, scope, instances)
  run.json                 tool sha, DB sha, timing, determinism check
Usage: .venv/bin/python -I results/skillguard_runs/fullsample_v33/run_fullsample.py [--workers 8] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
FRAME = REPO / "results/samples/agent_skills_sample_seed2030_scripts400_supporting_no_scripts300_skill_md_only300/sampling_frame.csv"
DB = REPO / "data/sample/agent_skills_sample.db"
OUT = REPO / "results/skillguard_runs/fullsample_v33/data"
FROZEN = "e40dc4ddb476783cea6d97c943f7706e3d576c9410439e55edf01c567b5a6925"
ADVERSARIAL_REPOS = {
    "lxyeternal/MalSkillBench", "qyb156/PoisonedSkills", "knownasnaffy/prompthound", "ShoumikSaha/agent-skill-security",
    "manolaz/morale-skills", "ch040602/skill-vaccine", "MohibShaikh/clawvet", "alperarinc/skillguard",
    "mikecavallo/clawguard", "seifreed/skill-veil", "pdugan20/claudelint", "rogerchappel/skill-redaction-audit",
}
SENSITIVE_CAPS = {"embedded_secret", "agent_credential_access", "developer_credential_access", "os_secret_store_access",
                  "browser_session_access", "agent_history_access"}
csv.field_size_limit(10 ** 9)

_con = None
_tmp = None


def _init(tmpdir):
    global _con, _tmp
    _con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    _tmp = tmpdir


def materialize(repo, path, folder):
    row = _con.execute("select content from artifacts where repo_full_name=? and path=? and dedup_primary=1",
                       (repo, path)).fetchone()
    (folder / "SKILL.md").write_text(row[0] or "", encoding="utf-8")
    written, refused = 1, 0
    for name, etype, text, fetched in _con.execute(
            "select entry_name, entry_type, content, content_fetched from artifact_siblings "
            "where repo_full_name=? and artifact_path=?", (repo, path)):
        if etype != "file" or text is None or fetched != 1:
            continue
        if not name or name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/"):
            refused += 1
            continue
        p = folder / name
        if p.name == "SKILL.md" and p.parent == folder:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        written += 1
    return written, refused


def work(rec):
    from skillfathom import scan
    folder = Path(tempfile.mkdtemp(dir=_tmp))
    try:
        written, refused = materialize(rec["repo"], rec["skill_path"], folder)
        t = time.perf_counter()
        try:
            r = scan(folder)
            err = ""
        except Exception as exc:  # noqa: BLE001 - record and continue
            return {"per": {**rec, "status": f"error:{type(exc).__name__}", "files_written": written}, "findings": [], "chains": []}
        secs = time.perf_counter() - t
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    rev = [f for f in r["findings"] if not f["supporting"] and f["review_priority"] != "none"]
    sup = [f for f in r["findings"] if f["supporting"]]
    findings = []
    for f in rev:
        sens = f["capability"] in SENSITIVE_CAPS
        findings.append({"skill_id": rec["skill_id"], "capability": f["capability"], "category": f["category"],
                         "subcategory": f["subcategory"], "severity": f["severity"], "confidence": f["confidence"],
                         "priority": f["review_priority"], "context": f["execution_context"],
                         "risk_indicators": ";".join(f["risk_indicators"]),
                         "file": "" if sens else f["file"], "line": "" if sens else f["line"]})
    chains = [{"skill_id": rec["skill_id"], "rule": c["rule"], "subcategory": c["subcategory"], "severity": c["severity"],
               "scope": c["scope"], "priority": c["review_priority"], "instances": c.get("instances", 1)} for c in r["chains"]]
    cov = r["coverage"]["summary"]
    per = {**rec, "status": "ok", "files_written": written, "paths_refused": refused,
           "reviewable_findings": len(rev), "flagged": int(bool(rev)),
           "highest_priority": r["summary"]["highest_priority"],
           "high_findings": sum(f["review_priority"] == "high" for f in rev),
           "capabilities": ";".join(sorted({f["capability"] for f in rev})),
           "categories": ";".join(sorted({f["category"] for f in rev})),
           "subcategories": ";".join(sorted({f["subcategory"] for f in rev})),
           "context_signals": ";".join(sorted({f["capability"] for f in sup})),
           "chains": ";".join(sorted({c["rule"] for c in r["chains"]})),
           "files_analyzed": cov["analyzed"], "files_not_analyzed": cov["not_analyzed"],
           "seconds": round(secs, 4)}
    return {"per": per, "findings": findings, "chains": chains}


def load_frame(limit=None):
    with FRAME.open(encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    out = []
    for r in rows:
        out.append({"skill_id": r["skill_id"], "repo": r["repo"], "skill_path": r["skill_path"], "file_sha": r["file_sha"],
                    "stratum": r["stratum"], "eligible": int(not r["stratum"].startswith("excluded")),
                    "folder_complete": r["folder_complete"], "n_files_listed": r["n_files_listed"],
                    "n_files_without_text": r["n_files_without_text"], "copies_in_dataset": r["copies_in_dataset"],
                    "repo_stars": r["repo_stars"], "research_corpus": int(r["repo"] in ADVERSARIAL_REPOS)})
    out.sort(key=lambda r: r["file_sha"])
    return out[:limit] if limit else out


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else ["empty"]
    with path.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def run(recs, workers, tmpdir):
    with Pool(workers, initializer=_init, initargs=(tmpdir,)) as pool:
        return pool.map(work, recs, chunksize=20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(2, (os.cpu_count() or 4) - 2))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--tmp", default=None, help="parent dir for temporary skill folders (outside the repo)")
    a = ap.parse_args()
    from skillfathom.scanner import _tool_sha, VERSION
    assert _tool_sha() == FROZEN, "not the frozen V3.3.0"
    recs = load_frame(a.limit)
    t0 = time.time()
    with tempfile.TemporaryDirectory(dir=a.tmp) as tmp:
        res = run(recs, a.workers, tmp)
        wall = time.time() - t0
        # determinism: re-scan a fixed 300-skill subset and compare
        sub = [r for r in recs if int(hashlib.sha256(r["file_sha"].encode()).hexdigest(), 16) % 40 == 0][:300]
        again = {x["per"]["skill_id"]: x for x in run(sub, a.workers, tmp)}
    first = {x["per"]["skill_id"]: x for x in res}
    identical = sum(1 for s, x in again.items() if json.dumps(
        {k: v for k, v in x["per"].items() if k != "seconds"}, sort_keys=True) == json.dumps(
        {k: v for k, v in first[s]["per"].items() if k != "seconds"}, sort_keys=True)
        and x["findings"] == first[s]["findings"] and x["chains"] == first[s]["chains"])
    write(OUT / "per_skill.csv", [x["per"] for x in res])
    write(OUT / "findings.csv", [f for x in res for f in x["findings"]])
    write(OUT / "chains.csv", [c for x in res for c in x["chains"]])
    db_sha = hashlib.sha256(DB.read_bytes()).hexdigest()
    meta = {"tool": "SkillGuard", "version": VERSION, "tool_sha256": _tool_sha(), "database_sha256": db_sha,
            "frame": str(FRAME.relative_to(REPO)), "skills": len(recs), "workers": a.workers,
            "wall_seconds": round(wall, 1), "errors": sum(1 for x in res if x["per"]["status"] != "ok"),
            "determinism_subset": len(sub), "determinism_identical": identical,
            "scan_seconds_sum": round(sum(float(x["per"].get("seconds", 0)) for x in res), 1)}
    (OUT / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
