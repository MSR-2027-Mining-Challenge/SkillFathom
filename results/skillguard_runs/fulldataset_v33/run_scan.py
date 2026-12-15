"""Resumable, batched SkillGuard V3.3.0 scan over prepared batch content (full GitSkills or the 13,000 sample).

Input  (--work):  reps.parquet (skill_key, batch_id, skill_id, ...) and batches/batch_id=N/*.parquet
                  (skill_key, rel, is_sibling, content), written by build_index.py or prepare_sample.py.
Output (--out):   batches/batch_NNNNN/{skills,findings,chains,links}.parquet  (one directory per finished batch,
                  written to a temporary name and renamed atomically: a batch either exists completely or not)
                  logs/run_log.jsonl (events, monitor samples), logs/batch_NNNNN.journal (per-skill start/stop)
                  run.json (tool sha, inputs, timings; rewritten at the end of each invocation)

Execution model:
  - one worker *process* per batch (fresh interpreter state per batch, so memory cannot creep), up to --workers at once;
  - per skill: materialize SKILL.md + stored sibling texts read-only into a temp folder outside the repo, scan, delete.
    Nothing from a skill is executed. Paths that are absolute or contain '..' are refused;
  - per-skill soft timeout (SIGALRM, --skill-timeout) and per-batch hard timeout (--batch-timeout). A worker killed by
    the hard timeout leaves a journal whose last unfinished skill is recorded as 'timeout' and skipped on retry;
  - resume: batches whose output directory exists are skipped, so an interrupted run never duplicates work.
Statuses per skill: ok | error:<Exception> | timeout | skipped:<reason>.
The analyzer is imported unchanged; its combined sha256 must equal FROZEN (V3.3.0) or the run refuses to start.
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/run_scan.py --work data/full/work --out data/full/scans/full_v330 \
          [--workers 8] [--batches 0-99] [--tmp /path]
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import shutil
import signal
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import FROZEN, REPO, SENSITIVE_CAPS, redact  # noqa: E402

sys.path.insert(0, str(REPO / "src"))


class SkillTimeout(Exception):
    pass


def _alarm(signum, frame):  # noqa: ARG001
    raise SkillTimeout()


def materialize(folder: Path, files):
    """files: list of (rel, is_sibling, content). Mirrors the 13,000-sample runner (fullsample_v33/run_fullsample.py)."""
    stats = {"files_written": 0, "paths_refused": 0, "write_failed": 0, "collisions": 0}
    for rel, is_sib, text in files:
        if not is_sib:
            (folder / "SKILL.md").write_text(text or "", encoding="utf-8")
            stats["files_written"] += 1
    for rel, is_sib, text in files:
        if not is_sib:
            continue
        name = rel
        if not name or name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/"):
            stats["paths_refused"] += 1
            continue
        p = folder / name
        if p.name == "SKILL.md" and p.parent == folder:
            continue
        try:
            if p.exists():
                stats["collisions"] += 1          # case-insensitive file system or duplicate listing
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            stats["files_written"] += 1
        except (OSError, UnicodeError, ValueError):
            stats["write_failed"] += 1
    return stats


def _j(x, limit=None):
    s = json.dumps(x, sort_keys=True, default=str, ensure_ascii=False)
    return s if limit is None else s[:limit]


def serialize(key, skill_id, r, secs, mstats):
    findings, chains, links = [], [], []
    for f in r["findings"]:
        sens = f["capability"] in SENSITIVE_CAPS
        d = f.get("details") or {}
        keep = {k: d[k] for k in ("mechanism", "md_role", "context_tag", "resolved_from", "operation", "flags",
                                  "agent", "tool", "target_kind") if k in d}
        if not sens:
            for k in ("matched", "targets", "destination", "command", "source", "value"):
                if k in d:
                    keep[k] = redact(_j(d[k]), 160)
        findings.append({
            "skill_key": key, "finding_id": f["id"], "fingerprint": f["fingerprint"], "capability": f["capability"],
            "category": f["category"], "subcategory": f["subcategory"], "severity": f["severity"],
            "confidence": f["confidence"], "review_priority": f["review_priority"], "supporting": bool(f["supporting"]),
            "reviewable": (not f["supporting"]) and f["review_priority"] != "none", "layer": f["layer"],
            "carrier": f["carrier"], "execution_context": f["execution_context"],
            "detection_method": f.get("detection_method") or "", "md_role": d.get("md_role", ""),
            "file": f["file"], "line": int(f["line"] or 0),
            "risk_indicators": ";".join(f.get("risk_indicators") or []),
            "context_tags": ";".join(f.get("context_tags") or []),
            "in_chains": ";".join(f.get("in_chains") or []), "invoked_by": ";".join(f.get("invoked_by") or []),
            "excerpt_redacted": "" if sens else redact((f.get("evidence") or {}).get("excerpt", "")),
            "excerpt_sha256": (f.get("evidence") or {}).get("excerpt_sha256", ""),
            "details_redacted": _j(keep, 600)})
    for c in r["chains"]:
        ev = [{k: e.get(k) for k in ("finding", "file", "line", "capability")} for e in c.get("evidence", [])]
        link = c.get("link") or {}
        files = {e["file"] for e in ev if e.get("file")} | ({link["from_file"]} if link.get("from_file") else set())
        chains.append({
            "skill_key": key, "chain_id": c["chain_id"], "rule": c["rule"], "category": c.get("category", "T8"),
            "subcategory": c["subcategory"], "severity": c["severity"], "confidence": c["confidence"],
            "scope": c["scope"], "review_priority": c["review_priority"], "instances": int(c.get("instances", 1)),
            "members": ";".join(c.get("members", [])), "evidence": _j(ev, 4000),
            "link_from": f"{link.get('from_file', '')}:{link.get('from_line', '')}" if link else "",
            "link_target": link.get("target", "") if link else "", "n_files": len(files)})
    for l in r["links"]:
        links.append({"skill_key": key, "from_file": l.get("from_file", ""), "from_line": int(l.get("from_line") or 0),
                      "target": l.get("target", ""), "relation": l.get("relation", ""), "via": l.get("via", ""),
                      "resolved_by": l.get("resolved_by", ""), "addressee": l.get("addressee", "")})
    rev = [f for f in r["findings"] if not f["supporting"] and f["review_priority"] != "none"]
    cov = r["coverage"]["summary"]
    dt = r["declared_tools"]
    pr = [f["review_priority"] for f in rev]
    skill = {
        "skill_key": key, "skill_id": skill_id, "status": "ok", "error": "", **mstats,
        "n_findings_total": len(r["findings"]), "n_supporting": sum(bool(f["supporting"]) for f in r["findings"]),
        "n_reviewable": len(rev), "flagged": bool(rev), "highest_priority": r["summary"]["highest_priority"],
        "n_high": pr.count("high"), "n_medium": pr.count("medium"), "n_low": pr.count("low"),
        "n_chains": len(r["chains"]), "n_behaviors": r["summary"]["behaviors"], "n_links": len(r["links"]),
        "capabilities": ";".join(sorted({f["capability"] for f in rev})),
        "categories": ";".join(sorted({f["category"] for f in rev})),
        "subcategories": ";".join(sorted({f["subcategory"] for f in rev})),
        "contexts": ";".join(sorted({f["execution_context"] for f in rev})),
        "context_signals": ";".join(sorted({f["capability"] for f in r["findings"] if f["supporting"]})),
        "chain_rules": ";".join(sorted({c["rule"] for c in r["chains"]})),
        "frontmatter_status": dt.get("frontmatter_status") or "", "declared_present": bool(dt.get("declared_present")),
        "declared_tools": redact(";".join(e.get("raw", "") for e in dt.get("declared", [])), 400),
        "broad_shell": bool(dt.get("broad_shell")), "observed_needs": ";".join(dt.get("observed_needs") or []),
        "files_total": cov["files"], "files_analyzed": cov["analyzed"], "files_not_analyzed": cov["not_analyzed"],
        "coverage_by_status": _j(cov["by_status"]), "not_analyzed_by_suffix": _j(cov["not_analyzed_by_suffix"], 1000),
        "seconds": round(secs, 4)}
    return skill, findings, chains, links


SKILL_DEFAULTS = {"files_written": 0, "paths_refused": 0, "write_failed": 0, "collisions": 0}


def failed_row(key, skill_id, status, err, mstats=None):
    return {"skill_key": key, "skill_id": skill_id, "status": status, "error": err[:500],
            **(mstats or SKILL_DEFAULTS)}


def batch_worker(batch_id, work, out, tmp_parent, skip, skill_timeout):
    """Scan one batch; write outputs to out/batches/.tmp_batch_N then rename to batch_N."""
    import pyarrow as pa
    import pyarrow.parquet as pq
    import resource

    from skillfathom import scan
    from skillfathom.scanner import _tool_sha
    if _tool_sha() != FROZEN:
        raise SystemExit("analyzer is not the frozen V3.3.0")
    signal.signal(signal.SIGALRM, _alarm)
    t_batch = time.time()
    tbl = pq.read_table(work / "batches" / f"batch_id={batch_id}")
    meta = pq.read_table(work / "reps.parquet", columns=["skill_key", "skill_id", "batch_id"],
                         filters=[("batch_id", "=", batch_id)]).to_pylist()
    by_key = {}
    for k, rel, sib, text in zip(tbl.column("skill_key").to_pylist(), tbl.column("rel").to_pylist(),
                                 tbl.column("is_sibling").to_pylist(), tbl.column("content").to_pylist()):
        by_key.setdefault(k, []).append((rel, sib, text))
    del tbl
    jpath = out / "logs" / f"batch_{batch_id:05d}.journal"
    S, F, C, L = [], [], [], []
    with jpath.open("a", encoding="utf-8") as journal:
        for m in sorted(meta, key=lambda x: x["skill_key"]):
            key, sid = m["skill_key"], m["skill_id"]
            if key in skip:
                S.append(failed_row(key, sid, "timeout", "hard batch timeout (process killed)"))
                continue
            files = by_key.get(key)
            if not files or not any(not s for _, s, _ in files):
                S.append(failed_row(key, sid, "skipped:no_skill_md_row", ""))
                continue
            journal.write(f"start {key}\n")
            journal.flush()
            folder = Path(tempfile.mkdtemp(dir=tmp_parent))
            mstats = dict(SKILL_DEFAULTS)
            try:
                mstats = materialize(folder, files)
                t = time.perf_counter()
                signal.setitimer(signal.ITIMER_REAL, skill_timeout)
                try:
                    r = scan(folder)
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)
                secs = time.perf_counter() - t
                s, f, c, l = serialize(key, sid, r, secs, mstats)
                S.append(s), F.extend(f), C.extend(c), L.extend(l)
            except SkillTimeout:
                S.append(failed_row(key, sid, "timeout", f"soft timeout {skill_timeout}s", mstats))
            except Exception as exc:  # noqa: BLE001 - recorded, never silently dropped
                S.append(failed_row(key, sid, f"error:{type(exc).__name__}",
                                    "".join(traceback.format_exception_only(type(exc), exc)).strip(), mstats))
            finally:
                shutil.rmtree(folder, ignore_errors=True)
            journal.write(f"done {key}\n")
            journal.flush()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # bytes on macOS
    for s in S:
        s["batch_id"] = batch_id
    tmpdir = out / "batches" / f".tmp_batch_{batch_id:05d}"
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True)
    for name, rows in (("skills", S), ("findings", F), ("chains", C), ("links", L)):
        if rows:
            pq.write_table(pa.Table.from_pylist(rows), tmpdir / f"{name}.parquet", compression="zstd")
    info = {"batch_id": batch_id, "skills": len(S), "ok": sum(s["status"] == "ok" for s in S),
            "errors": sum(s["status"].startswith("error") for s in S), "timeouts": sum(s["status"] == "timeout" for s in S),
            "skipped": sum(s["status"].startswith("skipped") for s in S), "findings": len(F), "chains": len(C),
            "wall_s": round(time.time() - t_batch, 2), "scan_s": round(sum(s.get("seconds", 0) or 0 for s in S), 2),
            "max_rss_mb": round(rss / 2 ** 20, 1)}
    (tmpdir / "batch.json").write_text(json.dumps(info) + "\n")
    os.replace(tmpdir, out / "batches" / f"batch_{batch_id:05d}")


def parse_range(spec, all_ids):
    if not spec:
        return all_ids
    keep = set()
    for part in spec.split(","):
        if "-" in part:
            lo, hi = part.split("-")
            keep |= set(range(int(lo), int(hi) + 1))
        else:
            keep.add(int(part))
    return [b for b in all_ids if b in keep]


def main():
    import psutil
    import pyarrow.parquet as pq
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--batches", default="", help="e.g. 0-49 or 3,7,9 (default: all)")
    ap.add_argument("--tmp", default=None)
    ap.add_argument("--skill-timeout", type=float, default=300)
    ap.add_argument("--batch-timeout", type=float, default=3600)
    ap.add_argument("--max-retries", type=int, default=5)
    a = ap.parse_args()
    work, out = Path(a.work).resolve(), Path(a.out).resolve()
    from skillfathom.scanner import _tool_sha, VERSION
    if _tool_sha() != FROZEN:
        raise SystemExit("analyzer is not the frozen V3.3.0; refusing to run")
    (out / "batches").mkdir(parents=True, exist_ok=True)
    (out / "logs").mkdir(exist_ok=True)
    tmp_parent = Path(tempfile.mkdtemp(prefix="sg_full_", dir=a.tmp))
    all_ids = sorted(int(p.name.split("=")[1]) for p in (work / "batches").glob("batch_id=*"))
    todo = [b for b in parse_range(a.batches, all_ids) if not (out / "batches" / f"batch_{b:05d}").exists()]
    for stale in (out / "batches").glob(".tmp_batch_*"):
        shutil.rmtree(stale, ignore_errors=True)
    logf = (out / "logs" / "run_log.jsonl").open("a", encoding="utf-8")

    def log(ev, **kw):
        logf.write(json.dumps({"t": round(time.time(), 1), "event": ev, **kw}) + "\n")
        logf.flush()

    git = os.popen(f"git -C {REPO} rev-parse HEAD").read().strip()
    log("start", todo=len(todo), workers=a.workers, tool_sha=_tool_sha(), version=VERSION, git_head=git,
        work=str(work), pid=os.getpid())
    print(f"batches to run: {len(todo)} (of {len(all_ids)}); workers={a.workers}", flush=True)
    ctx = mp.get_context("spawn")
    skips = {}       # batch -> set of skill keys that hung
    retries = {}
    running = {}     # batch -> (process, start)
    queue = list(todo)
    t0 = time.time()
    done_n = 0
    last_mon = 0
    disk0 = shutil.disk_usage(out).free
    while queue or running:
        while queue and len(running) < a.workers:
            b = queue.pop(0)
            p = ctx.Process(target=batch_worker, args=(b, work, out, tmp_parent, skips.get(b, set()), a.skill_timeout))
            p.start()
            running[b] = (p, time.time())
        time.sleep(0.5)
        for b, (p, st) in list(running.items()):
            finished = (out / "batches" / f"batch_{b:05d}").exists()
            if not p.is_alive():
                p.join()
                del running[b]
                if finished and p.exitcode == 0:
                    done_n += 1
                    info = json.loads((out / "batches" / f"batch_{b:05d}" / "batch.json").read_text())
                    log("batch_done", **info)
                else:
                    retries[b] = retries.get(b, 0) + 1
                    log("batch_failed", batch_id=b, exitcode=p.exitcode, retry=retries[b])
                    if retries[b] <= a.max_retries:
                        queue.append(b)
            elif time.time() - st > a.batch_timeout:
                p.kill()
                p.join()
                del running[b]
                started = [ln.split()[1] for ln in (out / "logs" / f"batch_{b:05d}.journal").read_text().splitlines()]
                culprit = None
                lines = (out / "logs" / f"batch_{b:05d}.journal").read_text().splitlines()
                open_keys = {}
                for ln in lines:
                    kind, k = ln.split()
                    open_keys[k] = kind
                culprit = next((int(k) for k, kind in reversed(list(open_keys.items())) if kind == "start"), None)
                if culprit is not None:
                    skips.setdefault(b, set()).add(culprit)
                retries[b] = retries.get(b, 0) + 1
                log("batch_timeout", batch_id=b, culprit=culprit, retry=retries[b], started=len(started))
                if retries[b] <= a.max_retries:
                    queue.append(b)
        if time.time() - last_mon > 30:
            last_mon = time.time()
            rss = 0
            for p, _ in running.values():
                try:
                    rss += psutil.Process(p.pid).memory_info().rss
                except psutil.Error:
                    pass
            el = time.time() - t0
            du = shutil.disk_usage(out)
            mon = {"done": done_n, "of": len(todo), "running": len(running), "elapsed_s": round(el),
                   "eta_s": round(el / done_n * (len(todo) - done_n)) if done_n else None,
                   "workers_rss_mb": round(rss / 2 ** 20), "sys_mem_used_pct": psutil.virtual_memory().percent,
                   "disk_free_gb": round(du.free / 1e9, 1), "disk_used_by_run_gb": round((disk0 - du.free) / 1e9, 2),
                   "load1": round(os.getloadavg()[0], 1)}
            log("monitor", **mon)
            print(json.dumps(mon), flush=True)
    shutil.rmtree(tmp_parent, ignore_errors=True)
    wall = time.time() - t0
    finished = sorted(int(p.name.split("_")[1]) for p in (out / "batches").glob("batch_*"))
    summary = {"tool": "SkillGuard", "version": VERSION, "tool_sha256": _tool_sha(), "git_head": git,
               "work": str(work.relative_to(REPO)) if work.is_relative_to(REPO) else str(work),
               "batches_total": len(all_ids), "batches_finished": len(finished),
               "batches_missing": sorted(set(all_ids) - set(finished))[:50], "this_invocation_wall_s": round(wall, 1),
               "workers": a.workers, "skill_timeout_s": a.skill_timeout, "batch_timeout_s": a.batch_timeout,
               "hung_skills": {str(k): sorted(v) for k, v in skips.items()}}
    (out / "run.json").write_text(json.dumps(summary, indent=1) + "\n")
    log("end", **{k: v for k, v in summary.items() if k != "batches_missing"})
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
