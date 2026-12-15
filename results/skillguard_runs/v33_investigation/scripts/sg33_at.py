"""Show V3.3 findings near file:line for an open skill (dev helper): sg33_at.py SKILL FILE LINE"""
import sys
sys.path.insert(0, "src"); sys.path.insert(0, "results/skillguard_runs/v33_investigation/scripts")
from common_v33 import skill_dir, file_lines
from skillfathom import scan
sid, fl, ln = sys.argv[1], sys.argv[2], int(sys.argv[3])
L = file_lines(sid, fl) or []
print(f"{fl}:{ln}: {L[ln-1][:220] if ln<=len(L) else ''}")
for f in scan(skill_dir(sid))["findings"]:
    if f["file"] == fl and abs(f["line"] - ln) <= 2:
        print(f"  {f['line']} {f['capability']} prio={f['review_priority']} ctx={f['execution_context']} carrier={f['carrier']} {f['details'].get('mechanism','')} {f['details'].get('md_role','')} {f['details'].get('matched','')}")
