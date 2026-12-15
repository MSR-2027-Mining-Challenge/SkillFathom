"""Shared helpers for the V3.3 investigation (open subset only).

Safety rules enforced here:
- Only the 750 open skills of the seed-2031 next1000 sample are ever resolved to a folder.
  `skill_dir()` refuses any skill id that is not in manifests/open_skill_ids.csv, so lockbox
  skill files cannot be read through these helpers (LOCKBOX_POLICY.md rule 4).
- Only open output tables are read (never a `sealed/` path).
- Skill content is read as text, never imported or executed. Displayed snippets are redacted.
"""
from __future__ import annotations

import csv
import glob
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
N1000 = ROOT / "results/skillguard_runs/next1000"
OUT = ROOT / "results/skillguard_runs/v33_investigation"
RUNS = ROOT / "results/cisco_dataset_runs/agent_skills_sample/runs"
BATCHES = [
    "2026-11-22_223501_next1000-seed2031-batch1",
    "2026-11-23_000733_next1000-seed2031-batch2",
    "2026-11-23_013501_next1000-seed2031-batch3",
    "2026-11-23_024754_next1000-seed2031-batch4",
]
SAMPLE = ROOT / "results/samples/agent_skills_sample_seed2031_scripts400_supporting_no_scripts300_skill_md_only300"
SEED = 2033

csv.field_size_limit(10**9)


def read_csv(p):
    p = Path(p)
    if "sealed" in p.parts:
        raise PermissionError(f"refusing to read sealed table {p}")
    with p.open(encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def write_csv(p, rows, fields=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with p.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


@lru_cache(None)
def open_ids() -> frozenset:
    return frozenset(r["skill_id"] for r in read_csv(N1000 / "manifests/open_skill_ids.csv"))


@lru_cache(None)
def lockbox_ids() -> frozenset:
    return frozenset(r["skill_id"] for r in read_csv(N1000 / "manifests/lockbox_skill_ids.csv"))


@lru_cache(None)
def sample_meta() -> dict:
    rows = {}
    for p in glob.glob(str(SAMPLE / "*.csv")):
        for r in read_csv(p):
            if "skill_id" in r and r.get("skill_id") in open_ids():
                rows[r["skill_id"]] = r
    return rows


@lru_cache(None)
def skill_dir(skill_id: str) -> Path:
    if skill_id not in open_ids():
        raise PermissionError(f"{skill_id} is not an open skill; lockbox content is off limits")
    for b in BATCHES:
        d = RUNS / b / skill_id / "full"
        if d.is_dir():
            return d
    raise FileNotFoundError(skill_id)


def iter_open_files(skill_id: str, max_bytes=2_000_000):
    base = skill_dir(skill_id)
    for p in sorted(base.rglob("*")):
        if p.is_symlink() or not p.is_file() or p.name == "metadata.json" and p.parent == base:
            continue
        if p.stat().st_size > max_bytes:
            continue
        yield p.relative_to(base).as_posix(), p


@lru_cache(4096)
def file_lines(skill_id: str, rel: str):
    p = skill_dir(skill_id) / rel
    if p.is_symlink() or not p.is_file():
        return None
    try:
        return p.read_bytes().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None


REDACTIONS = [
    (re.compile(r"(?i)((?:password|passwd|secret|token|api[_-]?key|apikey|auth)[\"']?\s*[:=]\s*[\"']?)([^\s\"'$<{][^\s\"']{5,})"), r"\1[REDACTED]"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{12,}\b"), "[REDACTED_AWS]"),
    (re.compile(r"\b(?:ghp_|gho_|ghs_|github_pat_|sk-ant-|sk-|xox[abp]-|glpat-)[A-Za-z0-9_\-]{8,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"(/Users|/home)/[A-Za-z0-9_.-]+"), r"\1/[USER]"),
]


def redact(s: str, limit=260) -> str:
    s = s.replace("\t", "  ")
    for pat, rep in REDACTIONS:
        s = pat.sub(rep, s)
    return s if len(s) <= limit else s[:limit] + " …[truncated]"


def context(skill_id, rel, line, before=6, after=6):
    lines = file_lines(skill_id, rel)
    if lines is None:
        return "[file not available in export]"
    if not line:
        line = 1
    lo, hi = max(1, line - before), min(len(lines), line + after)
    out = []
    for i in range(lo, hi + 1):
        mark = ">>" if i == line else "  "
        out.append(f"{mark}{i:5d}| {redact(lines[i - 1])}")
    return "\n".join(out)


def frontmatter(skill_id, max_lines=14):
    lines = file_lines(skill_id, "SKILL.md") or []
    head = []
    if lines and lines[0].strip() == "---":
        for ln in lines[1:60]:
            if ln.strip() == "---":
                break
            head.append(redact(ln, 300))
    return "\n".join(head[:max_lines])


def parse_loc(loc: str):
    if ":" in loc:
        f, _, n = loc.rpartition(":")
        try:
            return f, int(n)
        except ValueError:
            return loc, None
    return loc, None
