"""Extract machine-readable run-performance facts of the full scan into a small tracked JSON.

The scan metadata (run.json, per-batch batch.json) lives in the git-ignored data/full/scans folder. This script reads
it once and writes validation/run_performance.json, so the paper macro generator can use the numbers without the
large local data. Nothing is rescanned.

One value is not machine-readable: the wall time of the first (benchmark) invocation of the resumable run. Its
run.json was overwritten when the run was resumed. The value recorded during the run in PROGRESS_LOG.md (step 4) is
carried over and marked "transcribed", with its source.

Usage (repository root): .venv/bin/python -I results/skillguard_runs/fulldataset_v33/extract_run_performance.py
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SCANS = REPO / "data/full/scans"
OUT = HERE / "validation/run_performance.json"


def batches(run: Path) -> list[dict]:
    rows = [json.loads(p.read_text()) for p in sorted((run / "batches").glob("batch_*/batch.json"))]
    if not rows:
        raise SystemExit(f"no batch.json files under {run}")
    return rows


def summarize(run: Path) -> dict:
    meta = json.loads((run / "run.json").read_text())
    b = batches(run)
    walls = [r["wall_s"] for r in b]
    rss = [r["max_rss_mb"] for r in b]
    return {
        "run": str(run.relative_to(REPO)),
        "tool_sha256": meta["tool_sha256"],
        "workers": meta["workers"],
        "batches_total": meta["batches_total"],
        "batches_finished": meta["batches_finished"],
        "batches_with_batch_json": len(b),
        "skills": sum(r["skills"] for r in b),
        "ok": sum(r["ok"] for r in b),
        "errors": sum(r["errors"] for r in b),
        "timeouts": sum(r["timeouts"] for r in b),
        "skipped": sum(r["skipped"] for r in b),
        "scan_seconds_total": round(sum(r["scan_s"] for r in b), 1),
        "batch_wall_seconds_median": round(statistics.median(walls), 1),
        "batch_wall_seconds_max": round(max(walls), 1),
        "batch_max_rss_mb_median": round(statistics.median(rss), 1),
        "batch_max_rss_mb_max": round(max(rss), 1),
        "last_invocation_wall_seconds": meta["this_invocation_wall_s"],
        "hung_skills": len(meta.get("hung_skills", {})),
    }


def benchmark_wall_from_log() -> dict:
    log = (HERE / "PROGRESS_LOG.md").read_text(encoding="utf-8")
    m = re.search(r"\*\*Benchmark:\*\*\s*([\d,]+) skills in ([\d,]+) s with (\d+) workers", log)
    if not m:
        raise SystemExit("benchmark line not found in PROGRESS_LOG.md")
    return {"skills": int(m.group(1).replace(",", "")), "wall_seconds": float(m.group(2).replace(",", "")),
            "workers": int(m.group(3)), "transcribed": True,
            "source": "results/skillguard_runs/fulldataset_v33/PROGRESS_LOG.md, timeline step 4 (recorded during the "
                      "run; the first invocation's run.json was overwritten when the run was resumed)"}


def main() -> None:
    full = summarize(SCANS / "full_v330")
    repro = summarize(SCANS / "sample13k_repro")
    bench = benchmark_wall_from_log()
    full["benchmark_invocation"] = bench
    full["total_wall_seconds"] = round(bench["wall_seconds"] + full["last_invocation_wall_seconds"], 1)
    full["total_wall_seconds_note"] = "benchmark invocation (transcribed) + resumed invocation (run.json)"
    out = {"full_v330": full, "sample13k_repro": repro,
           "generated_by": "results/skillguard_runs/fulldataset_v33/extract_run_performance.py"}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    sys.exit(main())
