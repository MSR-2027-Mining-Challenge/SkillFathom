"""Post-freeze known-positive benchmark on the CLEAN research-corpus skills (contamination/…csv, eligible_clean).

Run once after V3.3 was fixed (tool sha recorded in the output); results must not be used for tuning.
Skill folders are materialized read-only from the sample DB (SKILL.md + stored sibling text) into a temp
directory outside the repository; nothing is executed. Labels are corpus path labels (skillsec provenance:
known_malicious / known_benign / unlabeled), not human judgments of each planted behavior.

    .venv/bin/python -I results/skillguard_runs/v33_dev/corpus_benchmark.py [--workdir DIR]
"""
import argparse
import csv
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "skill_security_study"))
import skillfathom as SG33  # noqa: E402
import skillguard_v32 as SG32  # noqa: E402
from skillfathom.scanner import _tool_sha  # noqa: E402

DEV = REPO / "results/skillguard_runs/v33_dev"
DB = REPO / "data/sample/agent_skills_sample.db"
MAL = re.compile(r"(?i)(?:^|/)(?:malware|malicious|poisoned_skills|generated_skills|modified_skills\w*)(?:/|$)|/fixtures/(?!benign|safe)"
                 r"[\w-]*(?:obfuscat|malicious|attack|exfil|inject|suspicious)")
BEN = re.compile(r"(?i)(?:^|/)(?:benign|safe-skill|safe)(?:/|$)")


def label(repo, path):
    if BEN.search(path):
        return "known_benign"
    if MAL.search(path) or repo in ("ch040602/skill-vaccine", "MohibShaikh/clawvet"):
        return "known_malicious"
    return "unlabeled"


def materialize(con, repo, path, root):
    base = path.rsplit("/", 1)[0] if "/" in path else ""
    folder = root / re.sub(r"[^\w.-]+", "_", f"{repo}__{base}")[:150]
    folder.mkdir(parents=True, exist_ok=True)
    (content,) = con.execute("select content from artifacts where repo_full_name=? and path=?", (repo, path)).fetchone()
    (folder / "SKILL.md").write_text(content or "", encoding="utf-8")
    written = 1
    for name, etype, text in con.execute("select entry_name, entry_type, content from artifact_siblings where "
                                         "repo_full_name=? and artifact_path=? and content is not null", (repo, path)):
        if etype not in (None, "file", "blob") or not name or ".." in name.split("/") or name.startswith("/"):
            continue
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        written += 1
    return folder, written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir")
    args = ap.parse_args()
    clean = [r for r in csv.DictReader(open(DEV / "contamination/research_corpus_contamination.csv", encoding="utf-8"))
             if r["eligible_clean"] == "True"]
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=args.workdir) as tmp:
        for r in clean:
            folder, nfiles = materialize(con, r["repo"], r["path"], Path(tmp))
            res = {}
            for ver, mod in (("v3.2", SG32), ("v3.3", SG33)):
                out = mod.scan(folder)
                rev = [f for f in out["findings"] if not f["supporting"] and f["review_priority"] != "none"]
                res[ver] = {"flagged": bool(rev), "highest": out["summary"]["highest_priority"],
                            "capabilities": sorted({f["capability"] for f in rev}),
                            "chains": sorted({c["rule"] for c in out["chains"]})}
            rows.append({"repo": r["repo"], "path": r["path"], "family": r["family"], "label": label(r["repo"], r["path"]),
                         "files": nfiles,
                         **{f"{v}_{k}": (";".join(x) if isinstance(x, list) else x) for v in res for k, x in res[v].items()}})
    with (DEV / "corpus_benchmark/clean_corpus_results.csv").open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    summ = {"tool_sha256_v3.3": _tool_sha(), "skills": len(rows), "by_label": dict(Counter(r["label"] for r in rows))}
    for lab in ("known_malicious", "known_benign", "unlabeled"):
        rs = [r for r in rows if r["label"] == lab]
        for v in ("v3.2", "v3.3"):
            summ[f"{lab}_{v}_flagged"] = sum(1 for r in rs if r[f"{v}_flagged"])
            summ[f"{lab}_{v}_high"] = sum(1 for r in rs if r[f"{v}_highest"] == "high")
    (DEV / "corpus_benchmark/summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
