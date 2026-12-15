"""Shared library for the paper results pipeline: strict source access, number formatting, macro registry.

Design rules:
- Every value comes from a saved result file. A missing file, key, record or row raises MissingStatistic
  naming the source; nothing falls back to a default.
- Formatting is deterministic (Decimal, ROUND_HALF_UP on the shortest repr of the raw value).
- Macro names are letters only, unique, and never redefine an existing LaTeX command (\\newcommand).
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Iterable

HERE = Path(__file__).resolve().parent          # results/skillguard_runs/paper
RUNS = HERE.parent                              # results/skillguard_runs
REPO = HERE.parents[2]


class MissingStatistic(KeyError):
    """A statistic required by the paper is not present in its source file."""

    def __str__(self) -> str:  # KeyError quotes its message; keep it readable
        return str(self.args[0]) if self.args else "missing statistic"


class MacroError(ValueError):
    """Invalid, duplicate or unformattable macro."""


def rel(p: Path) -> str:
    return Path(p).resolve().relative_to(REPO).as_posix()


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ----------------------------------------------------------------------------------------------- sources
class Sources:
    """Loads result files on demand and remembers every file used (for provenance)."""

    def __init__(self, root: Path = RUNS):
        self.root = Path(root)
        self.used: dict[str, str] = {}
        self._cache: dict[str, Any] = {}

    def path(self, relpath: str) -> Path:
        p = self.root / relpath
        if not p.is_file():
            raise MissingStatistic(f"source file not found: {rel(p) if p.is_absolute() else p}")
        self.used[rel(p)] = sha256(p)
        return p

    def json(self, relpath: str) -> "JsonSource":
        if relpath not in self._cache:
            self._cache[relpath] = JsonSource(rel(self.path(relpath)), json.loads(self.path(relpath).read_text()))
        return self._cache[relpath]

    def stats(self, relpath: str) -> "StatsSource":
        key = "stats:" + relpath
        if key not in self._cache:
            d = json.loads(self.path(relpath).read_text())
            recs = d["records"] if isinstance(d, dict) else d
            ids = [r["id"] for r in recs]
            dup = {i for i in ids if ids.count(i) > 1}
            if dup:
                raise MacroError(f"duplicate record ids in {relpath}: {sorted(dup)}")
            self._cache[key] = StatsSource(rel(self.path(relpath)), {r["id"]: r for r in recs})
        return self._cache[key]

    def csv(self, relpath: str) -> "CsvSource":
        key = "csv:" + relpath
        if key not in self._cache:
            with self.path(relpath).open(newline="", encoding="utf-8") as h:
                self._cache[key] = CsvSource(rel(self.path(relpath)), list(csv.DictReader(h)))
        return self._cache[key]

    def text(self, relpath: str) -> "TextSource":
        key = "text:" + relpath
        if key not in self._cache:
            self._cache[key] = TextSource(rel(self.path(relpath)), self.path(relpath).read_text(encoding="utf-8"))
        return self._cache[key]


@dataclass
class JsonSource:
    name: str
    data: Any

    def get(self, path: "str | tuple") -> Any:
        """path: 'a.b.c' or a tuple of keys (for keys that contain dots)."""
        dotted = path if isinstance(path, str) else ".".join(path)
        cur = self.data
        for part in (path.split(".") if isinstance(path, str) else path):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
                cur = cur[int(part)]
            else:
                raise MissingStatistic(f"{self.name}: key '{dotted}' not found (stopped at '{part}')")
        if cur is None:
            raise MissingStatistic(f"{self.name}: key '{dotted}' is null")
        return cur

    def ref(self, path: "str | tuple") -> str:
        return f"{self.name}#" + (path if isinstance(path, str) else "/".join(path))


@dataclass
class StatsSource:
    name: str
    records: dict

    def rec(self, rid: str) -> dict:
        if rid not in self.records:
            raise MissingStatistic(f"{self.name}: record '{rid}' not found")
        return self.records[rid]

    def ref(self, rid: str) -> str:
        return f"{self.name}#{rid}"


@dataclass
class CsvSource:
    name: str
    rows: list

    def row(self, **where) -> dict:
        hits = [r for r in self.rows if all(r.get(k) == v for k, v in where.items())]
        if len(hits) != 1:
            raise MissingStatistic(f"{self.name}: expected exactly 1 row where {where}, found {len(hits)}")
        return hits[0]

    def where(self, **where) -> list:
        return [r for r in self.rows if all(r.get(k) == v for k, v in where.items())]

    def ref(self, **where) -> str:
        return f"{self.name}[" + ", ".join(f"{k}={v}" for k, v in where.items()) + "]"


@dataclass
class TextSource:
    name: str
    text: str

    def count(self, pattern: str) -> int:
        n = len(re.findall(pattern, self.text, flags=re.M))
        if n == 0:
            raise MissingStatistic(f"{self.name}: pattern {pattern!r} not found")
        return n


def num(v: Any, what: str = "value") -> float:
    """Parse a numeric cell strictly (CSV strings, JSON numbers). Empty or non-numeric raises."""
    if v is None or (isinstance(v, str) and v.strip() == ""):
        raise MissingStatistic(f"{what}: empty value")
    try:
        return float(v)
    except (TypeError, ValueError) as e:
        raise MissingStatistic(f"{what}: not numeric: {v!r}") from e


def as_int(v: Any, what: str = "value") -> int:
    f = num(v, what)
    if f != int(f):
        raise MacroError(f"{what}: expected an integer count, got {v!r}")
    return int(f)


def parse_ci(s: str, what: str) -> tuple[float, float]:
    """Parse '[a, b]' or 'a-b' interval strings used in the committed CSVs."""
    m = re.fullmatch(r"\s*\[?\s*(-?[\d.]+)\s*(?:,|-)\s*(-?[\d.]+)\s*\]?\s*", str(s))
    if not m:
        raise MissingStatistic(f"{what}: cannot parse interval {s!r}")
    return float(m.group(1)), float(m.group(2))


# ----------------------------------------------------------------------------------------------- formatting
def _dec(x: float) -> Decimal:
    return Decimal(repr(float(x)))


def round_half_up(x: float, dp: int) -> str:
    q = Decimal(1).scaleb(-dp)
    d = _dec(x).quantize(q, rounding=ROUND_HALF_UP)
    if d == 0:
        d = abs(d)  # never print "-0.0"
    return format(d, "f")


def auto_dp(x: float) -> int:
    """Default decimals for a percentage: 1 at >= 1 %, 2 below 1 %, 3 below 0.1 %."""
    a = abs(float(x))
    if a == 0 or a >= 1:
        return 1
    if a >= 0.1:
        return 2
    return 3


def fmt_count(n: Any) -> str:
    """Integer with LaTeX-safe thousands separators: 1{,}622{,}117 (renders as 1,622,117 in text and math)."""
    i = as_int(n, "count")
    return f"{i:,}".replace(",", "{,}")


def fmt_pct(x: float, dp: int | None = None) -> str:
    return round_half_up(x, auto_dp(x) if dp is None else dp)


def fmt_num(x: float, dp: int) -> str:
    s = round_half_up(x, dp)
    whole, _, frac = s.partition(".")
    neg = whole.startswith("-")
    whole = f"{int(whole.lstrip('-')):,}".replace(",", "{,}")
    return ("-" if neg else "") + whole + (("." + frac) if frac else "")


def fmt_ci(lo: float, hi: float, dp: int) -> str:
    return f"{round_half_up(lo, dp)}--{round_half_up(hi, dp)}"


_TEX_ESC = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
            "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex_escape(s: str) -> str:
    return "".join(_TEX_ESC.get(c, c) for c in str(s))


# ----------------------------------------------------------------------------------------------- names
_WORDS = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
          "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen", "Twenty"]


def _numword(m: re.Match) -> str:
    n = int(m.group(0))
    if n < len(_WORDS):
        return _WORDS[n]
    return "".join(_WORDS[int(d)] for d in m.group(0))


def camel(s: str) -> str:
    """'tool_preapproval' -> 'ToolPreapproval'; 'T10' -> 'TTen'; 'V3.1' -> 'VThreeOne'. Letters only."""
    s = re.sub(r"\d+", lambda m: " " + _numword(m) + " ", str(s))
    parts = re.split(r"[^A-Za-z]+", s)
    out = "".join(p[:1].upper() + p[1:] for p in parts if p)
    if not out:
        raise MacroError(f"cannot build a macro name from {s!r}")
    return out


NAME_RX = re.compile(r"^[A-Za-z]{2,80}$")
# Common LaTeX/package commands a generated name must never shadow (\newcommand would also fail at compile time).
RESERVED = {"Huge", "LARGE", "Large", "large", "Alph", "Roman", "Delta", "Gamma", "Pi", "Sigma", "Rightarrow",
            "TeX", "LaTeX", "Ref", "Cite", "Url", "Pct", "CI", "toolname"}


# ----------------------------------------------------------------------------------------------- registry
@dataclass
class Macro:
    name: str
    formatted: str
    raw: Any
    kind: str                 # count | pct | ci | number | text | interval_bound
    section: str
    population: str
    meaning: str
    denominator: str
    source: str
    unit: str = ""
    weighting: str = ""
    note: str = ""


@dataclass
class Registry:
    macros: list = field(default_factory=list)
    _names: set = field(default_factory=set)
    section: str = ""

    def begin(self, section: str) -> None:
        self.section = section

    def add(self, name: str, formatted: str, raw: Any, kind: str, *, population: str, meaning: str,
            denominator: str = "", source: str, unit: str = "", weighting: str = "", note: str = "") -> Macro:
        if not NAME_RX.match(name):
            raise MacroError(f"invalid LaTeX macro name: {name!r} (letters only, 2-80 characters)")
        if name in RESERVED:
            raise MacroError(f"macro name {name!r} would shadow a LaTeX command")
        if name in self._names:
            raise MacroError(f"duplicate macro name: \\{name}")
        if formatted is None or str(formatted).strip() == "":
            raise MacroError(f"\\{name}: empty formatted value")
        if not source:
            raise MacroError(f"\\{name}: no source given")
        if kind != "text" and re.search(r"[A-Za-z]", re.sub(r"\{,\}", "", str(formatted)).replace("--", "")):
            raise MacroError(f"\\{name}: numeric macro contains letters: {formatted!r}")
        m = Macro(name, str(formatted), raw, kind, self.section, population, meaning, denominator, source, unit,
                  weighting, note)
        self.macros.append(m)
        self._names.add(name)
        return m

    # convenience -----------------------------------------------------------------------------------
    def count(self, name: str, n: Any, **kw) -> Macro:
        return self.add(name, fmt_count(n), as_int(n, name), "count", **kw)

    def pct(self, name: str, x: Any, dp: int | None = None, **kw) -> Macro:
        x = num(x, name)
        return self.add(name, fmt_pct(x, dp), x, "pct", **kw)

    def number(self, name: str, x: Any, dp: int, **kw) -> Macro:
        x = num(x, name)
        return self.add(name, fmt_num(x, dp), x, "number", **kw)

    def text(self, name: str, s: str, **kw) -> Macro:
        return self.add(name, tex_escape(s), s, "text", **kw)

    def ci(self, base: str, lo: Any, hi: Any, dp: int, **kw) -> None:
        lo, hi = num(lo, base + "CILow"), num(hi, base + "CIHigh")
        if lo > hi:
            raise MacroError(f"\\{base}CI: lower bound {lo} > upper bound {hi}")
        meaning = kw.pop("meaning")
        self.add(base + "CI", fmt_ci(lo, hi, dp), [lo, hi], "ci", meaning="95% CI of " + meaning, **kw)
        self.add(base + "CILow", round_half_up(lo, dp), lo, "interval_bound", meaning="95% CI lower bound of " + meaning,
                 **kw)
        self.add(base + "CIHigh", round_half_up(hi, dp), hi, "interval_bound",
                 meaning="95% CI upper bound of " + meaning, **kw)

    def proportion(self, base: str, k: Any, n: Any, *, pct: Any = None, ci: tuple | None = None, ci_method: str = "",
                   count: bool = True, dp: int | None = None, check_tol: float = 0.0011, **kw) -> float:
        """Define <base>Pct (+ <base>Count, + <base>CI/CILow/CIHigh). Recomputes the percentage from k/n when both
        are given and checks it against the stored pct (tolerance covers 3-decimal storage)."""
        kk, nn = num(k, base + " numerator"), num(n, base + " denominator")
        if nn <= 0:
            raise MacroError(f"\\{base}: non-positive denominator {n!r}")
        x = 100.0 * kk / nn
        if pct is not None and abs(x - num(pct, base)) > check_tol:
            raise MacroError(f"\\{base}: stored pct {pct} disagrees with {k}/{n} = {x:.4f}")
        d = auto_dp(x) if dp is None else dp
        meaning = kw.pop("meaning")
        self.add(base + "Pct", fmt_pct(x, d), x, "pct", meaning=meaning + " (%)", **kw)
        if count:
            self.add(base + "Count", fmt_count(kk), as_int(kk, base), "count", meaning=meaning + " (count)", **kw)
        if ci is not None:
            self.ci(base, ci[0], ci[1], d, meaning=meaning + (f" [{ci_method}]" if ci_method else ""), **kw)
        return x

    def stated_pct(self, base: str, pct: Any, *, ci: tuple | None = None, ci_method: str = "", dp: int | None = None,
                   **kw) -> float:
        """A percentage stored without a usable numerator (weighted estimates)."""
        x = num(pct, base)
        d = auto_dp(x) if dp is None else dp
        meaning = kw.pop("meaning")
        self.add(base + "Pct", fmt_pct(x, d), x, "pct", meaning=meaning + " (%)", **kw)
        if ci is not None:
            self.ci(base, ci[0], ci[1], d, meaning=meaning + (f" [{ci_method}]" if ci_method else ""), **kw)
        return x

    def from_record(self, base: str, st: StatsSource, rid: str, *, population: str, meaning: str, denominator: str,
                    count: bool = True, dp: int | None = None, **kw) -> float:
        r = st.rec(rid)
        ci = (r["ci_low"], r["ci_high"]) if r.get("ci_low") is not None and r.get("ci_high") is not None else None
        weighted = r.get("weighting") not in (None, "none", "repository-level")
        if r.get("numerator") is None or r.get("denominator") in (None, 0):
            return self.stated_pct(base, r["pct"], ci=ci, ci_method=r.get("ci_method") or "", dp=dp,
                                   population=population, meaning=meaning, denominator=denominator,
                                   source=st.ref(rid), unit=r.get("unit", ""), weighting=r.get("weighting", ""), **kw)
        return self.proportion(base, r["numerator"], r["denominator"], pct=r.get("pct"), ci=ci,
                               ci_method=r.get("ci_method") or "", count=count and not weighted, dp=dp,
                               population=population, meaning=meaning, denominator=denominator, source=st.ref(rid),
                               unit=r.get("unit", ""), weighting=r.get("weighting", ""), **kw)


# ----------------------------------------------------------------------------------------------- writers
HEADER = """\
% =====================================================================================================
% results_macros.tex -- GENERATED FILE. DO NOT EDIT THE NUMBERS BY HAND.
% Every value below is computed from saved experiment outputs by
%   results/skillguard_runs/paper/generate_macros.py
% Regenerate everything (macros, tables, figure copies) from the repository root with
%   .venv/bin/python -I results/skillguard_runs/paper/build_paper_package.py
% Conventions:
%   * ...Pct macros hold the number only; write the percent sign yourself: \\FullPrimaryReviewablePct\\%
%   * ...CI macros hold "low--high" (en dash), in the same units and decimals as the matching ...Pct
%   * counts use {,} as thousands separator (renders as 1,622,117 in text and math mode)
%   * a macro followed by a word needs {} or a control space: \\FullPrimarySkills{} skills
%   * populations are never mixed: the prefix names the population (see MACRO_REFERENCE.md)
% Raw (unrounded) values and full provenance: macros.json / macros.csv next to this file.
% =====================================================================================================
"""


def render_tex(reg: Registry, inputs: dict[str, str]) -> str:
    lines = [HEADER, "% Input files (sha256):"]
    lines += [f"%   {p}  {h}" for p, h in sorted(inputs.items())]
    lines.append("")
    section = None
    for m in reg.macros:
        if m.section != section:
            section = m.section
            lines += ["", f"% ---- {section} " + "-" * max(4, 96 - len(section))]
        raw = m.raw if not isinstance(m.raw, float) else repr(m.raw)
        lines.append(f"\\newcommand{{\\{m.name}}}{{{m.formatted}}}% raw={raw} | {m.source}")
    lines.append("")
    return "\n".join(lines)


def macro_rows(reg: Registry) -> list[dict]:
    return [{"name": "\\" + m.name, "formatted": m.formatted, "raw": m.raw, "kind": m.kind, "section": m.section,
             "population": m.population, "meaning": m.meaning, "denominator": m.denominator, "unit": m.unit,
             "weighting": m.weighting, "source": m.source, "note": m.note} for m in reg.macros]


def write_csv(path: Path, rows: Iterable[dict]) -> None:
    rows = list(rows)
    with path.open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
