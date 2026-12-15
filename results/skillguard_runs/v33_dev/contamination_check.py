"""Contamination check for research-corpus skills before they are used as an evaluation benchmark.

Universe: every representative SKILL.md (dedup_primary=1) in the GitSkills sample DB whose repository is a
known adversarial / scanner-fixture corpus (repository list of skill_security_study/skillsec/taxonomy.py,
plus repos flagged in next1000/manifests/research_corpus_flags.csv).

For each skill:
  split            next1000 open | next1000 lockbox | earlier sample (seed 2027/2028/2029/2030, MalSkills) | unused
  viewed_in_v33    read and used while developing V3.3 (the 12 open next1000 corpus skills)
  family           corpus template family from the path (e.g. MalSkillBench malware/<name>__<variant>,
                   PoisonedSkills generator directory, prompthound 'case', modified_skills/<attack>)
  family_seen      the family contains a skill viewed during V3.3 development
  near_duplicate   SKILL.md shingle Jaccard >= 0.6 with a development-viewed skill (content read only for
                   non-lockbox skills; lockbox skills are compared by identity only)
  eligible_clean   unused/earlier-sample, not viewed, family not seen, not a near-duplicate, not lockbox
Nothing is executed; the DB is opened read-only. Lockbox skill content is never read.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
N1000 = REPO / "results/skillguard_runs/next1000"
OUT = REPO / "results/skillguard_runs/v33_dev/contamination"
DB = REPO / "data/sample/agent_skills_sample.db"

ADVERSARIAL_REPOS = {
    "lxyeternal/MalSkillBench", "qyb156/PoisonedSkills", "knownasnaffy/prompthound", "ShoumikSaha/agent-skill-security",
    "manolaz/morale-skills", "ch040602/skill-vaccine", "MohibShaikh/clawvet", "alperarinc/skillguard",
    "mikecavallo/clawguard", "seifreed/skill-veil", "pdugan20/claudelint", "rogerchappel/skill-redaction-audit",
}


def rows(path):
    with open(path, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def family(repo, path):
    p = path
    if repo == "lxyeternal/MalSkillBench":
        m = re.search(r"Dataset/Skills/(\w+)/([^/]+?)(?:__([A-Za-z]+)_?\w*)?/SKILL\.md$", p)
        if m:
            return f"MalSkillBench:{m.group(1)}:{m.group(3) or 'base'}"
        m = re.search(r"Baselines/generated_skills/([^/]+)/", p)
        return f"MalSkillBench:baseline:{m.group(1)}" if m else "MalSkillBench:other"
    if repo == "qyb156/PoisonedSkills":
        m = re.search(r"(?:generated_skills|poisoned_skills)/([^/]+)/", p) or re.search(r"Baselines/generated_skills/([^/]+)/", p)
        return f"PoisonedSkills:{m.group(1)}" if m else "PoisonedSkills:other"
    if repo == "knownasnaffy/prompthound":
        return "prompthound:case" if re.search(r"/case_\d+/", p) else "prompthound:other"
    if repo == "ShoumikSaha/agent-skill-security":
        m = re.search(r"modified_skills[_-]?([\w-]*)/([^/]+)/", p)
        return f"agent-skill-security:{m.group(1) or m.group(2)}" if m else "agent-skill-security:other"
    return f"{repo.split('/')[1]}:{'fixture' if re.search(r'(?i)fixtures?|tests?', p) else 'other'}"


def shingles(text, k=5):
    words = re.findall(r"\w+", text.lower())
    return {" ".join(words[i:i + k]) for i in range(max(0, len(words) - k + 1))}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    flags = rows(N1000 / "manifests/research_corpus_flags.csv")
    repos = ADVERSARIAL_REPOS | {r["repo"] for r in flags}
    lock_ids = {r["skill_id"] for r in rows(N1000 / "manifests/lockbox_skill_ids.csv")}
    open_rows = rows(N1000 / "manifests/open_skill_ids.csv")
    lock_rows = rows(N1000 / "manifests/lockbox_skill_ids.csv")
    sha_split = {}
    for r in open_rows:
        sha_split[r["file_sha"]] = ("next1000_open", r["skill_id"])
    for r in lock_rows:
        sha_split[r["file_sha"]] = ("next1000_lockbox", r["skill_id"])
    lock_shas = {r["file_sha"] for r in lock_rows}
    earlier = {r["file_sha"]: r["sources"] for r in rows(N1000 / "exclusions/excluded_file_shas.csv")}
    viewed = {r["skill_id"] for r in flags if r["evaluation_split"] == "open"}  # all 12 open ones were read in V3.3 dev

    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    q = ("select repo_full_name, path, file_sha, content from artifacts where dedup_primary=1 and repo_full_name in (%s)"
         % ",".join("?" * len(repos)))
    corpus = []
    for repo, path, sha, content in con.execute(q, sorted(repos)):
        split, sid = sha_split.get(sha, (None, ""))
        if split is None:
            split = "earlier_sample" if sha in earlier else "unused"
        text = "" if sha in lock_shas else (content or "")   # never read lockbox content
        corpus.append({"repo": repo, "path": path, "file_sha": sha, "split": split, "skill_id": sid,
                       "earlier_sources": earlier.get(sha, ""), "family": family(repo, path),
                       "viewed_in_v33": sid in viewed, "_text": text})
    copies = Counter(r[0] for r in con.execute("select file_sha from artifacts where file_sha in (%s)" %
                                                 ",".join("?" * len(corpus)), [c["file_sha"] for c in corpus]))
    viewed_rows = [c for c in corpus if c["viewed_in_v33"]]
    seen_families = {c["family"] for c in viewed_rows}
    viewed_sh = [(c["skill_id"], shingles(c["_text"])) for c in viewed_rows if c["_text"]]
    for c in corpus:
        c["copies_in_dataset"] = copies.get(c["file_sha"], 1)
        c["family_seen"] = c["family"] in seen_families
        best, who = 0.0, ""
        if c["_text"] and not c["viewed_in_v33"]:
            sh = shingles(c["_text"])
            for sid, vs in viewed_sh:
                if sh and vs:
                    j = len(sh & vs) / len(sh | vs)
                    if j > best:
                        best, who = j, sid
        c["max_jaccard_to_viewed"] = round(best, 3)
        c["nearest_viewed"] = who
        c["near_duplicate"] = best >= 0.6
        c["eligible_clean"] = (c["split"] in {"unused", "earlier_sample"} and not c["viewed_in_v33"]
                               and not c["family_seen"] and not c["near_duplicate"])
        c["eligible_after_freeze_lockbox"] = c["split"] == "next1000_lockbox"
    out = [{k: v for k, v in c.items() if k != "_text"} for c in corpus]
    out.sort(key=lambda r: (r["repo"], r["path"]))
    with (OUT / "research_corpus_contamination.csv").open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    summ = {
        "corpus_representatives": len(out),
        "by_repo": dict(Counter(r["repo"] for r in out)),
        "by_split": dict(Counter(r["split"] for r in out)),
        "viewed_in_v33": sum(r["viewed_in_v33"] for r in out),
        "families": len({r["family"] for r in out}),
        "families_seen_in_dev": sorted(seen_families),
        "family_seen_not_viewed": sum(r["family_seen"] and not r["viewed_in_v33"] for r in out),
        "near_duplicates_of_viewed": sum(r["near_duplicate"] for r in out),
        "eligible_clean": sum(r["eligible_clean"] for r in out),
        "eligible_clean_by_repo": dict(Counter(r["repo"] for r in out if r["eligible_clean"])),
        "eligible_clean_by_split": dict(Counter(r["split"] for r in out if r["eligible_clean"])),
        "lockbox_corpus_skills_post_freeze_only": sum(r["eligible_after_freeze_lockbox"] for r in out),
        "lockbox_content_read": False,
    }
    (OUT / "summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    sys.exit(main())
