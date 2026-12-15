"""Packets for blind AI assessment of V3.3 findings that V3.2 did not report (open skills only)."""
import json, sys
from collections import defaultdict
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "results/skillguard_runs/v33_investigation/scripts"))
from common_v33 import context, frontmatter, read_csv, sample_meta
EV = REPO / "results/skillguard_runs/v33_dev/eval"
OUT = REPO / "results/skillguard_runs/v33_dev/assessment/packets"
OUT.mkdir(parents=True, exist_ok=True)
meta = sample_meta()
items = []
for r in read_csv(EV / "v33_new_findings_open.csv"):
    sid, f, n = r["skill_id"], r["file"], int(r["line"])
    items.append({"item_id": f"SG33|{sid}|{r['capability']}|{f}|{n}", "skill_id": sid, "tool": "SkillGuard V3.3",
                  "finding": r["capability"], "severity": r["severity"], "priority": r["priority"],
                  "evidence_level": r["context"], "risk_indicators": r["risk_indicators"], "file": f, "line": n,
                  "repo": meta.get(sid, {}).get("repo", ""), "frontmatter": frontmatter(sid),
                  "contexts": [{"loc": f"{f}:{n}", "text": context(sid, f, n)}]})
for c in read_csv(EV / "v33_new_chains_open.csv"):
    sid = c["skill_id"]
    ev = json.loads(c["evidence"])
    ctxs = []
    for e in ev[:4]:
        loc = e.split(" ")[0]
        f, _, n = loc.rpartition(":")
        ctxs.append({"loc": e, "text": context(sid, f, int(n), 4, 4)})
    items.append({"item_id": f"SG33CHAIN|{sid}|{c['rule']}", "skill_id": sid, "tool": "SkillGuard V3.3 chain",
                  "finding": c["rule"], "severity": c["severity"], "priority": c["priority"], "evidence_level": "chain",
                  "risk_indicators": "", "file": "", "line": None, "all_locations": ev,
                  "repo": meta.get(sid, {}).get("repo", ""), "frontmatter": frontmatter(sid), "contexts": ctxs})
items.sort(key=lambda x: (x["skill_id"], x["item_id"]))
chunks, cur = [], []
for i, it in enumerate(items):
    cur.append(it)
    if len(cur) >= 45 and (i + 1 == len(items) or items[i + 1]["skill_id"] != it["skill_id"]):
        chunks.append(cur); cur = []
if cur:
    chunks.append(cur)
for k, ch in enumerate(chunks, 1):
    with (OUT / f"V33new_{k:02d}.jsonl").open("w", encoding="utf-8") as h:
        for it in ch:
            h.write(json.dumps(it, ensure_ascii=False) + "\n")
print(len(items), [len(c) for c in chunks])
