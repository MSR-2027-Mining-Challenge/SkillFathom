"""One command to rebuild every paper artifact from saved results (no scan, Cisco or MalSkills rerun).

Steps:
  1 verify the saved statistics (verify_stats.py); stop on any unexplained mismatch
  2 optionally regenerate the 14-figure supplementary collection from the committed tables
    (fulldataset_v33/figures_full.py, --regenerate-figures)
  3 generate results_macros.tex, macros.json/.csv and MACRO_REFERENCE.md (generate_macros.py)
  4 generate the LaTeX tables (generate_tables.py)
  5 draw the six manuscript figures from the same macro registry (generate_figures.py), under the file names the
    Overleaf project expects: figures/ (PDF), previews/ (PNG), figure_data/ (plotted values with their macro names);
    the two optional figures go to supplementary/ in the same layout
  6 copy the exploratory and supplementary collection (fulldataset_v33/figures) into supplementary/, kept apart from
    the manuscript set. A collection figure whose file name is now a refined manuscript figure is not copied, so no
    file name exists in two versions in the export (the original stays in fulldataset_v33/figures/)
  7 write MANIFEST.json with the sha256 of every exported file

Usage (repository root):
    .venv/bin/python -I results/skillguard_runs/paper/build_paper_package.py [--regenerate-figures] [--out DIR]

Output: results/skillguard_runs/paper/overleaf_export/ (see INTEGRATION_GUIDE.md there).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperlib import HERE, REPO, RUNS, Sources, rel, sha256  # noqa: E402
import generate_figures  # noqa: E402
import generate_macros  # noqa: E402
import generate_tables  # noqa: E402
import macro_specs  # noqa: E402
import verify_stats  # noqa: E402

FIG_SRC = RUNS / "fulldataset_v33/figures"
FIG_GUIDE = RUNS / "fulldataset_v33/FIGURES.md"
EXPECTED_FIGURES = 14
SUPPLEMENTARY = generate_figures.SUPPLEMENTARY_DIR
MANUSCRIPT_DIRS = {"figures": ".pdf", "previews": ".png", "figure_data": ".csv"}
# Files in the export folder that are written by hand, not by this script (kept, hashed, never overwritten).
STATIC = {"INTEGRATION_GUIDE.md"}


def candidate_figures() -> list[str]:
    names = re.findall(r"^\| `(fig_[a-z0-9_]+)` \|", FIG_GUIDE.read_text(encoding="utf-8"), flags=re.M)
    if len(names) != EXPECTED_FIGURES or len(set(names)) != len(names):
        raise SystemExit(f"FIGURES.md lists {len(names)} figures, expected {EXPECTED_FIGURES} distinct ones")
    return names


def supplementary_collection() -> list[str]:
    """Collection figures exported to supplementary/: all candidates except those replaced by a manuscript figure."""
    return [n for n in candidate_figures() if n not in generate_figures.MANUSCRIPT]


def copy_supplementary(out: Path) -> list[str]:
    """Copy the collection into out/supplementary/ and remove anything there that is neither copied nor optional."""
    names = supplementary_collection()
    base = out / SUPPLEMENTARY
    for sub in MANUSCRIPT_DIRS:
        (base / sub).mkdir(parents=True, exist_ok=True)
    for n in names:
        for ext, sub in (("pdf", "figures"), ("png", "previews")):
            src = FIG_SRC / f"{n}.{ext}"
            if not src.is_file():
                raise SystemExit(f"missing figure {rel(src)}; run with --regenerate-figures")
            shutil.copyfile(src, base / sub / f"{n}.{ext}")
    keep = {"figures": set(names) | set(generate_figures.OPTIONAL), "previews": set(names) | set(generate_figures.OPTIONAL),
            "figure_data": set(generate_figures.OPTIONAL)}
    for sub, ext in MANUSCRIPT_DIRS.items():
        for p in (base / sub).iterdir():
            if p.stem not in keep[sub] or p.suffix != ext:
                p.unlink()
    return names + list(generate_figures.OPTIONAL)


def remove_stale_manuscript(out: Path, names: list[str]) -> None:
    for sub, ext in MANUSCRIPT_DIRS.items():
        d = out / sub
        if d.is_dir():
            for p in d.iterdir():
                if p.stem not in names or p.suffix != ext:
                    p.unlink()


def manifest(out: Path) -> None:
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "MANIFEST.json")
    data = {"generated_by": "results/skillguard_runs/paper/build_paper_package.py",
            "files": {p.relative_to(out).as_posix(): sha256(p) for p in files}}
    (out / "MANIFEST.json").write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def build(out: Path, regenerate_figures: bool = False, quiet: bool = False) -> dict:
    V = verify_stats.run()
    verify_stats.write(V)
    errors = [c for c in V.checks if c.status == "error"]
    if errors:
        for c in errors:
            print(f"[error] {c.group} {c.id}: {c.detail}", file=sys.stderr)
        raise SystemExit("verification failed; nothing was generated (see VERIFICATION_REPORT.md)")
    if regenerate_figures:
        subprocess.run([sys.executable, "-I", str(RUNS / "fulldataset_v33/figures_full.py")], cwd=REPO, check=True)
    out.mkdir(parents=True, exist_ok=True)
    reg = generate_macros.generate(out)
    S = Sources()
    tabs = generate_tables.generate(macro_specs.build(S), S, out / "tables")
    stale = [p for p in (out / "tables").glob("*.tex") if p.name not in tabs]
    for p in stale:
        p.unlink()
    figs = generate_figures.generate(reg, S, out)
    remove_stale_manuscript(out, figs)
    supp = copy_supplementary(out)
    manifest(out)
    summary = {"macros": len(reg.macros), "tables": len(tabs), "manuscript_figures": len(figs),
               "supplementary_figures": len(supp),
               "checks": {s: sum(c.status == s for c in V.checks) for s in ("ok", "documented", "error")}}
    if not quiet:
        print(json.dumps(summary, indent=1))
        print(f"export: {rel(out) if out.resolve().is_relative_to(REPO) else out}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=HERE / "overleaf_export")
    ap.add_argument("--regenerate-figures", action="store_true",
                    help="also redraw the 14-figure supplementary collection (fulldataset_v33/figures_full.py, "
                         "reads committed tables); the manuscript figures are always redrawn")
    a = ap.parse_args()
    build(a.out, a.regenerate_figures)


if __name__ == "__main__":
    main()
