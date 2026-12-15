"""Re-scan one census skill (materialized read-only from the DB into a temp dir) and print reviewable
findings and chains with redacted excerpts. Dev helper for case-study verification; nothing is executed."""
import csv, sys, tempfile, shutil
from pathlib import Path
sys.path.insert(0, "src"); sys.path.insert(0, "results/skillguard_runs/fullsample_v33")
import run_fullsample as R
from skillfathom import scan
csv.field_size_limit(10**9)
frame = {r["skill_id"]: r for r in csv.DictReader(open(R.FRAME))}
R._init(None)
for sid in sys.argv[1:]:
    r = frame[sid]
    d = Path(tempfile.mkdtemp())
    try:
        R.materialize(r["repo"], r["skill_path"], d)
        res = scan(d)
        print(f"== {sid} ({r['repo']}/{r['skill_path']}) stars={r['repo_stars']}")
        for f in res["findings"]:
            if not f["supporting"] and f["review_priority"] in ("high", "medium") and f["capability"] != "embedded_secret":
                print(f"  {f['file']}:{f['line']} {f['capability']} {f['review_priority']} {f['risk_indicators']} | {f['evidence']['excerpt'][:150]}")
        for c in res["chains"]:
            print(f"  CHAIN {c['rule']} {c['severity']} {[e['file']+':'+str(e['line'])+' '+e['capability'] for e in c['evidence']][:4]}")
    finally:
        shutil.rmtree(d, ignore_errors=True)
