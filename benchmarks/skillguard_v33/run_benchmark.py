"""Run the V3.2 benchmark (65 cases, with documented V3.3 overrides) plus the V3.3 regression cases
against SkillGuard V3.3 (src/skillfathom) and frozen V3.2 (src/skillguard_v32).

    PYTHONPATH=src .venv/bin/python -I benchmarks/skillguard_v33/run_benchmark.py [--out DIR]

Specification/regression test on synthetic cases, not an accuracy estimate.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "benchmarks" / "skillguard_v32"))

import importlib.util  # noqa: E402

from run_benchmark import check_v32, materialize  # noqa: E402  (V3.2 checker; version-agnostic)
from cases import CASES as V32_CASES  # noqa: E402

_spec = importlib.util.spec_from_file_location("v33_cases", HERE / "cases.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
V33_CASES, V32_OVERRIDES = _mod.CASES, _mod.V32_OVERRIDES

import skillfathom as SG33  # noqa: E402
import skillguard_v32 as SG32  # noqa: E402


def all_cases():
    out = []
    for c in V32_CASES:
        c = dict(c, suite="v3.2")
        if c["id"] in V32_OVERRIDES:
            c.update({k: v for k, v in V32_OVERRIDES[c["id"]].items() if k != "note"})
            c["override"] = V32_OVERRIDES[c["id"]]["note"]
        out.append(c)
    out += [dict(c, suite="v3.3") for c in V33_CASES]
    return out


def run():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for case in all_cases():
            folder = materialize(case, Path(tmp))
            res = {}
            for ver, mod in (("v3.3", SG33), ("v3.2", SG32)):
                checks = check_v32(case, mod.scan(folder))
                res[ver] = {"passed": sum(1 for c in checks if c[2]), "total": len(checks),
                            "failed": [json.dumps(c[:2], default=str) for c in checks if not c[2]]}
            rows.append({"id": case["id"], "suite": case["suite"], "group": case["group"], "kind": case["kind"],
                         "override": case.get("override", ""), **{f"{v}_{k}": res[v][k] for v in res for k in res[v]}})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args()
    rows = run()
    summary = {}
    for suite in ("v3.2", "v3.3"):
        rs = [r for r in rows if r["suite"] == suite]
        for ver in ("v3.3", "v3.2"):
            summary[f"{suite}_cases_on_{ver}"] = {
                "cases_all_pass": sum(1 for r in rs if r[f"{ver}_passed"] == r[f"{ver}_total"]), "cases": len(rs),
                "checks_pass": sum(r[f"{ver}_passed"] for r in rs), "checks": sum(r[f"{ver}_total"] for r in rs)}
    summary["v33_failures"] = {r["id"]: r["v3.3_failed"] for r in rows if r["v3.3_failed"]}
    summary["v33_case_groups"] = dict(Counter(r["group"] for r in rows if r["suite"] == "v3.3"))
    print(json.dumps(summary, indent=1))
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "benchmark_v33.json").write_text(json.dumps({"summary": summary, "cases": rows}, indent=1) + "\n")
    return 0 if not summary["v33_failures"] else 1


if __name__ == "__main__":
    sys.exit(main())
