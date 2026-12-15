"""Agreement between primary AI labels and a blind second AI rater on a 60-item stratified subset."""
from common_v33 import OUT, read_csv, write_csv
a = {r["item_id"]: r for r in read_csv(OUT / "assessments/tables/finding_assessments.csv")}
b = {r["item_id"]: r for r in read_csv(OUT / "assessments/rater2/rater2_labels.csv")}
rows = []
def kappa(pairs):
    cats = sorted({x for p in pairs for x in p}); n = len(pairs)
    po = sum(x == y for x, y in pairs) / n
    pe = sum((sum(x == c for x, _ in pairs) / n) * (sum(y == c for _, y in pairs) / n) for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0
out = []
for field in ("detection", "context_label", "security_relevance"):
    for tool in ("all", "SkillGuard", "Cisco", "MalSkills"):
        ids = [i for i in b if tool == "all" or a[i]["tool"].startswith(tool)]
        po, k = kappa([(a[i][field], b[i][field]) for i in ids])
        out.append({"field": field, "tool": tool, "n": len(ids), "percent_agreement": round(po, 3), "cohen_kappa": round(k, 3)})
write_csv(OUT / "assessments/tables/rater_agreement.csv", out)
dis = [{"item_id": i, "rater1": a[i]["detection"], "rater2": b[i]["detection"], "r1_reason": a[i]["reasoning"], "r2_reason": b[i]["reasoning"]}
       for i in b if a[i]["detection"] != b[i]["detection"]]
write_csv(OUT / "assessments/tables/rater_disagreements_detection.csv", dis)
for r in out: print(r)
print("detection disagreements:", len(dis))
