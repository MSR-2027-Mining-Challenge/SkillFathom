"""Build assessment packets: each tool finding + its source context (open skills only).

Universe (all from open next1000 tables; lockbox never touched):
  SG   all SkillGuard V3.2 reviewable behaviors (census) + all chains collapsed per skill/rule (census)
  CIS  Cisco core 'Full folder | behavioral' security findings, deduplicated on skill/rule/file/line;
       census of CRITICAL+HIGH, random sample (seed 2033) of up to 4 per rule for MEDIUM/LOW
  MAL  MalSkills SSO findings: random sample of 12 per category (seed 2033); all pattern-verdict
       'malicious' skills are already analysed in ANALYSIS_next1000.md and are re-included
Each item gets an overlap class from the other tools' locations within +-3 lines.
Output: assessments/packets/*.jsonl (+ item index CSV with sampling weights).
"""
from __future__ import annotations

import glob
import json
import random
from collections import defaultdict

from common_v33 import (N1000, OUT, SEED, context, frontmatter, open_ids, parse_loc, read_csv,
                        sample_meta, write_csv)

OPEN = open_ids()
TOL = 3


def load(pattern):
    rows = []
    for p in sorted(glob.glob(str(N1000 / pattern))):
        if "/sealed/" in p or "pilot" in p or "run1_nested" in p:
            continue
        rows += [r for r in read_csv(p) if r["skill_id"] in OPEN]
    return rows


sg = load("skillguard/*/v32_behaviors.csv")
chains = load("skillguard/*/v32_chains.csv")
cis = [r for r in load("cisco_core/*/findings.csv")
       if r["configuration"] == "Full folder | behavioral" and r["finding_kind"] == "security"]
sso = load("malskills/*__malskills_output/sso_findings.csv")
pat = load("malskills/*__malskills_output/pattern_verdicts.csv")

# --- location index per tool -------------------------------------------------------------
loc = defaultdict(lambda: defaultdict(list))  # tool -> (skill,file) -> [(line,label)]
for b in sg:
    if b["supporting"] == "True" or b["review_priority"] == "none":
        continue
    for l in json.loads(b["locations"] or "[]"):
        f, n = parse_loc(l)
        loc["SG"][(b["skill_id"], f)].append((n, b["capability"]))
for r in cis:
    n = int(float(r["reported_line_number"])) if r["reported_line_number"] else None
    loc["CIS"][(r["skill_id"], r["file_path"])].append((n, r["rule_id"]))
for r in sso:
    n = int(float(r["line"])) if r["line"] else None
    loc["MAL"][(r["skill_id"], r["file"])].append((n, f'{r["category"]}/{r["rule_id"]}'))


def near(tool, skill, f, n):
    hits = []
    for m, lab in loc[tool].get((skill, f), []):
        if n is None or m is None:
            continue
        if abs(m - n) <= TOL:
            hits.append(f"{lab}@{m}")
    return sorted(set(hits))[:6]


def overlap(tool, skill, f, n):
    others = {t: near(t, skill, f, n) for t in ("SG", "CIS", "MAL") if t != tool}
    shared = [t for t, h in others.items() if h]
    cls = f"{tool}_only" if not shared else "+".join([tool] + shared)
    return cls, others


meta = sample_meta()
rng = random.Random(SEED)
items = []


def base(skill):
    m = meta.get(skill, {})
    return {"skill_id": skill, "stratum": m.get("stratum", ""), "repo": m.get("repo", ""),
            "skill_path": m.get("skill_path", ""), "frontmatter": frontmatter(skill)}


# --- SkillGuard behaviors (census of reviewable) -------------------------------------------
for b in sg:
    if b["supporting"] == "True" or b["review_priority"] == "none":
        continue
    locs = [parse_loc(l) for l in json.loads(b["locations"] or "[]")]
    f, n = locs[0] if locs else ("SKILL.md", None)
    cls, others = overlap("SG", b["skill_id"], f, n)
    it = base(b["skill_id"])
    it.update({"item_id": f'SG|{b["skill_id"]}|{b["behavior_id"]}', "tool": "SkillGuard V3.2",
               "finding": b["capability"], "detail": f'{b["category"]}/{b["subcategory"]} key={b["key"]}',
               "severity": b["severity"], "priority": b["review_priority"],
               "evidence_level": b["evidence_level"], "risk_indicators": b["risk_indicators"],
               "file": f, "line": n, "all_locations": [f"{a}:{c}" for a, c in locs][:8],
               "overlap_class": cls, "other_tools_near": others, "weight": 1.0, "stratum_sample": "census",
               "contexts": [{"loc": f"{a}:{c}", "text": context(b["skill_id"], a, c)} for a, c in locs[:3]]})
    items.append(it)

# --- chains collapsed per skill+rule -------------------------------------------------------
cg = defaultdict(list)
for c in chains:
    cg[(c["skill_id"], c["rule"])].append(c)
for (skill, rule), cs in cg.items():
    ev = sorted({e for c in cs for e in json.loads(c["evidence"] or "[]")})
    ctxs = []
    for e in ev[:4]:
        l = e.split(" ")[0]
        f, n = parse_loc(l)
        ctxs.append({"loc": e, "text": context(skill, f, n, 4, 4)})
    it = base(skill)
    it.update({"item_id": f"SGCHAIN|{skill}|{rule}", "tool": "SkillGuard V3.2 chain", "finding": rule,
               "detail": f"{len(cs)} chain rows; scopes={sorted({c['scope'] for c in cs})}",
               "severity": max((c["severity"] for c in cs), key=["info", "low", "medium", "high", "critical"].index),
               "priority": max((c["review_priority"] for c in cs), key=["none", "low", "medium", "high", "critical"].index),
               "evidence_level": "chain", "risk_indicators": "", "file": "", "line": None,
               "all_locations": ev[:10], "overlap_class": "chain", "other_tools_near": {},
               "weight": 1.0, "stratum_sample": "census", "contexts": ctxs})
    items.append(it)

# --- Cisco -----------------------------------------------------------------------------------
dedup = {}
for r in cis:
    k = (r["skill_id"], r["rule_id"], r["file_path"], r["reported_line_number"])
    dedup.setdefault(k, r)
by_rule = defaultdict(list)
for k, r in sorted(dedup.items()):
    by_rule[(r["rule_id"], r["severity"] in ("CRITICAL", "HIGH"))].append(r)
for (rule, hi), rows in sorted(by_rule.items()):
    if hi:
        chosen, w, tag = rows, 1.0, "census_crit_high"
    else:
        chosen = rows if len(rows) <= 4 else rng.sample(rows, 4)
        w, tag = len(rows) / len(chosen), f"sample_{len(chosen)}_of_{len(rows)}"
    for r in chosen:
        n = int(float(r["reported_line_number"])) if r["reported_line_number"] else None
        f = r["file_path"]
        cls, others = overlap("CIS", r["skill_id"], f, n)
        it = base(r["skill_id"])
        it.update({"item_id": f'CIS|{r["skill_id"]}|{rule}|{f}|{n}', "tool": "Cisco 2.3.1 full/behavioral",
                   "finding": rule, "detail": f'{r["cisco_category"]} | {r["title"]}',
                   "severity": r["severity"], "priority": "", "evidence_level": r["analyzer"],
                   "risk_indicators": "", "file": f, "line": n, "all_locations": [f"{f}:{n}"],
                   "overlap_class": cls, "other_tools_near": others, "weight": w, "stratum_sample": tag,
                   "contexts": [{"loc": f"{f}:{n}", "text": context(r["skill_id"], f, n) if f else "[no file]"}]})
        items.append(it)

# --- MalSkills -------------------------------------------------------------------------------
by_cat = defaultdict(list)
for r in sso:
    by_cat[r["category"]].append(r)
for cat, rows in sorted(by_cat.items()):
    rows = sorted(rows, key=lambda r: (r["skill_id"], r["finding_id"]))
    chosen = rows if len(rows) <= 12 else rng.sample(rows, 12)
    for r in chosen:
        n = int(float(r["line"])) if r["line"] else None
        f = r["file"]
        cls, others = overlap("MAL", r["skill_id"], f, n)
        it = base(r["skill_id"])
        it.update({"item_id": f'MAL|{r["skill_id"]}|{r["finding_id"]}', "tool": "MalSkills static SSO",
                   "finding": f'{cat}/{r["rule_id"]}', "detail": "security-sensitive operation (not a verdict)",
                   "severity": "", "priority": "", "evidence_level": "sso", "risk_indicators": "",
                   "file": f, "line": n, "all_locations": [f"{f}:{n}"], "overlap_class": cls,
                   "other_tools_near": others, "weight": len(rows) / len(chosen),
                   "stratum_sample": f"sample_{len(chosen)}_of_{len(rows)}",
                   "contexts": [{"loc": f"{f}:{n}", "text": context(r["skill_id"], f, n)}]})
        items.append(it)

pdir = OUT / "assessments/packets"
pdir.mkdir(parents=True, exist_ok=True)
for old in pdir.glob("*.jsonl"):
    old.unlink()
groups = defaultdict(list)
for it in items:
    groups[it["tool"].split()[0]].append(it)
# split into packets of ~45 items each, keeping whole skills together
for tool, its in groups.items():
    its.sort(key=lambda x: (x["skill_id"], x["item_id"]))
    chunk, k = [], 0
    for i, it in enumerate(its):
        chunk.append(it)
        last = i == len(its) - 1 or its[i + 1]["skill_id"] != it["skill_id"]
        if (len(chunk) >= 45 and last) or i == len(its) - 1:
            k += 1
            with (pdir / f"{tool}_{k:02d}.jsonl").open("w", encoding="utf-8") as h:
                for c in chunk:
                    h.write(json.dumps(c, ensure_ascii=False) + "\n")
            chunk = []
idx = [{k: it[k] for k in ("item_id", "tool", "skill_id", "stratum", "finding", "severity", "priority",
                           "evidence_level", "file", "line", "overlap_class", "weight", "stratum_sample")}
       for it in items]
write_csv(OUT / "assessments/item_index.csv", idx)
from collections import Counter
print(Counter(it["tool"] for it in items))
print(Counter((it["tool"].split()[0], it["overlap_class"]) for it in items))
print(sorted(p.name for p in pdir.glob("*.jsonl")))
