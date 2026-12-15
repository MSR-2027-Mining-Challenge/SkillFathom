"""Validation tests for the paper results pipeline (results/skillguard_runs/paper).

Run from the repository root:

    .venv/bin/python -m unittest tests.test_paper_results -v

* FormattingTests: rounding, thousands separators, intervals, escaping and macro names.
* RegistryTests: duplicate, invalid and inconsistent macros are rejected.
* MissingInputTests: removing a statistic from a temporary copy of the inputs makes generation fail loudly.
* GeneratedOutputTests: the generated .tex, tables and manuscript figures are well formed, deterministic, match the
  committed export, keep populations apart, and tables use only defined macros and \\toolname.
* FigureTests: every printed figure value equals its macro's formatted value, the manuscript figures carry the file
  names the Overleaf project expects, they are kept apart from the supplementary collection, and the held-out recall
  family counts reproduce the stored overall recall.
Nothing outside temporary folders is written.
"""

import csv
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "results/skillguard_runs/paper"
sys.path.insert(0, str(PAPER))

import build_paper_package  # noqa: E402
import generate_figures  # noqa: E402
import generate_macros  # noqa: E402
import generate_tables  # noqa: E402
import macro_specs  # noqa: E402
import paperlib  # noqa: E402
import verify_stats  # noqa: E402
from paperlib import (MacroError, MissingStatistic, Registry, Sources, camel, fmt_ci, fmt_count, fmt_num,  # noqa: E402
                      fmt_pct, tex_escape)

EXPORT = PAPER / "overleaf_export"
DEF_RX = re.compile(r"^\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}% raw=.* \| .+$")


def build_registry():
    S = Sources()
    return macro_specs.build(S), S


class FormattingTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(fmt_count(1622117), "1{,}622{,}117")
        self.assertEqual(fmt_count(999), "999")
        self.assertEqual(fmt_count(1000.0), "1{,}000")
        with self.assertRaises(MacroError):
            fmt_count(10.5)

    def test_percent_rounding_half_up_and_auto_decimals(self):
        self.assertEqual(fmt_pct(14.474479954), "14.5")
        self.assertEqual(fmt_pct(1.65), "1.7")       # binary round() would give 1.6
        self.assertEqual(fmt_pct(0.828), "0.83")
        self.assertEqual(fmt_pct(0.0585), "0.059")
        self.assertEqual(fmt_pct(0.0), "0.0")
        self.assertEqual(fmt_pct(87.85, 0), "88")
        self.assertEqual(fmt_pct(-0.04, 1), "0.0")    # never "-0.0"

    def test_numbers_and_intervals(self):
        self.assertEqual(fmt_num(16458.6, 1), "16{,}458.6")
        self.assertEqual(fmt_num(2.4398, 2), "2.44")
        self.assertEqual(fmt_ci(13.949, 15.053, 1), "13.9--15.1")

    def test_escape(self):
        self.assertEqual(tex_escape("a & b_c 50% #1 {x} ~ ^ $"),
                         r"a \& b\_c 50\% \#1 \{x\} \textasciitilde{} \textasciicircum{} \$")

    def test_camel(self):
        self.assertEqual(camel("tool_preapproval"), "ToolPreapproval")
        self.assertEqual(camel("T10"), "TTen")
        self.assertEqual(camel("V3.1"), "VThreeOne")
        self.assertEqual(camel("T2 Sub 8"), "TTwoSubEight")
        self.assertTrue(paperlib.NAME_RX.match(camel("error:IndexError 2026")))


class RegistryTests(unittest.TestCase):
    def kw(self):
        return dict(population="p", meaning="m", source="s")

    def test_duplicate_rejected(self):
        R = Registry()
        R.count("SomeCount", 3, **self.kw())
        with self.assertRaises(MacroError):
            R.count("SomeCount", 4, **self.kw())

    def test_invalid_names_rejected(self):
        R = Registry()
        for bad in ("Has1Digit", "under_score", "x", "Pct", "toolname", "with space"):
            with self.assertRaises(MacroError, msg=bad):
                R.count(bad, 1, **self.kw())

    def test_numeric_macro_cannot_hold_text(self):
        with self.assertRaises(MacroError):
            Registry().add("BadValue", "12 skills", 12, "count", **self.kw())

    def test_interval_order(self):
        with self.assertRaises(MacroError):
            Registry().ci("Bad", 5, 4, 1, **self.kw())

    def test_stored_pct_must_match_counts(self):
        with self.assertRaises(MacroError):
            Registry().proportion("Bad", 10, 100, pct=12.0, **self.kw())

    def test_source_required(self):
        with self.assertRaises(MacroError):
            Registry().add("NoSource", "1", 1, "count", population="p", meaning="m", source="")


class MissingInputTests(unittest.TestCase):
    """Copy every input file into a temporary tree, break one, and expect a loud failure."""

    @classmethod
    def setUpClass(cls):
        _, S = build_registry()
        cls.inputs = sorted(S.used)
        cls.tmp = Path(tempfile.mkdtemp(prefix="paper_inputs_"))
        for relp in cls.inputs:
            dst = cls.tmp / relp
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relp, dst)
        cls.runs = cls.tmp / "results/skillguard_runs"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def copy_tree(self):
        d = Path(tempfile.mkdtemp(prefix="paper_case_"))
        shutil.copytree(self.tmp, d, dirs_exist_ok=True)
        self.addCleanup(shutil.rmtree, d, True)
        return d / "results/skillguard_runs"

    def build_from(self, runs):
        old = paperlib.REPO
        paperlib.REPO = runs.parents[1].resolve()  # rel() must resolve inside the temporary tree
        try:
            return macro_specs.build(Sources(runs))
        finally:
            paperlib.REPO = old

    def test_intact_copy_builds(self):
        self.assertGreater(len(self.build_from(self.runs).macros), 1000)

    def test_missing_record_raises(self):
        runs = self.copy_tree()
        p = runs / macro_specs.STATS
        d = json.loads(p.read_text())
        d["records"] = [r for r in d["records"] if r["id"] != "prev.agent_specific"]
        p.write_text(json.dumps(d))
        with self.assertRaisesRegex(MissingStatistic, "prev.agent_specific"):
            self.build_from(runs)

    def test_missing_file_raises(self):
        runs = self.copy_tree()
        (runs / "heldout_v33/summary.json").unlink()
        with self.assertRaisesRegex(MissingStatistic, "heldout_v33/summary.json"):
            self.build_from(runs)

    def test_empty_csv_cell_raises(self):
        runs = self.copy_tree()
        p = runs / macro_specs.TAB / "by_stratum.csv"
        lines = p.read_text().splitlines()
        cells = lines[1].split(",")
        cells[3] = ""            # any_pct of the first stratum
        lines[1] = ",".join(cells)
        p.write_text("\n".join(lines) + "\n")
        with self.assertRaises(MissingStatistic):
            self.build_from(runs)

    def test_inconsistent_pct_raises(self):
        runs = self.copy_tree()
        p = runs / macro_specs.STATS
        d = json.loads(p.read_text())
        for r in d["records"]:
            if r["id"] == "prev.general":
                r["pct"] = r["pct"] + 0.5
        p.write_text(json.dumps(d))
        with self.assertRaisesRegex(MacroError, "FullPrimaryGeneral"):
            self.build_from(runs)


    def test_tampered_recall_table_raises(self):
        runs = self.copy_tree()
        p = runs / "heldout_v33/tables/recall_audit.csv"
        with p.open(newline="", encoding="utf-8") as h:
            rows = list(csv.DictReader(h))
        i = next(k for k, r in enumerate(rows) if r["security_relevance"] in ("concerning", "reviewable")
                 and r["found_cisco"] == "False")
        rows[i]["found_cisco"] = "True"
        with p.open("w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        with self.assertRaisesRegex(MacroError, "recall"):
            self.build_from(runs)


class GeneratedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out1 = Path(tempfile.mkdtemp(prefix="paper_out1_"))
        cls.out2 = Path(tempfile.mkdtemp(prefix="paper_out2_"))
        cls.reg = generate_macros.generate(cls.out1)
        generate_macros.generate(cls.out2)
        S = Sources()
        cls.tables = generate_tables.generate(macro_specs.build(S), S, cls.out1 / "tables")
        generate_tables.generate(macro_specs.build(Sources()), Sources(), cls.out2 / "tables")
        cls.figures = generate_figures.generate(cls.reg, Sources(), cls.out1)
        generate_figures.generate(macro_specs.build(Sources()), Sources(), cls.out2)
        cls.tex = (cls.out1 / "results_macros.tex").read_text(encoding="utf-8")
        cls.names = {m.name for m in cls.reg.macros}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out1, ignore_errors=True)
        shutil.rmtree(cls.out2, ignore_errors=True)

    def test_every_line_is_a_definition_or_comment(self):
        names = []
        for line in self.tex.splitlines():
            if not line or line.startswith("%"):
                continue
            m = DEF_RX.match(line)
            self.assertIsNotNone(m, f"malformed line: {line[:120]}")
            names.append(m.group(1))
            value = m.group(2)
            self.assertEqual(value.count("{"), value.count("}"), f"unbalanced braces in \\{m.group(1)}")
            stripped = re.sub(r"\\[&%$#_{}]|\\text\w+\{\}|\{,\}", "", value)
            self.assertNotRegex(stripped, r"[&%$#_^~]", f"unescaped special character in \\{m.group(1)}: {value}")
        self.assertEqual(len(names), len(set(names)), "duplicate macro definitions")
        self.assertEqual(len(names), len(self.reg.macros))

    def test_provenance_and_warning(self):
        self.assertIn("GENERATED FILE. DO NOT EDIT THE NUMBERS BY HAND", self.tex)
        self.assertIn("results/skillguard_runs/fulldataset_v33/analysis/stats.json", self.tex)
        self.assertNotIn(str(ROOT), self.tex, "absolute local path in generated output")

    def test_deterministic(self):
        for p in sorted(self.out1.rglob("*")):
            if p.is_file():
                q = self.out2 / p.relative_to(self.out1)
                self.assertEqual(p.read_bytes(), q.read_bytes(), f"non-deterministic output: {p.name}")

    def test_committed_export_is_current(self):
        # Rendered figures (PDF/PNG) depend on the local fonts and renderer, so their bytes differ between
        # machines even when the plotted values are identical; MANIFEST.json records those bytes' hashes.
        # The plotted values themselves are compared through figure_data/*.csv, which must match exactly.
        rendered = {".pdf", ".png"}
        for p in sorted(self.out1.rglob("*")):
            if p.is_file():
                committed = EXPORT / p.relative_to(self.out1)
                self.assertTrue(committed.is_file(), f"missing from export: {committed}")
                if p.suffix in rendered or p.name == "MANIFEST.json":
                    continue
                self.assertEqual(p.read_bytes(), committed.read_bytes(),
                                 f"stale export file {p.relative_to(self.out1)}: run build_paper_package.py")

    def test_raw_values_match_formatted(self):
        rows = json.loads((self.out1 / "macros.json").read_text())["macros"]
        for r in rows:
            if r["kind"] == "pct":
                d = len(r["formatted"].split(".")[1]) if "." in r["formatted"] else 0
                self.assertEqual(paperlib.round_half_up(r["raw"], d), r["formatted"], r["name"])
            elif r["kind"] == "count":
                self.assertEqual(fmt_count(r["raw"]), r["formatted"], r["name"])

    def test_headline_values_recomputed_independently(self):
        st = {r["id"]: r for r in json.loads((ROOT / "results/skillguard_runs" / macro_specs.STATS).read_text())["records"]}
        rows = {r["name"]: r for r in json.loads((self.out1 / "macros.json").read_text())["macros"]}
        for name, rid in [("\\FullPrimaryReviewablePct", "prev.any_reviewable"),
                          ("\\FullNonCorpusReviewablePct", "sens.V1.any"),
                          ("\\FullPrimaryAgentSpecificPct", "prev.agent_specific"),
                          ("\\FullPrimaryHighPriorityPct", "prev.high_priority")]:
            x = 100 * st[rid]["numerator"] / st[rid]["denominator"]
            self.assertAlmostEqual(rows[name]["raw"], x, places=9)
        self.assertEqual(rows["\\FullPrimarySkills"]["raw"], st["pop.primary.skills"]["numerator"])

    def test_populations_kept_apart(self):
        expected = {"Dataset": "GitSkills 1.0.0 release", "FullPrimary": "primary population",
                    "FullNonCorpus": "non-corpus", "FullCorpus": "research corpus", "Sample": "13k",
                    "Initial": "initial 1,000", "Extended": "extended 1,000", "Dev": "development",
                    "Heldout": "held-out", "Explore": "exploratory"}
        for m in self.reg.macros:
            prefix = next((p for p in sorted(expected, key=len, reverse=True) if m.name.startswith(p)), None)
            if prefix is None or m.name.startswith(("FullPrimaryMinus", "FullMinusSample", "ExploreProbe",
                                                    "SampleVsFull", "SampleInFull")):
                continue
            self.assertIn(expected[prefix], m.population, f"\\{m.name} has population {m.population!r}")

    def test_tables_use_defined_macros_and_toolname(self):
        allowed = {"toolname", "begin", "end", "centering", "footnotesize", "scriptsize", "caption", "label",
                   "setlength", "tabcolsep", "toprule", "midrule", "bottomrule", "par", "smallskip", "parbox",
                   "linewidth", "texttt", "textbf", "quad", "pm"}
        for name, body in self.tables.items():
            code = "\n".join(line for line in body.splitlines() if not line.startswith("%"))
            for cmd in re.findall(r"\\([A-Za-z]+)", code):
                self.assertTrue(cmd in self.names or cmd in allowed, f"{name}: unknown command \\{cmd}")
            visible = re.sub(r"\\[A-Za-z]+", "", code)  # macro names may contain tool codes; typeset text may not
            self.assertNotRegex(visible, r"SkillGuard|SkillFathom", f"{name}: hard-coded analyzer name")
        for name in ("tab_heldout_final.tex", "tab_heldout_prototypes.tex", "tab_skillmd_vs_full_folder.tex"):
            self.assertIn("\\toolname", self.tables[name])

    def test_final_and_prototype_comparisons_separate(self):
        final, proto = self.tables["tab_heldout_final.tex"], self.tables["tab_heldout_prototypes.tex"]
        self.assertNotIn("Proto", final)
        self.assertNotIn("Cisco", proto)
        self.assertNotIn("MalSkills", proto)

    def test_integration_guide_references_exist(self):
        guide = (EXPORT / "INTEGRATION_GUIDE.md").read_text(encoding="utf-8")
        code = "\n".join(re.findall(r"```latex\n(.*?)```", guide, flags=re.S))  # macros used in the examples
        refs = set(re.findall(r"\\((?:Dataset|Full|Sample|Initial|Extended|Dev|Heldout|Explore)[A-Za-z]+)", code))
        self.assertGreater(len(refs), 20)
        self.assertEqual(sorted(refs - self.names), [], "guide references undefined macros")

    def test_manuscript_figures_written(self):
        self.assertEqual(self.figures, generate_figures.MANUSCRIPT)
        for n in self.figures:
            for sub, ext in build_paper_package.MANUSCRIPT_DIRS.items():
                self.assertTrue((self.out1 / sub / f"{n}{ext}").is_file(), f"missing {sub}/{n}{ext}")
        for n in generate_figures.OPTIONAL:
            for sub, ext in build_paper_package.MANUSCRIPT_DIRS.items():
                self.assertTrue((self.out1 / generate_figures.SUPPLEMENTARY_DIR / sub / f"{n}{ext}").is_file(), n)
                self.assertFalse((self.out1 / sub / f"{n}{ext}").exists(), f"optional {n} in the manuscript set")

    def test_overleaf_file_names(self):
        # fixed by the Overleaf project; changing them breaks \includegraphics there
        self.assertEqual(generate_figures.MANUSCRIPT, [
            "fig_category_prevalence_full", "fig_agent_behavior_prevalence", "fig_evidence_location_full",
            "fig_scanner_detection_gap", "fig_prevalence_by_composition_full", "fig_skillmd_vs_full_folder"])

    def test_recall_families_reproduce_overall_recall(self):
        s = json.loads((ROOT / "results/skillguard_runs/heldout_v33/summary.json").read_text())
        rf = macro_specs.recall_families(Sources())
        total = rf["counts"]["All"]
        self.assertEqual(total["n"], s["recall_audit"]["skillguard_v3.3"]["n"])
        for code, key in macro_specs.RECALL_TOOLS:
            self.assertEqual(total[code], s["recall_audit"][key]["found"], code)
        self.assertLessEqual(total["any"], s["recall_audit"]["any_tool"]["found"])
        rows = {code: kind for code, _, _, kind in rf["rows"]}
        parts = [c for c, k in rows.items() if k in ("agent", "general")]
        self.assertEqual(sum(rf["counts"][c]["n"] for c in parts), total["n"])
        for c in parts:   # agent-specific families always on their own row; pooled general rows only when small
            if rows[c] == "general" and c != "OtherFamilies":
                self.assertGreaterEqual(rf["counts"][c]["n"], macro_specs.RECALL_MIN_ROW)
        self.assertEqual([c for c, k in rows.items() if k == "agent"], ["TOne", "TTwo", "TThree"])

    def test_figure_labels_equal_macros(self):
        rows = {m.name: m for m in self.reg.macros}
        sup = generate_figures.SUPPLEMENTARY_DIR
        for n in self.figures + [f"{sup}/{o}" for o in generate_figures.OPTIONAL]:
            d, _, base = n.rpartition("/")
            with open(self.out1 / d / "figure_data" / f"{base}.csv", newline="", encoding="utf-8") as f:
                data = list(csv.DictReader(f))
            self.assertTrue(data, n)
            for r in data:
                if r["macro"]:
                    m = rows[r["macro"].lstrip("\\")]
                    self.assertEqual(r["label"], m.formatted.replace("{,}", ","), f"{n}: {r['element']}")
                    if isinstance(m.raw, str):
                        self.assertEqual(r["raw"], m.raw)
                    else:
                        self.assertAlmostEqual(float(r["raw"]), float(m.raw), places=9)
                else:
                    self.assertTrue(r["source"], f"{n}: {r['element']} has neither a macro nor a source")
                self.assertNotIn("SkillGuard", r["element"] + r["label"])

    def test_verification_has_no_errors(self):
        V = verify_stats.run()
        errors = [c for c in V.checks if c.status == "error"]
        self.assertEqual(errors, [])


class FigureExportTests(unittest.TestCase):
    """The committed export keeps the selected manuscript figures apart from the supplementary collection."""

    def stems(self, d):
        return sorted(p.stem for p in (EXPORT / d).iterdir() if p.is_file())

    def test_manuscript_folders_hold_only_the_selected_figures(self):
        for sub in build_paper_package.MANUSCRIPT_DIRS:
            self.assertEqual(self.stems(sub), sorted(generate_figures.MANUSCRIPT), sub)

    def test_supplementary_collection_complete_and_separate(self):
        collection = build_paper_package.supplementary_collection()
        expected = sorted(collection + generate_figures.OPTIONAL)
        sup = build_paper_package.SUPPLEMENTARY
        for sub in ("figures", "previews"):
            self.assertEqual(self.stems(f"{sup}/{sub}"), expected)
        self.assertEqual(self.stems(f"{sup}/figure_data"), sorted(generate_figures.OPTIONAL))
        # every candidate is exported once: in supplementary/, or replaced by the refined manuscript figure of that name
        for n in build_paper_package.candidate_figures():
            self.assertTrue((n in collection) != (n in generate_figures.MANUSCRIPT), n)
        self.assertEqual(set(self.stems(f"{sup}/figures")) & set(self.stems("figures")), set())

    def test_supplementary_copies_match_sources(self):
        for n in build_paper_package.supplementary_collection():
            for ext, sub in (("pdf", "figures"), ("png", "previews")):
                self.assertEqual((EXPORT / build_paper_package.SUPPLEMENTARY / sub / f"{n}.{ext}").read_bytes(),
                                 (build_paper_package.FIG_SRC / f"{n}.{ext}").read_bytes(), n)

    def test_manifest_lists_every_file(self):
        man = json.loads((EXPORT / "MANIFEST.json").read_text())["files"]
        files = {p.relative_to(EXPORT).as_posix() for p in EXPORT.rglob("*")
                 if p.is_file() and p.name != "MANIFEST.json"}
        self.assertEqual(set(man), files)


if __name__ == "__main__":
    unittest.main()
