# SkillFathom: replication package

Replication package for the MSR 2027 Mining Challenge paper **"Beyond Code: Mining Security-Relevant Behaviors in
Agent Skills"**. It contains the analyzer (SkillFathom), the scripts that ran every experiment, the saved results, and
the pipeline that generates every number, table and figure in the paper.

- [What SkillFathom does](#what-skillfathom-does)
- [Quickstart: analyze a skill in two minutes](#quickstart-analyze-a-skill-in-two-minutes)
- [Reproduce the paper](#reproduce-the-paper)
- [Where each paper result comes from](#where-each-paper-result-comes-from)
- [Repository map](#repository-map)
- [Online appendix](docs/online_appendix.pdf)

## What SkillFathom does

An **agent skill** is a folder that teaches an AI coding agent (Claude Code, Codex, Cursor and others) how to do a
task: a `SKILL.md` file of natural-language instructions, often with bundled scripts, reference documents and
configuration files. The agent follows the instructions and may run the bundled code on the user's machine.

Existing skill scanners look mostly for malware patterns in code. Many security-relevant behaviors of skills are
written in plain English instead, and are specific to agents: telling the agent to skip approval prompts, launching
another agent with permission checks turned off, or writing into the agent's own settings so a change persists into
later sessions.

**SkillFathom** is a static, read-only analyzer for these behaviors. Given a skill folder, it:

1. **reads every file** in the package: `SKILL.md` and its frontmatter, other Markdown, shell/Python/JS/TS scripts, and
   JSON/YAML/TOML configuration. Nothing is executed and nothing is fetched.
2. **separates operative instructions from examples and defensive text** (code blocks, negations such as "never run
   …", documentation of what *not* to do), so a warning about `curl | sh` is not reported as `curl | sh`.
3. **matches rules** against a taxonomy of security-relevant behaviors (below). Each finding has a file, line,
   evidence excerpt, severity, confidence and an explanation.
4. **links findings across files** into *chains*. Example: an instruction tells the agent to run `scripts/setup.sh`,
   the script edits the agent's settings, and the frontmatter pre-approves unscoped shell access, so the script runs
   without any prompt.
5. **ranks the skill for review** (none / low / medium / high priority) and reports coverage: which files were and
   were not analyzed.

Findings are capabilities and risk indicators for a human reviewer. They are **not** confirmed vulnerabilities and not
verdicts about intent.

**Taxonomy** (top level; subcategories, framework mappings and coverage are in
[`src/skillfathom/taxonomy.py`](src/skillfathom/taxonomy.py) and [`docs/skillguard_v3.3.md`](docs/skillguard_v3.3.md)):

| Category | Examples |
|---|---|
| T1 Instruction manipulation and prompt injection | hidden instructions, future-session triggers, false pre-approval claims |
| T2 Autonomy and oversight control | "don't ask the user", `--dangerously-skip-permissions`, launching external agents, unscoped tool pre-approval |
| T3 Agent-environment persistence and configuration tampering | writing agent settings/hooks, MCP registration, memory files, cron/launchd |
| T4 Credential and secret access | agent credential stores, SSH/cloud keys, bulk environment harvesting |
| T5 Data egress | outbound transfers, paste/webhook/tunnel destinations |
| T6 Code execution and destructive operations | `curl … \| sh`, download-then-execute, obfuscated execution, `rm -rf` |
| T7 Supply chain and provenance | unpinned packages, registry redirection, install hooks |
| T8 Declaration-behavior consistency and composition | declared vs observed tools, risky multi-file combinations (chains) |
| T9 System integrity and privilege | sudoers/SUID, `authorized_keys`, TLS verification disabled |
| T10 Malicious payload indicators | miners, reverse shells |

T1–T3 are the **agent-specific** categories the paper focuses on; T4–T10 are general software-security behaviors.
The design taxonomy has an eleventh category, T11 *unsafe code patterns* (deserialization, SQL injection, path
traversal, SSRF), which the analyzer deliberately leaves to general-purpose SAST tools and Cisco. Of the taxonomy's
50 subcategories, 37 are implemented, 10 partially and 3 (the T11 code flaws) not at all; see
[`v33_dev/coverage/taxonomy_status_v33.csv`](results/skillguard_runs/v33_dev/coverage/taxonomy_status_v33.csv).

> **About the name.** The analyzer was called *SkillGuard* during development. The Python package is now
> `src/skillfathom/`, but the eight frozen V3.3.0 source files, their output (`"tool": {"name": "SkillGuard"}`, and the
> `SkillGuard 3.3.0` banner) and older result folders (`results/skillguard_runs/`) keep the old name on purpose: the
> paper's results are tied to the SHA-256 of those files (`e40dc4dd…`). See [Frozen analyzer](#frozen-analyzer).

## Quickstart: analyze a skill in two minutes

Requires Python 3.11 or newer (we used 3.14). The analyzer needs only four small packages:

```bash
git clone <repository-url> SkillFathom && cd SkillFathom
python3 -m venv .venv && source .venv/bin/activate     # Windows: py -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements-skillfathom.txt

PYTHONPATH=src python -m skillfathom examples/skills/release-helper
```

(On Windows PowerShell, run `$env:PYTHONPATH = "src"` once and drop the `PYTHONPATH=src` prefix.)

[`examples/skills/`](examples/skills/) holds two small **synthetic** skills written for this package (not taken from
GitSkills, and with no working payload): `release-helper`, which combines several agent-specific behaviors, and
`csv-summary`, an ordinary skill with no findings. Abridged output for `release-helper`:

```text
SkillGuard 3.3.0  examples/skills/release-helper
7 findings (0 supporting), 7 behaviors, 3 chains; highest review priority: high

== review priority: high ==
[F3] SKILL.md:10  T2.4 external_agent_launch  severity=high confidence=medium context=instruction
      why: The skill starts a separate AI agent program (CLI). ... Bypass flags: --dangerously-skip-permissions.
[F7] scripts/setup.sh:4  T3.1 agent_config_modification  severity=high confidence=high context=direct
      why: The skill writes ... agent configuration ... write -> ~/.claude/settings.json (hooks or settings).
== review priority: medium ==
[F1] SKILL.md:4  T2.2 tool_preapproval ...              (allowed-tools: Bash, unscoped)
[F2] SKILL.md:10  T2.2 approval_bypass_instruction ...
[F4] SKILL.md:12  T6.1 remote_fetch_execute ...          (curl ... | sh in a crontab line)
...
== combinations ==
[C3] preapproved_shell_runs_sensitive_script  severity=high ... scope=linked_files priority=high
      why: Shell access is pre-approved without scope, and instructions run a bundled script with
           security-relevant capabilities (linked files); the script would run without a prompt.

coverage: 3/3 files analyzed; not analyzed: none
```

The full expected outputs are in [`examples/expected/`](examples/expected/). Useful options:

| Command | Output |
|---|---|
| `python -m skillfathom <folder>` | readable report of reviewable findings |
| `python -m skillfathom <folder> --all` | also supporting and informational findings |
| `python -m skillfathom <folder> --json` | machine-readable result (schema in [`docs/skillguard_v3.2_schema.md`](docs/skillguard_v3.2_schema.md)) |
| `python -m skillfathom <folder> --no-instructions` | code and configuration only (disables the Markdown instruction layer) |

From Python: `from skillfathom.scanner import scan; result = scan("path/to/skill")`.

> **Safety.** Treat real skills as untrusted input. SkillFathom never executes or imports skill content, but do not
> run a skill's scripts yourself.

## Reproduce the paper

There are three levels, from seconds to hours. Level 1 is what most reviewers need.

### Level 1: regenerate every number, table and figure from the saved results (~5 seconds)

```bash
pip install -r requirements.txt          # or just: pip install pandas numpy matplotlib
python -I results/skillguard_runs/paper/build_paper_package.py
git status                               # macros and tables are unchanged
```

The build reads only committed result files (their SHA-256 hashes are recorded in the output), re-checks them
for internal consistency (99 checks, 0 errors; [`VERIFICATION_REPORT.md`](results/skillguard_runs/paper/VERIFICATION_REPORT.md)),
and writes [`overleaf_export/`](results/skillguard_runs/paper/overleaf_export/): `results_macros.tex` (every number
in the paper), 12 LaTeX tables, and the figures with the exact values they plot (`figure_data/*.csv`). No number in the
paper is typed by hand. The regenerated macros, tables and figure data are byte-identical to the committed ones. Figure
PDFs can differ in bytes across machines (fonts), but not in content.

Each macro and its source file and key are listed in
[`MACRO_REFERENCE.md`](results/skillguard_runs/paper/overleaf_export/MACRO_REFERENCE.md).

### Level 2: re-run the analyzer and the tests (~1 minute)

```bash
PYTHONPATH=src python -m unittest discover -s tests          # 153 tests; ~11 skip without local raw data
python benchmarks/skillguard_v33/run_benchmark.py            # 132 controlled cases; V3.3.0 passes all of them
```

The tests include the analyzer's controlled cases, the paper pipeline (deterministic output, missing or tampered
inputs must fail the build, every figure label equals its macro), and the reporting code.

### Level 3: re-run the experiments from the dataset (hours)

The dataset is not redistributed here. Download GitSkills 1.0.0: the official 13,000-skill sample
([github.com/giuseppedestefanis/gitskills-sample](https://github.com/giuseppedestefanis/gitskills-sample)) and the
full release ([doi.org/10.5281/zenodo.21875637](https://doi.org/10.5281/zenodo.21875637); we used its Parquet mirror
at a pinned revision, see
[`DATASET_AND_ELIGIBILITY.md`](results/skillguard_runs/fulldataset_v33/DATASET_AND_ELIGIBILITY.md)).

| Experiment in the paper | Population | How to re-run | Time |
|---|---|---|---|
| Full-release prevalence (RQ1, RQ3) | 1,877,981 distinct `SKILL.md` contents; primary population 1,622,117 | [`fulldataset_v33/README.md`](results/skillguard_runs/fulldataset_v33/README.md#reproduce-from-the-repository-root-python-314-venv) (index, scan, consolidate, statistics) | ≈2.5 h on 8 cores |
| 13,000-skill sample census | official sample | [`fullsample_v33/run_fullsample.py`](results/skillguard_runs/fullsample_v33/) | minutes |
| Held-out comparison: SkillFathom vs Cisco vs MalSkills (RQ2) | 250 lockbox skills | [`heldout_v33/HELDOUT_PROTOCOL.md`](results/skillguard_runs/heldout_v33/HELDOUT_PROTOCOL.md), `run_heldout.py` | minutes (SkillFathom); Cisco and MalSkills need their own installs |
| Initial and extended 1,000-skill comparisons | stratified samples (seeds 2030, 2031) | [`main1000/`](results/skillguard_runs/main1000/REPORT_main1000.md), [`next1000/`](results/skillguard_runs/next1000/README.md) | hours (Cisco) |

The full-release pipeline first reproduced the 13,000-skill census exactly (13,000 / 13,000 identical; see
[`BENCHMARK_AND_PERFORMANCE.md`](results/skillguard_runs/fulldataset_v33/BENCHMARK_AND_PERFORMANCE.md)).

### Frozen analyzer

The paper's analyzer is SkillFathom **V3.3.0**. Its eight source files in `src/skillfathom/` hash to
`e40dc4dd…`, and the full-release scan script refuses to run if they change. Check it with:

```bash
PYTHONPATH=src python -c "from skillfathom import scanner; print(scanner._tool_sha())"
# e40dc4ddb476783cea6d97c943f7706e3d576c9410439e55edf01c567b5a6925
```

## Where each paper result comes from

All paths are under `results/skillguard_runs/`. Figure and table files are in `paper/overleaf_export/`.

| In the paper | Generated file | Underlying results |
|---|---|---|
| All numbers in the text | `results_macros.tex` | listed per macro in `MACRO_REFERENCE.md` |
| Fig. 1, agent-specific behaviors (RQ1) | `figures/fig_agent_behavior_prevalence.pdf` | `fulldataset_v33/analysis/stats.json`, `analysis/tables/` |
| Fig. 2, scanner detection gap (RQ2) | `figures/fig_scanner_detection_gap.pdf` | `heldout_v33/tables/recall_audit.csv`, `summary.json` |
| Appendix Figs. 3–4, category prevalence and evidence location | `figures/fig_category_prevalence_full.pdf`, `fig_evidence_location_full.pdf` | `fulldataset_v33/analysis/` |
| Appendix Table I, held-out comparison | `tables/tab_heldout_final.tex` | `heldout_v33/summary.json`, `tables/tool_comparison*.csv` |
| Appendix Fig. 5, `SKILL.md`-only vs full folder (RQ3) | `figures/fig_skillmd_vs_full_folder.pdf` | `main1000/`, `next1000/`, `fulldataset_v33/analysis/` |
| Supporting tables and figures not printed in the paper (sensitivity, composition, sample vs full, chains, dataset flow) | `tables/*.tex`, `figures/fig_prevalence_by_composition_full.pdf`, `supplementary/` | `fulldataset_v33/SENSITIVITY.md`, `SAMPLE_VS_FULL.md`, `analysis/` |

Each figure's plotted values are in `figure_data/<figure>.csv`. Written-up results by research question:
[`fulldataset_v33/PAPER_RESULTS_FULL_BY_RQ.md`](results/skillguard_runs/fulldataset_v33/PAPER_RESULTS_FULL_BY_RQ.md).

**Labels and protocols.** Evaluation labels are AI-assisted and were not independently validated by humans (as the
paper states). The protocols are in [`heldout_v33/HELDOUT_PROTOCOL.md`](results/skillguard_runs/heldout_v33/HELDOUT_PROTOCOL.md),
[`v33_investigation/assessments/ASSESSMENT_PROTOCOL.md`](results/skillguard_runs/v33_investigation/assessments/ASSESSMENT_PROTOCOL.md)
and [`fulldataset_v33/exploratory/REVIEW_PROTOCOL.md`](results/skillguard_runs/fulldataset_v33/exploratory/REVIEW_PROTOCOL.md).
The lockbox exposure disclosed in the paper is recorded in
[`next1000/LOCKBOX_POLICY.md`](results/skillguard_runs/next1000/LOCKBOX_POLICY.md).

## Repository map

| Path | Contents |
|---|---|
| [`src/skillfathom/`](src/skillfathom/) | **the analyzer** (frozen V3.3.0): `scanner.py` (entry point, output), `engine.py` (rules for Markdown, shell, Python), `context.py` (instruction vs example vs defensive text), `jsts.py` (JS/TS), `configs.py` (JSON/YAML/TOML), `crossfile.py` (chains), `extended.py` (V3.3 rules), `taxonomy.py` |
| [`examples/`](examples/) | synthetic example skills and their expected output |
| [`results/skillguard_runs/paper/`](results/skillguard_runs/paper/README.md) | paper pipeline (macros, tables, figures, verification) and its output |
| [`results/skillguard_runs/fulldataset_v33/`](results/skillguard_runs/fulldataset_v33/README.md) | full-release scan scripts, statistics, case studies, sensitivity, open issues |
| [`results/skillguard_runs/heldout_v33/`](results/skillguard_runs/heldout_v33/REPORT_heldout.md) | held-out three-scanner evaluation |
| `results/skillguard_runs/{main1000,next1000,fullsample_v33,v33_dev,v33_investigation}/` | earlier experiments that the paper also reports |
| [`benchmarks/`](benchmarks/) | controlled regression cases for V3.2 and V3.3 |
| [`tests/`](tests/) | unit and end-to-end tests |
| [`docs/`](docs/) | analyzer documentation ([V3.3](docs/skillguard_v3.3.md), [V3.2](docs/skillguard_v3.2.md), [output schema](docs/skillguard_v3.2_schema.md)), [online appendix](docs/online_appendix.pdf), and the [notebook research workflow](docs/research_workflow.md) |
| [`notebooks/`](notebooks/) | exploration, Cisco scanner experiments, sampling, review worksheets (see [`docs/research_workflow.md`](docs/research_workflow.md)) |
| `src/gitskills_reports/`, `src/gitskills_cisco_llm/` | report generator and Cisco LLM/Meta-Analyzer experiment code used by the notebooks |
| `src/skillguard/`, `src/skillguard_v32/`, `src/skillguard_capabilities.py`, `results/skillguard_runs/versions/` | compatibility alias and frozen earlier versions (V1–V3.2), kept for the historical comparisons |
| [`START_HERE.md`](START_HERE.md) | chronological map of every experiment, from the first pilots to the full-release run |

Not included: the GitSkills data, raw per-skill scanner output that contains skill text, and the blind-review answer
keys. [`START_HERE.md`](START_HERE.md#not-on-github-local-only) lists what is kept out and why.

## Data

GitSkills is CC BY 4.0 and is cited, not redistributed. Excerpts of skill content in the saved results are truncated
and secret-redacted.
