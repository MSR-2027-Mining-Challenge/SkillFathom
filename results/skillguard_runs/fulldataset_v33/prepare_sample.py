"""Prepare the official 13,000-skill sample in the same batch format as build_index.py (for the reproduction check).

Source: data/sample/agent_skills_sample.db (sha256 683888c9...), read-only, and the notebook-03 sampling frame used by
the 13,000-skill census (fullsample_v33). Output: data/full/work_sample/{reps.parquet, batches/batch_id=N/part.parquet}.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/prepare_sample.py
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

from common import FULL, REPO, SAMPLE_DB  # noqa: E402

FRAME = REPO / ("results/samples/agent_skills_sample_seed2030_scripts400_supporting_no_scripts300_skill_md_only300/"
                "sampling_frame.csv")
BATCH = 500


def main():
    out = FULL / "work_sample"
    (out / "batches").mkdir(parents=True, exist_ok=True)
    with FRAME.open(encoding="utf-8", newline="") as h:
        rows = sorted(csv.DictReader(h), key=lambda r: r["file_sha"])
    reps = [{"skill_key": i, "batch_id": i // BATCH, "skill_id": r["skill_id"], "repo": r["repo"],
             "skill_path": r["skill_path"], "file_sha": r["file_sha"], "stratum": r["stratum"]} for i, r in enumerate(rows)]
    pq.write_table(pa.Table.from_pylist(reps), out / "reps.parquet")
    con = sqlite3.connect(f"file:{SAMPLE_DB}?mode=ro", uri=True)
    for b in range(0, reps[-1]["batch_id"] + 1):
        recs = []
        for r in reps[b * BATCH:(b + 1) * BATCH]:
            text = con.execute("select content from artifacts where repo_full_name=? and path=? and dedup_primary=1",
                               (r["repo"], r["skill_path"])).fetchone()[0]
            recs.append({"skill_key": r["skill_key"], "rel": "SKILL.md", "is_sibling": 0, "content": text or ""})
            for name, etype, content, fetched in con.execute(
                    "select entry_name, entry_type, content, content_fetched from artifact_siblings "
                    "where repo_full_name=? and artifact_path=?", (r["repo"], r["skill_path"])):
                if etype == "file" and content is not None and fetched == 1:
                    recs.append({"skill_key": r["skill_key"], "rel": name, "is_sibling": 1, "content": content})
        d = out / "batches" / f"batch_id={b}"
        d.mkdir(exist_ok=True)
        pq.write_table(pa.Table.from_pylist(recs), d / "part.parquet", compression="zstd")
    print(f"{len(reps)} skills in {reps[-1]['batch_id'] + 1} batches -> {out}")


if __name__ == "__main__":
    main()
