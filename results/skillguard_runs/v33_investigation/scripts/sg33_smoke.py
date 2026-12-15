"""Print V3.3 reviewable findings + chains for given open skill ids (dev helper)."""
import sys
sys.path.insert(0, "src"); sys.path.insert(0, "results/skillguard_runs/v33_investigation/scripts")
from common_v33 import skill_dir
from skillfathom import scan
for sid in sys.argv[1:]:
    r = scan(skill_dir(sid))
    print(f"== {sid}  highest={r['summary']['highest_priority']}")
    for f in r["findings"]:
        if f["supporting"] or f["review_priority"] == "none":
            continue
        print(f"  {f['file']}:{f['line']} {f['capability']} sev={f['severity']} prio={f['review_priority']} ctx={f['execution_context']} {f['risk_indicators']} | {f['evidence']['excerpt'][:90]}")
    for c in r["chains"]:
        print(f"  CHAIN {c['rule']} sev={c['severity']} scope={c['scope']} n={c.get('instances')} {[e['file']+':'+str(e['line'])+' '+e['capability'] for e in c['evidence']][:4]}")
