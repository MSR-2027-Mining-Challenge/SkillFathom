"""Location index of SkillGuard V3.2 (reviewable), Cisco full/behavioral security and MalSkills SSO findings, open skills only."""
from __future__ import annotations

import glob
import json
import random
from collections import defaultdict

from common_v33 import N1000, open_ids, parse_loc, read_csv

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


