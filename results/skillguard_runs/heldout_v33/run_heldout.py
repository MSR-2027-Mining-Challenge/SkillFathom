"""Held-out (lockbox) evaluation: SkillGuard V3.1 / V3.2 / V3.3.0 vs Cisco 2.3.1 vs MalSkills (static).

Committed BEFORE any lockbox output or skill content was opened (LOCKBOX_POLICY.md rule 4). Stages:

  freeze   verify frozen tool hashes (V3.1 eebc59e7, V3.2 c15e43c3, V3.3.0 e40dc4dd) and the integrity of
           every sealed/ table against its SHA256SUMS; write freeze.json
  scan     run V3.1, V3.2 and V3.3 on the 250 lockbox folders (timed; folder digests checked), compare the
           V3.1/V3.2 re-run with the sealed outputs of 2026-11-23, read Cisco/MalSkills sealed outputs
  contam   development-data contamination: SKILL.md shingle Jaccard of each lockbox skill against every
           skill used in V3.3 development (750 open next1000 skills) and earlier samples; corpus families
  items    alert items for blind assessment (tool identity hidden from raters):
             SkillGuard (all versions): census of reviewable behaviors / chains; identical claims of several
               versions (same skill, file, line, capability) become one item tagged with all versions
             Cisco full-folder/behavioral security findings: census CRITICAL/HIGH, <=4 per rule otherwise
             MalSkills: all SSOs behind 'malicious' verdicts + <=8 SSOs per category (seed 2035)
           recall audit: stratified random 45 lockbox skills (18/14/13), whole-skill review
  metrics  precision / classification / relevance per tool (sampling-weighted), exclusive vs shared,
           recall on audited behaviors, category coverage, runtime

Nothing from a skill is executed. Outputs: heldout_v33/{freeze.json, scans/, contamination/, packets/,
labels/ (raters), tables/, summary.json}. Item-level lockbox outputs are committed only after this evaluation
(the exposure of 2026-11-23 is documented in LOCKBOX_POLICY.md and in the report).
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import importlib.util
import json
import random
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
N1000 = REPO / "results/skillguard_runs/next1000"
OUT = REPO / "results/skillguard_runs/heldout_v33"
RUNS = REPO / "results/cisco_dataset_runs/agent_skills_sample/runs"
DB = REPO / "data/sample/agent_skills_sample.db"
BATCHES = ["2026-11-22_223501_next1000-seed2031-batch1", "2026-11-23_000733_next1000-seed2031-batch2",
           "2026-11-23_013501_next1000-seed2031-batch3", "2026-11-23_024754_next1000-seed2031-batch4"]
V31 = REPO / "results/skillguard_runs/versions/skillguard_capabilities_v3.1_eebc59e7.py"
EXPECTED = {"v3.1": "eebc59e7", "v3.2": "c15e43c3d796dd5fc00aff62671fa2977adb7a76a18b7f888e39785e9f9aa82b",
            "v3.3": "e40dc4ddb476783cea6d97c943f7706e3d576c9410439e55edf01c567b5a6925"}
SEED = 2035
csv.field_size_limit(10 ** 9)
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "results/skillguard_runs/v33_investigation/scripts"))


def rcsv(p):
    with open(p, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def wcsv(p, rows, fields=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else ["empty"])
    with p.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def lockbox():
    return {r["skill_id"]: r for r in rcsv(N1000 / "manifests/lockbox_skill_ids.csv")}


def skill_dir(sid):
    if sid not in lockbox():
        raise PermissionError("held-out stage only reads lockbox skills")
    for b in BATCHES:
        d = RUNS / b / sid / "full"
        if d.is_dir():
            return d
    raise FileNotFoundError(sid)


def folder_digest(folder):
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and not p.is_symlink():
            h.update(p.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def load_v31():
    assert hashlib.sha256(V31.read_bytes()).hexdigest().startswith(EXPECTED["v3.1"])
    spec = importlib.util.spec_from_file_location("sg31", V31)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------------------------- freeze
def stage_freeze():
    from skillfathom.scanner import _tool_sha as sha33
    from skillguard_v32.scanner import _tool_sha as sha32
    got = {"v3.1": hashlib.sha256(V31.read_bytes()).hexdigest(), "v3.2": sha32(), "v3.3": sha33()}
    for k, v in EXPECTED.items():
        if not got[k].startswith(v):
            raise SystemExit(f"{k} is not the frozen version: {got[k]}")
    sealed = []
    for sums in sorted(glob.glob(str(N1000 / "**/sealed/SHA256SUMS"), recursive=True)):
        folder = Path(sums).parent
        for line in Path(sums).read_text().splitlines():
            if not line.strip():
                continue
            digest, name = line.split(None, 1)
            p = folder / name.strip()
            ok = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == digest
            sealed.append({"file": str(p.relative_to(REPO)), "ok": ok})
    rec = {"frozen_tools": got, "sealed_files_checked": len(sealed), "sealed_files_ok": sum(s["ok"] for s in sealed),
           "sealed_mismatches": [s["file"] for s in sealed if not s["ok"]],
           "lockbox_skills": len(lockbox()), "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (OUT / "freeze.json").write_text(json.dumps(rec, indent=2) + "\n")
    print(json.dumps(rec, indent=1))


# ---------------------------------------------------------------------------------------------- scan
V31_MAP = {"nested_agent_invocation": None}  # resolved per mechanism below


def v31_cap(b, mech_at):
    """V3.1 name mapping (as in the V3.2 benchmark): nested_agent_invocation -> in_host_delegation when its
    findings are spawn instructions / Task calls, else external_agent_launch."""
    cap = b["capability"]
    if cap == "nested_agent_invocation":
        mechs = {mech_at.get((l["file"], l["line"]), "") for l in b["locations"] + b["documentation"]}
        return "in_host_delegation" if mechs and mechs <= {"agent_spawn_instruction", "agent_tool_call"} \
            else "external_agent_launch"
    return cap


def stage_scan():
    import skillfathom as SG33
    import skillguard_v32 as SG32
    v31 = load_v31()
    ids = sorted(lockbox())
    rows, chains, per = [], [], []
    for sid in ids:
        folder = skill_dir(sid)
        before = folder_digest(folder)
        rec = {"skill_id": sid, "stratum": lockbox()[sid]["stratum"]}
        for ver, fn in (("v3.1", v31.scan), ("v3.2", SG32.scan), ("v3.3", SG33.scan)):
            t = time.perf_counter()
            r = fn(folder)
            rec[f"{ver}_seconds"] = round(time.perf_counter() - t, 4)
            if ver == "v3.1":
                mech_at = {(x["file"], x["line"]): x["details"].get("mechanism", "") for x in r["findings"]}
                for b in r["behaviors"]:
                    locs = [f"{l['file']}:{l['line']}" for l in b["locations"] + b["documentation"]][:8]
                    rows.append({"version": ver, "skill_id": sid, "capability": v31_cap(b, mech_at),
                                 "raw_capability": b["capability"],
                                 "priority": b["review_priority"], "evidence_level": b["evidence_level"],
                                 "severity": "", "subcategory": "", "locations": json.dumps(locs)})
                rec[f"{ver}_reviewable"] = sum(1 for b in r["behaviors"] if b["review_priority"] != "none")
                continue
            for b in r["behaviors"]:
                if b["supporting"] or b["review_priority"] == "none":
                    continue
                rows.append({"version": ver, "skill_id": sid, "capability": b["capability"], "raw_capability": b["capability"],
                             "priority": b["review_priority"], "evidence_level": b["evidence_level"],
                             "severity": b["severity"], "subcategory": b["subcategory"], "locations": json.dumps(b["locations"][:8])})
            for c in r["chains"]:
                chains.append({"version": ver, "skill_id": sid, "rule": c["rule"], "severity": c["severity"],
                               "scope": c["scope"], "priority": c["review_priority"],
                               "evidence": json.dumps([f"{e['file']}:{e['line']} {e['capability']}" for e in c["evidence"]][:8])})
            rec[f"{ver}_reviewable"] = sum(1 for b in r["behaviors"] if not b["supporting"] and b["review_priority"] != "none")
            rec[f"{ver}_highest"] = r["summary"]["highest_priority"]
        if folder_digest(folder) != before:
            raise SystemExit(f"input changed: {sid}")
        per.append(rec)
    wcsv(OUT / "scans/skillguard_behaviors.csv", rows)
    wcsv(OUT / "scans/skillguard_chains.csv", chains)
    wcsv(OUT / "scans/skillguard_per_skill.csv", per)
    # consistency with the sealed run of 2026-11-23 (V3.1 behaviors, V3.2 reviewable behaviors per skill)
    sealed31, sealed32 = Counter(), Counter()
    for b in BATCHES:
        base = N1000 / "skillguard" / b / "sealed"
        for r in rcsv(base / "v31_behaviors.csv"):
            sealed31[r["skill_id"]] += 1
        for r in rcsv(base / "v32_behaviors.csv"):
            if r["supporting"] != "True" and r["review_priority"] != "none":
                sealed32[r["skill_id"]] += 1
    mine31, mine32 = Counter(r["skill_id"] for r in rows if r["version"] == "v3.1"), \
        Counter(r["skill_id"] for r in rows if r["version"] == "v3.2")
    cons = {"v3.1_skills_identical": sum(sealed31[s] == mine31[s] for s in ids),
            "v3.2_skills_identical": sum(sealed32[s] == mine32[s] for s in ids), "skills": len(ids)}
    # Cisco + MalSkills sealed outputs (lockbox rows only)
    cis, cscan, sso, pat, mscan = [], [], [], [], []
    for b in BATCHES:
        cis += rcsv(N1000 / "cisco_core" / b / "sealed/findings.csv")
        cscan += rcsv(N1000 / "cisco_core" / b / "sealed/scans.csv")
        mb = N1000 / "malskills" / f"{b}__malskills_output" / "sealed"
        sso += rcsv(mb / "sso_findings.csv")
        pat += rcsv(mb / "pattern_verdicts.csv")
        mscan += rcsv(mb / "scans.csv")
    lb = set(ids)
    for name, data in (("cisco_findings", cis), ("cisco_scans", cscan), ("malskills_sso", sso),
                       ("malskills_patterns", pat), ("malskills_scans", mscan)):
        data = [r for r in data if r.get("skill_id") in lb]
        wcsv(OUT / f"scans/{name}.csv", data)
    # Cisco wall time (4 configurations) from notebook-01 run records
    ctime = []
    for sid in ids:
        for p in glob.glob(str(RUNS / "*" / sid / "reports" / "*.run.json")):
            if "pilot" in p:
                continue
            d = json.loads(Path(p).read_text())
            ctime.append({"skill_id": sid, "configuration": d.get("configuration"), "wall_seconds": d.get("wall_seconds")})
    wcsv(OUT / "scans/cisco_runtime.csv", ctime)
    (OUT / "scans/consistency.json").write_text(json.dumps(cons, indent=2) + "\n")
    print(json.dumps(cons))


# ---------------------------------------------------------------------------------------------- contamination
def shingles(text, k=5):
    w = re.findall(r"\w+", (text or "").lower())
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def stage_contam():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    lb = lockbox()
    dev = {r["file_sha"]: r["skill_id"] for r in rcsv(N1000 / "manifests/open_skill_ids.csv")}
    earlier = {r["file_sha"] for r in rcsv(N1000 / "exclusions/excluded_file_shas.csv")}
    text = {}
    shas = list({r["file_sha"] for r in lb.values()} | set(dev) | earlier)
    for i in range(0, len(shas), 500):
        chunk = shas[i:i + 500]
        for sha, content in con.execute("select file_sha, content from artifacts where dedup_primary=1 and file_sha in (%s)"
                                        % ",".join("?" * len(chunk)), chunk):
            text[sha] = shingles(content)
    dev_sh = [(s, text[s]) for s in dev if s in text and text[s]]
    early_sh = [(s, text[s]) for s in earlier if s in text and text[s]]
    flags = {r["skill_id"]: r for r in rcsv(N1000 / "manifests/research_corpus_flags.csv")}
    rows = []
    for sid, r in sorted(lb.items()):
        sh = text.get(r["file_sha"], set())
        def best(pool):
            b, who = 0.0, ""
            for s, o in pool:
                if sh and o:
                    inter = len(sh & o)
                    if inter:
                        j = inter / len(sh | o)
                        if j > b:
                            b, who = j, s
            return round(b, 3), who
        jd, wd = best(dev_sh)
        je, we = best(early_sh)
        rows.append({"skill_id": sid, "stratum": r["stratum"], "max_jaccard_dev750": jd,
                     "nearest_dev_skill": dev.get(wd, ""), "max_jaccard_earlier": je,
                     "research_corpus": sid in flags, "repo": r.get("repo", ""),
                     "near_duplicate_of_dev": jd >= 0.6, "near_duplicate_of_earlier": je >= 0.6})
    wcsv(OUT / "contamination/lockbox_contamination.csv", rows)
    same_repo = Counter(r["repo"] for r in rcsv(N1000 / "manifests/open_skill_ids.csv"))
    summ = {"lockbox": len(rows), "near_dup_dev_0.6": sum(r["near_duplicate_of_dev"] for r in rows),
            "near_dup_dev_0.8": sum(r["max_jaccard_dev750"] >= 0.8 for r in rows),
            "near_dup_earlier_0.6": sum(r["near_duplicate_of_earlier"] for r in rows),
            "research_corpus": sum(r["research_corpus"] for r in rows),
            "lockbox_skills_whose_repo_also_in_dev": sum(1 for r in rows if same_repo.get(r["repo"])),
            "jaccard_dev_median": sorted(r["max_jaccard_dev750"] for r in rows)[len(rows) // 2]}
    (OUT / "contamination/summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    print(json.dumps(summ))


# ---------------------------------------------------------------------------------------------- items
def context(sid, rel, line, before=6, after=6):
    p = skill_dir(sid) / rel
    if not p.is_file() or p.is_symlink():
        return "[file not available]"
    lines = p.read_bytes().decode("utf-8", "replace").splitlines()
    from common_v33 import redact
    line = line or 1
    lo, hi = max(1, line - before), min(len(lines), line + after)
    return "\n".join(f"{'>>' if i == line else '  '}{i:5d}| {redact(lines[i - 1])}" for i in range(lo, hi + 1))


def frontmatter(sid):
    from common_v33 import redact
    p = skill_dir(sid) / "SKILL.md"
    lines = p.read_bytes().decode("utf-8", "replace").splitlines() if p.exists() else []
    out = []
    if lines and lines[0].strip() == "---":
        for l in lines[1:40]:
            if l.strip() == "---":
                break
            out.append(redact(l, 300))
    return "\n".join(out[:12])


def parse_loc(l):
    f, _, n = l.rpartition(":")
    return (f, int(n)) if n.isdigit() else (l, None)


def stage_items():
    rng = random.Random(SEED)
    lb = lockbox()
    sg = rcsv(OUT / "scans/skillguard_behaviors.csv")
    ch = rcsv(OUT / "scans/skillguard_chains.csv")
    cis = [r for r in rcsv(OUT / "scans/cisco_findings.csv")
           if r["configuration"] == "Full folder | behavioral" and r["finding_kind"] == "security"]
    sso = rcsv(OUT / "scans/malskills_sso.csv")
    pat = rcsv(OUT / "scans/malskills_patterns.csv")
    items = {}

    def add(key, base, tool, weight=1.0, sample="census"):
        it = items.setdefault(key, dict(base, tools=[], weights={}, sampling={}))
        if tool not in it["tools"]:
            it["tools"].append(tool)
        it["weights"][tool] = weight
        it["sampling"][tool] = sample

    for r in sg:
        if r["version"] == "v3.1" and r["priority"] == "none":
            continue
        locs = [parse_loc(l) for l in json.loads(r["locations"])]
        f, n = locs[0] if locs else ("SKILL.md", None)
        key = ("SG", r["skill_id"], r["capability"], f, n)
        add(key, {"skill_id": r["skill_id"], "claim": r["capability"], "file": f, "line": n,
                  "all_locations": [f"{a}:{b}" for a, b in locs]}, f"skillguard_{r['version']}")
    for c in ch:
        ev = json.loads(c["evidence"])
        key = ("SGCHAIN", c["skill_id"], c["rule"])
        add(key, {"skill_id": c["skill_id"], "claim": f"combination:{c['rule']}", "file": "", "line": None,
                  "all_locations": ev}, f"skillguard_{c['version']}")
    dedup = {}
    for r in cis:
        dedup.setdefault((r["skill_id"], r["rule_id"], r["file_path"], r["reported_line_number"]), r)
    by_rule = defaultdict(list)
    for k, r in sorted(dedup.items()):
        by_rule[(r["rule_id"], r["severity"] in ("CRITICAL", "HIGH"))].append(r)
    for (rule, hi), rs in sorted(by_rule.items()):
        chosen = rs if hi or len(rs) <= 4 else rng.sample(rs, 4)
        for r in chosen:
            n = int(float(r["reported_line_number"])) if r["reported_line_number"] else None
            add(("CIS", r["skill_id"], rule, r["file_path"], n),
                {"skill_id": r["skill_id"], "claim": f"{rule} ({r['severity']}): {r['title']}", "file": r["file_path"],
                 "line": n, "all_locations": [f"{r['file_path']}:{n}"]}, "cisco",
                len(rs) / len(chosen), "census_crit_high" if hi else f"sample_{len(chosen)}_of_{len(rs)}")
    mal_skills = {r["skill_id"] for r in rcsv(OUT / "scans/malskills_scans.csv") if r.get("verdict") == "malicious"}
    by_cat = defaultdict(list)
    for r in sorted(sso, key=lambda r: (r["skill_id"], r["finding_id"])):
        by_cat[r["category"]].append(r)
    for cat, rs in sorted(by_cat.items()):
        verdict = [r for r in rs if r["skill_id"] in mal_skills]
        rest = [r for r in rs if r["skill_id"] not in mal_skills]
        chosen = rest if len(rest) <= 8 else rng.sample(rest, 8)
        for r, w, smp in [(x, 1.0, "malicious_verdict") for x in verdict] + \
                         [(x, len(rest) / max(1, len(chosen)), f"sample_{len(chosen)}_of_{len(rest)}") for x in chosen]:
            n = int(float(r["line"])) if r["line"] else None
            add(("MAL", r["skill_id"], r["rule_id"], r["file"], n),
                {"skill_id": r["skill_id"], "claim": f"security-sensitive operation {cat}/{r['rule_id']}",
                 "file": r["file"], "line": n, "all_locations": [f"{r['file']}:{n}"]}, "malskills", w, smp)
    # packets (tool identity hidden)
    out = []
    for i, (key, it) in enumerate(sorted(items.items(), key=lambda kv: (kv[1]["skill_id"], str(kv[0])))):
        locs = [parse_loc(l.split(" ")[0]) for l in it["all_locations"]][:3] or [(it["file"], it["line"])]
        it.update({"item_id": f"H{i + 1:04d}", "stratum": lb[it["skill_id"]]["stratum"],
                   "frontmatter": frontmatter(it["skill_id"]),
                   "contexts": [{"loc": f"{f}:{n}", "text": context(it["skill_id"], f, n) if f else ""} for f, n in locs]})
        out.append(it)
    pdir = OUT / "packets"
    pdir.mkdir(parents=True, exist_ok=True)
    for old in pdir.glob("*.jsonl"):
        old.unlink()
    blind_fields = ("item_id", "skill_id", "stratum", "claim", "file", "line", "all_locations", "frontmatter", "contexts")
    k, chunk = 0, []
    for j, it in enumerate(out):
        chunk.append({f: it[f] for f in blind_fields})
        if (len(chunk) >= 55 and (j + 1 == len(out) or out[j + 1]["skill_id"] != it["skill_id"])) or j + 1 == len(out):
            k += 1
            with (pdir / f"alerts_{k:02d}.jsonl").open("w", encoding="utf-8") as h:
                for c in chunk:
                    h.write(json.dumps(c, ensure_ascii=False) + "\n")
            chunk = []
    key_rows = [{"item_id": it["item_id"], "skill_id": it["skill_id"], "stratum": it["stratum"], "claim": it["claim"],
                 "file": it["file"], "line": it["line"], "tools": ";".join(sorted(it["tools"])),
                 "weights": json.dumps(it["weights"]), "sampling": json.dumps(it["sampling"])} for it in out]
    wcsv(OUT / "packets_key/item_key.csv", key_rows)  # tool identities: never given to raters
    # recall audit sample
    strata = defaultdict(list)
    for sid, r in sorted(lb.items(), key=lambda kv: hashlib.sha256((kv[0] + str(SEED)).encode()).hexdigest()):
        strata[r["stratum"]].append(sid)
    audit = strata["scripts"][:18] + strata["supporting_no_scripts"][:14] + strata["skill_md_only"][:13]
    with (pdir / "audit_skills.jsonl").open("w", encoding="utf-8") as h:
        for sid in audit:
            files = sorted(p.relative_to(skill_dir(sid)).as_posix() for p in skill_dir(sid).rglob("*")
                           if p.is_file() and not p.is_symlink())
            h.write(json.dumps({"skill_id": sid, "stratum": lb[sid]["stratum"], "folder": str(skill_dir(sid)),
                                "files": files[:200], "frontmatter": frontmatter(sid)}, ensure_ascii=False) + "\n")
    print({"alert_items": len(out), "by_tool": dict(Counter(t for it in out for t in it["tools"])),
           "packets": k, "audit_skills": len(audit)})


# ---------------------------------------------------------------------------------------------- metrics
def alert_index():
    alerts = defaultdict(list)
    for r in rcsv(OUT / "scans/skillguard_behaviors.csv"):
        if r["version"] == "v3.1" and r["priority"] == "none":
            continue
        for l in json.loads(r["locations"]):
            f, n = parse_loc(l)
            alerts[(f"skillguard_{r['version']}", r["skill_id"], f)].append(n)
    for r in rcsv(OUT / "scans/skillguard_chains.csv"):
        for e in json.loads(r["evidence"]):
            f, n = parse_loc(e.split(" ")[0])
            alerts[(f"skillguard_{r['version']}", r["skill_id"], f)].append(n)
    for r in rcsv(OUT / "scans/cisco_findings.csv"):
        if r["configuration"] == "Full folder | behavioral" and r["finding_kind"] == "security":
            n = int(float(r["reported_line_number"])) if r["reported_line_number"] else 0
            alerts[("cisco", r["skill_id"], r["file_path"])].append(n)
    for r in rcsv(OUT / "scans/malskills_sso.csv"):
        alerts[("malskills", r["skill_id"], r["file"])].append(int(float(r["line"])) if r["line"] else 0)
    return alerts


TOOLS = ["skillguard_v3.1", "skillguard_v3.2", "skillguard_v3.3", "cisco", "malskills"]


def stage_metrics():
    key = {r["item_id"]: r for r in rcsv(OUT / "packets_key/item_key.csv")}
    labels = {}
    for p in sorted((OUT / "labels").glob("alerts_*.csv")):
        for r in rcsv(p):
            labels[r["item_id"]] = r
    missing = sorted(set(key) - set(labels))
    rows = []
    for iid, k in key.items():
        if iid not in labels:
            continue
        rows.append({**k, **{f"label_{f}": labels[iid][f] for f in ("detection", "context_label", "security_relevance",
                                                                       "error_type", "expanded_category", "confidence")}})
    wcsv(OUT / "tables/assessed_alerts.csv", rows)

    def m(rs, tool):
        if not rs:
            return {"n": 0}
        w = [json.loads(r["weights"]).get(tool, 1.0) for r in rs]
        W = sum(w)
        def sh(pred):
            return round(100 * sum(wi for wi, r in zip(w, rs) if pred(r)) / W, 1)
        return {"n": len(rs), "weighted_n": round(W, 1),
                "correct_pct": sh(lambda r: r["label_detection"] == "correct"),
                "correct_accurate_pct": sh(lambda r: r["label_detection"] == "correct" and r["label_context_label"] == "accurate"),
                "relevant_pct": sh(lambda r: r["label_security_relevance"] in ("concerning", "reviewable")),
                "concerning": sum(r["label_security_relevance"] == "concerning" for r in rs)}

    per_tool = {t: m([r for r in rows if t in r["tools"].split(";")], t) for t in TOOLS}
    alerts = alert_index()
    fam = lambda t: "skillguard" if t.startswith("skillguard") else t

    def others_near(r, t):
        if not r["file"] or not r["line"]:
            return set()
        n = int(float(r["line"]))
        return {u for u in TOOLS if fam(u) != fam(t) and any(x is not None and abs(x - n) <= 3
                                                            for x in alerts.get((u, r["skill_id"], r["file"]), []))}
    exclusive = {t: m([r for r in rows if t in r["tools"].split(";") and not others_near(r, t)], t) for t in TOOLS}
    shared = {t: m([r for r in rows if t in r["tools"].split(";") and others_near(r, t)], t) for t in TOOLS}
    by_claim = []
    for t in TOOLS:
        g = defaultdict(list)
        for r in rows:
            if t in r["tools"].split(";"):
                c = r["claim"].split(" ")[0] if t in ("cisco", "malskills") else r["claim"]
                g[c].append(r)
        for c, rs in sorted(g.items()):
            by_claim.append({"tool": t, "claim": c, **m(rs, t)})
    wcsv(OUT / "tables/precision_by_claim.csv", by_claim)
    # recall audit
    audit = []
    for p in sorted((OUT / "labels").glob("audit_*.csv")):
        audit += rcsv(p)
    rec_rows = []
    skill_flag = {t: set() for t in TOOLS}
    for (t, sid, f), v in alerts.items():
        skill_flag[t].add(sid)
    for a in audit:
        f, n = parse_loc(a["location"]) if a.get("location") else ("", None)
        hit = {t: any(n is not None and x is not None and abs(x - n) <= 3 for x in alerts.get((t, a["skill_id"], f), []))
               for t in TOOLS}
        rec_rows.append({**a, **{f"found_{t}": hit[t] for t in TOOLS},
                         **{f"skill_flagged_{t}": a["skill_id"] in skill_flag[t] for t in TOOLS}})
    wcsv(OUT / "tables/recall_audit.csv", rec_rows)
    rel = [r for r in rec_rows if r.get("security_relevance") in ("concerning", "reviewable")]
    recall = {t: {"n": len(rel), "found": sum(r[f"found_{t}"] for r in rel),
                  "pct": round(100 * sum(r[f"found_{t}"] for r in rel) / len(rel), 1) if rel else None} for t in TOOLS}
    recall["any_tool"] = {"found": sum(any(r[f"found_{t}"] for t in TOOLS) for r in rel)}
    recall_skill = {t: {"behaviors_in_flagged_skills": sum(r[f"skill_flagged_{t}"] for r in rel)} for t in TOOLS}
    conc = [r for r in rel if r.get("security_relevance") == "concerning"]
    recall_concerning = {t: {"n": len(conc), "found": sum(r[f"found_{t}"] for r in conc)} for t in TOOLS}
    recall_by_cat = Counter((r.get("expanded_category"), tuple(t for t in TOOLS if r[f"found_{t}"])) for r in rel)
    # runtime
    per = rcsv(OUT / "scans/skillguard_per_skill.csv")
    rt = {v: {"total_s": round(sum(float(p[f"{v}_seconds"]) for p in per), 2),
              "median_ms": round(1000 * sorted(float(p[f"{v}_seconds"]) for p in per)[len(per) // 2], 1)} for v in ("v3.1", "v3.2", "v3.3")}
    ct = [float(r["wall_seconds"]) for r in rcsv(OUT / "scans/cisco_runtime.csv") if r["wall_seconds"] and
          r["configuration"] == "Full folder | behavioral"]
    mt = [float(r["runtime_sec"]) for r in rcsv(OUT / "scans/malskills_scans.csv") if r.get("runtime_sec")]
    rt["cisco_full_behavioral"] = {"total_s": round(sum(ct), 1), "median_ms": round(1000 * sorted(ct)[len(ct) // 2], 1) if ct else None}
    rt["malskills_static"] = {"total_s": round(sum(mt), 1), "median_ms": round(1000 * sorted(mt)[len(mt) // 2], 1) if mt else None}
    flagged = {}
    for t, rs in (("skillguard_v3.1", [p for p in per if int(p["v3.1_reviewable"] or 0)]),
                  ("skillguard_v3.2", [p for p in per if int(p["v3.2_reviewable"] or 0)]),
                  ("skillguard_v3.3", [p for p in per if int(p["v3.3_reviewable"] or 0)])):
        flagged[t] = len(rs)
    flagged["cisco"] = len({r["skill_id"] for r in rcsv(OUT / "scans/cisco_findings.csv")
                            if r["configuration"] == "Full folder | behavioral" and r["finding_kind"] == "security"})
    flagged["malskills_sso"] = len({r["skill_id"] for r in rcsv(OUT / "scans/malskills_sso.csv")})
    flagged["malskills_malicious"] = sum(1 for r in rcsv(OUT / "scans/malskills_scans.csv") if r.get("verdict") == "malicious")
    summ = {"items_assessed": len(rows), "items_missing_labels": len(missing), "per_tool": per_tool,
            "exclusive_items_by_location": exclusive, "shared_items_by_location": shared, "recall_audit": recall,
            "recall_skill_level": recall_skill, "recall_concerning": recall_concerning,
            "audit_behaviors": len(rec_rows), "audit_skills": len({r["skill_id"] for r in rec_rows}),
            "recall_by_category": {f"{k[0]}|{'+'.join(k[1]) or 'none'}": v for k, v in recall_by_cat.most_common()},
            "skills_flagged_of_250": flagged, "runtime": rt}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    print(json.dumps(summ, indent=1)[:4000])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "scan", "contam", "items", "metrics"])
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    {"freeze": stage_freeze, "scan": stage_scan, "contam": stage_contam, "items": stage_items, "metrics": stage_metrics}[a.stage]()
