# Overleaf integration guide

This folder holds everything the manuscript needs from the experiments. Every number is generated from saved results;
nothing here should be edited by hand. Written by hand: this guide. Generated: everything else (see `MANIFEST.json`).

## 1. What to upload

| Upload to Overleaf | From this folder | Notes |
|---|---|---|
| `results_macros.tex` (project root) | `results_macros.tex` | replaces the empty placeholder |
| `tables/*.tex` | `tables/` | 12 tables; each references macros from `results_macros.tex` |
| `figures/*.pdf` | `figures/` | the 6 results figures, under the file names the Overleaf project already uses (vector PDF, drawn from the macros) |
| `figures_supp/*.pdf` (only if used) | `supplementary/figures/` | optional and supplementary figures; upload only one you decide to use |

Do **not** upload: `previews/` and `supplementary/previews/` (PNG previews for reading on GitHub), `figure_data/`,
`supplementary/figure_data/`, `macros.json`, `macros.csv`, `MACRO_REFERENCE.md`, `MANIFEST.json`. They are for the team.

## 2. Preamble

```latex
\usepackage{booktabs}      % the generated tables use \toprule, \midrule, \bottomrule
\input{config}             % defines \toolname (must come before the tables are used)
\input{results_macros}     % generated numbers
```

`results_macros.tex` uses `\newcommand`, so a name clash with an existing command stops compilation with an error
instead of silently redefining it.

## 3. How to write with the macros

- **Percentages are numbers only.** Write the sign yourself: `\FullPrimaryReviewablePct\%` gives 14.5%.
- **Intervals:** `\FullPrimaryReviewableCI` gives `13.9--15.1` (en dash), in the same decimals as the matching `...Pct`.
  `...CILow` and `...CIHigh` give the bounds.
- **Counts** carry thousands separators: `\FullPrimarySkills` gives 1,622,117.
- **Spacing:** a macro followed by a word needs `{}` or `\ `: `\FullPrimarySkills{} skills`.
- **Decimals:** 1 decimal at or above 1%, 2 below 1% (0.83), 3 below 0.1% (0.059). Rounding is half up.
- **Every macro** with its meaning, value, denominator, population and source file is in `MACRO_REFERENCE.md`. Raw
  (unrounded) values are in `macros.csv` and in the comment after each definition in `results_macros.tex`.

### Prefixes: one prefix per population; never mix them in a sentence without saying so

| Prefix | Population |
|---|---|
| `\Dataset…` | the GitSkills 1.0.0 release as published |
| `\Full…` | full-release scan (all 1,877,981 representatives): execution, reproduction, runtime |
| `\FullEligible…` | eligible representatives, research corpus included |
| `\FullPrimary…` | **headline candidate A**: eligible and not research corpus (1,622,117 skills) |
| `\FullNonCorpus…` | **headline candidate B**: all non-corpus skills, frame-excluded included (1,863,746 skills) |
| `\FullCorpus…`, `\FullExcluded…` | research corpus; frame-excluded skills by reason |
| `\FullSens…` | sensitivity variants V0–V11 |
| `\Sample…` | the official 13k sample, frozen-analyzer census |
| `\SampleInFull…` | the 13k sample skills inside the full-release primary population |
| `\Initial…` | first stratified 1,000-skill comparison (main1000): Cisco, prototype V3.1 |
| `\Extended…` | second stratified 1,000-skill comparison (next1000): Cisco, MalSkills, prototypes |
| `\Dev…` | V3.3 development set (750 open skills); tuning data, not an evaluation |
| `\Heldout…` | held-out lockbox, 250 skills |
| `\Explore…` | exploratory review of 78 purposive skills; qualitative, never a prevalence |

Tool names inside macro names: `SkillFathom` = the frozen analyzer V3.3.0; `ProtoVThreeOne`, `ProtoVThreeTwo` = its
prototypes; `Cisco`; `MalSkills`. In text and tables always typeset the analyzer as `\toolname`.

### The undecided headline

Both candidates are generated. To switch in one place, add to `config.tex`:

```latex
\newcommand{\HeadlineReviewablePct}{\FullPrimaryReviewablePct}     % or \FullNonCorpusReviewablePct
\newcommand{\HeadlineSkills}{\FullPrimarySkills}                   % or \FullNonCorpusSkills
```

Note that only candidate A has a bootstrap CI (`\FullPrimaryReviewableCI`). For candidate B no interval was computed,
so `\FullNonCorpusReviewableCI` does not exist; quote B without an interval or compute one first. The difference is
`\FullPrimaryMinusNonCorpusReviewablePP` percentage points.

## 4. Example replacements

The current manuscript still uses the 13k sample numbers. Suggested replacements (adapt the wording; the macro choice is
the point). Sample-based statements that should stay sample-based use the `\Sample…` macros.

**Abstract**

```latex
We analyze all \FullRepresentativeSkills{} distinct skills in GitSkills with \toolname{}.
In the \FullPrimarySkills{} eligible skills, \FullPrimaryReviewablePct\% (95\% CI \FullPrimaryReviewableCI\%)
contain a reviewable security-relevant behavior and \FullPrimaryAgentSpecificPct\% an agent-specific one;
\FullPrimaryEvidenceNotCodePct\% of the evidence lies outside executable code.
On \HeldoutSkills{} held-out skills, \HeldoutSkillFathomRelevantPct\% of \toolname{} alerts were security-relevant, versus
\HeldoutCiscoRelevantPct\% for Cisco and \HeldoutMalSkillsRelevantPct\% for MalSkills.
```

**Methodology (dataset and populations)**

```latex
GitSkills contains \DatasetOccurrences{} SKILL.md occurrences in \DatasetRepositories{} repositories,
which reduce to \DatasetRepresentativeSkills{} distinct contents. \toolname{} \FullAnalyzerVersion{}
(sha256 \texttt{\FullAnalyzerShaShort}) scanned \FullScannedSkills{} of them; \FullFailedScans{} failed with an
analyzer error. We exclude \FullExcludedSkills{} skills whose package composition is unknown
(\FullExcludedTruncatedSkills{} with truncated folder listings) and \FullCorpusEligibleSkills{} eligible skills
from \FullCorpusRepositories{} research-corpus repositories, leaving \FullPrimarySkills{} skills in
\FullPrimaryRepositories{} repositories.
The full scan took \FullScanWallHours{}~h on \FullScanWorkers{} workers (\FullScanMeanMsPerSkill{}~ms per skill),
and reproduced the \SampleSkills{}-skill census exactly (\FullReproDifferingSkills{} differences).
For comparison, we ran Cisco on \InitialSkills{} and \ExtendedSkills{} stratified skills and evaluated all tools on
\HeldoutSkills{} held-out skills (\HeldoutAlertsAssessed{} alerts; recall audit of \HeldoutRecallBehaviors{}
security-relevant behaviors in \HeldoutRecallAuditSkills{} skills). Labels are blind and AI-assisted
(Cohen's $\kappa$ = \HeldoutRaterKappaDetection{} for detection on \HeldoutRaterItems{} double-labelled alerts).
```

**Results**

```latex
Autonomy and oversight (T2) is the largest category (\FullPrimaryCatTTwoPct\%), followed by agent environment
and persistence (T3, \FullPrimaryCatTThreePct\%). \FullPrimaryFlaggedAgentSpecificSharePct\% of flagged skills show an
agent-specific behavior, and only \FullPrimaryFlaggedCodeEvidenceSharePct\% have any code-level evidence.
\FullPrimaryRepoLevelReviewablePct\% of repositories contain a flagged skill.
Flag rates rise from \FullPrimarySkillMdOnlyReviewablePct\% for SKILL.md-only skills to
\FullPrimaryScriptsReviewablePct\% for skills with scripts.
Across the population variants the rate stays within
\FullSensPopulationVariantsMinReviewablePct--\FullSensPopulationVariantsMaxReviewablePct\%
(repository-weighted: \FullPrimaryReviewableRepoWeightedPct\%).
The 13k sample gives \SampleReviewablePct\% (\SampleReviewableCI\%),
\FullMinusSampleReviewablePP{} points below the full release.
On the held-out set, \toolname{} alerts were correct in \HeldoutSkillFathomCorrectPct\%
(\HeldoutSkillFathomCorrectCI\%) of cases; recall was \HeldoutSkillFathomRecallCount/\HeldoutRecallBehaviors{}
for \toolname, \HeldoutCiscoRecallCount/\HeldoutRecallBehaviors{} for Cisco and
\HeldoutMalSkillsRecallCount/\HeldoutRecallBehaviors{} for MalSkills.
When Cisco sees only SKILL.md it flags \InitialCiscoSkillMdDefaultPct\% of skills, and \InitialCiscoFullFolderDefaultPct\%
with the full folder (same configuration).
```

**Conclusion**

```latex
At full scale, roughly one in seven eligible skills (\FullPrimaryReviewablePct\%) carries a reviewable behavior,
\FullPrimaryEvidenceNotCodePct\% of it outside code: scanners that read code alone see little of it.
```

**Exploratory review** (always label it qualitative):

```latex
A read-only review of \ExploreSkills{} purposively selected skills found \ExploreDetectionGapDiscoveries{} kinds of
behavior the analyzer misses or only partly sees; in the random unflagged stratum, \ExploreUnflaggedMissed{} of
\ExploreStratumESkills{} skills had a reviewable behavior that was not reported.
```

## 5. Tables

`\input{tables/<name>}` (no extension). All use `\toolname`; none hard-codes an analyzer name.

| File | Label | Content |
|---|---|---|
| `tab_heldout_final.tex` | `tab:heldout` | **final comparison**: \toolname vs Cisco vs MalSkills on the lockbox |
| `tab_heldout_final_ci.tex` | `tab:heldout-ci` | the same alert-quality rates with 95% CIs |
| `tab_heldout_prototypes.tex` | `tab:heldout-prototypes` | **historical**: \toolname V3.1, V3.2, V3.3 on the lockbox (kept separate from the final comparison) |
| `tab_experiments.tex` | `tab:experiments` | experiments, sizes, tools, label status (`table*`) |
| `tab_dataset_flow.tex` | `tab:dataset-flow` | release to primary population, with exclusion reasons |
| `tab_category_prevalence_full.tex` | `tab:categories-full` | T1–T10 with CIs and weightings (`table*`) |
| `tab_composition_full.tex` | `tab:composition-full` | flag rates by package composition |
| `tab_evidence_location_full.tex` | `tab:evidence-full` | evidence location by category, T8 included |
| `tab_chains_full.tex` | `tab:chains-full` | chain rules |
| `tab_sample_vs_full.tex` | `tab:sample-vs-full` | 13k census vs full release, side by side |
| `tab_sensitivity_full.tex` | `tab:sensitivity-full` | V0–V11 (`table*`) |
| `tab_skillmd_vs_full_folder.tex` | `tab:skillmd-vs-folder` | SKILL.md-only vs full folder per tool |

The existing Overleaf held-out table (built from `heldout_v33/tables/tool_comparison.tex`) hard-codes
"SkillGuard V3.x" and mixes final and prototype rows; replace it with `tab_heldout_final` (and, if wanted,
`tab_heldout_prototypes` in the appendix or discussion).

## 6. Figures

### 6.1 Results figures (`figures/`, used in the manuscript)

The Overleaf project already includes these six files; the build writes them under exactly these names, so uploading
`figures/*.pdf` replaces them in place. All six are drawn by `results/skillguard_runs/paper/generate_figures.py` from
the same verified registry as `results_macros.tex`: every number printed in a figure is the formatted value of a macro
(a test checks this), so a figure cannot disagree with the text. `figure_data/<name>.csv` lists every plotted value with
its macro, raw value and printed label. The few values without a macro (per-category evidence-location shares) name
their source table and row.

| File | RQ | Shows |
|---|---|---|
| `fig_category_prevalence_full.pdf` | RQ1 | rate of each category T1–T10 in the primary population, 95% CIs; agent-specific (T1–T3), general and T8 chains coloured separately |
| `fig_agent_behavior_prevalence.pdf` | RQ1 | the nine agent-specific behavior themes (themes whose capabilities all fall in T1–T3), 95% CIs and repository counts |
| `fig_evidence_location_full.pdf` | RQ1 | where the evidence of each category's findings sits, plus an all-findings row; executable-code share printed when ≥ 8% |
| `fig_scanner_detection_gap.pdf` | RQ2 | held-out recall audit: audited security-relevant behaviors each final tool located, as counts k/n by behavior family |
| `fig_prevalence_by_composition_full.pdf` | RQ3 | any-reviewable, agent-specific, general and high-priority rates by package composition |
| `fig_skillmd_vs_full_folder.pdf` | RQ3 | coverage: SKILL.md-only vs full-folder flag rates; Cisco restricted-scope scans vs the analyzer's evidence-derived estimate |

Notes on the content (repeat them in the captions or the text):

- **T8 is behavioral chains**, i.e. combinations of findings in one skill. A chain may lie within one file or span
  files; T8 is not limited to cross-file chains (`\FullPrimaryCrossFileChainPct` is the cross-file subset).
- **Agent behaviors.** The theme names come from `fulldataset_v33/analysis/tables/agent_themes.csv`, shortened for
  space. Each theme's category is derived from its capabilities (`capability_prevalence.csv`). "Security-control
  disabling" is a T9 theme, so it is not in this figure (`\FullPrimaryThemeSecurityControlDisablePct\%` of skills).
  All ten themes are in the supplementary `fig_agent_themes_full`.
- **Scanner detection gap.** The audit is AI-assisted (blind raters, not human-validated). A behavior counts as
  located only if the tool reports an alert within three lines of the audited location, so a tool that flags the
  skill elsewhere is not credited. Denominators per family are small (`\HeldoutRecall<Family>Behaviors`): read the cells as
  counts, not rates. The audit raters assigned each behavior a category from the assessment protocol's list. For this figure
  those categories were mapped by name to the analyzer's T1–T10 categories (`AUDIT_TAXONOMY` in
  `results/skillguard_runs/paper/macro_specs.py`, which gives the matching analyzer subcategory for each). The mapping
  was made for the paper, after the audit. Selection rule: the agent-specific families T1–T3 each get a row; a general
  family gets its own row only with at least `\HeldoutRecallMinRow` audited behaviors; smaller families and the two
  unmapped categories (benign file-system access, resource abuse) are pooled in "Other". The build checks that the
  per-behavior table reproduces `summary.json` (per-category counts and each tool's overall recall) and that the rows
  add up to each tool's overall recall (`\Heldout<Tool>RecallCount` of `\HeldoutRecallBehaviors`).
  - "Any of the three" counts the three final tools. `summary.json` also stores an any-tool count over all five
    evaluated tools, prototypes V3.1 and V3.2 included (`\HeldoutRecallAnyToolFound`). Quote
    `\HeldoutRecallFinalAnyFound` when comparing the three final tools.
  - Why families and not the 30 audit categories: most categories hold one to three behaviors, and almost all cells
    would read 0/1 to 0/3, which supports no comparison. At family level the figure still shows the main pattern:
    no tool located any instruction and context manipulation behavior (T1), and the three tools together located
    agent-specific behaviors less often than general ones (`\HeldoutRecallAgentSpecificAnyFound` of
    `\HeldoutRecallAgentSpecificBehaviors` vs `\HeldoutRecallGeneralAnyFound` of `\HeldoutRecallGeneralBehaviors`;
    small numbers, no significance claimed).
- **Coverage figure.** The Cisco values are actual restricted-scope scans: SKILL.md alone versus the full folder,
  on design-weighted samples (initial and extended 1,000). The analyzer row is not a separate scan. Its SKILL.md-only
  value is estimated from one full-folder scan of the release, as the share of skills with a finding located in
  SKILL.md (`\FullPrimarySkillMdOnlyFlagPct`). The figure marks it with an open circle and a dotted connector.

Suggested figure environments (the captions use macros, so their numbers stay current):

```latex
\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_category_prevalence_full}
  \caption{Detector-observed rate of each behavior category in the \FullPrimarySkills{} skills of the primary
    population (\%, 95\% CI). T1--T3 are agent-specific. T8 counts behavioral chains, combinations of findings
    within one file or across files.}
  \label{fig:categories}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_agent_behavior_prevalence}
  \caption{Agent-specific behavior themes in the primary population (\%, 95\% CI; repositories on the right).
    Tool pre-approval appears in \FullPrimaryThemeToolPreapprovalPct\% of skills from
    \FullPrimaryThemeToolPreapprovalRepositories{} repositories.}
  \label{fig:agent-behaviors}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_evidence_location_full}
  \caption{Where the evidence of the \FullPrimaryReviewableFindings{} reviewable findings sits, by category. Only
    \FullPrimaryEvidenceCodePct\% of all findings rest on executable code. T8: locations of the chains' member
    findings.}
  \label{fig:evidence}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_scanner_detection_gap}
  \caption{Audited security-relevant behaviors located by each tool in \HeldoutRecallAuditSkills{} held-out skills
    (located / audited). A behavior counts as located only if the tool alerts within three lines of the audited
    location. The audit is AI-assisted and the denominators are small. Agent-specific behaviors: \toolname{}
    \HeldoutRecallAgentSpecificSkillFathomFound{}, Cisco \HeldoutRecallAgentSpecificCiscoFound{} and MalSkills
    \HeldoutRecallAgentSpecificMalSkillsFound{} of \HeldoutRecallAgentSpecificBehaviors{}. Together the three tools
    locate \HeldoutRecallFinalAnyFound{} of \HeldoutRecallBehaviors{} behaviors.}
  \label{fig:detection-gap}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_prevalence_by_composition_full}
  \caption{Flag rates by package composition. \FullPrimaryScriptsSkills{} skills ship scripts.}
  \label{fig:composition}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig_skillmd_vs_full_folder}
  \caption{Share of skills flagged from SKILL.md alone versus the full skill folder. Cisco: separate restricted-scope
    scans on design-weighted samples. \toolname{}: one full-folder scan; the open marker is the share of skills with a
    finding located in SKILL.md (\FullPrimarySkillMdOnlyFlagPct\% versus \FullPrimaryReviewablePct\% for the full
    folder), an estimate rather than a separate scan.}
  \label{fig:coverage}
\end{figure}
```

### 6.2 Optional and supplementary figures (`supplementary/`)

- **Optional, refined and macro-based** (`supplementary/figures/`, data in `supplementary/figure_data/`):
  `fig_heldout_comparison` (alert correctness, relevance and recall per tool; the manuscript uses the held-out table
  `tab_heldout_final` instead) and `fig_headline_populations` (headline rates in the 13k sample, the primary
  population and all non-corpus skills; the all-non-corpus population has no computed interval).
- **Exploratory collection** from `results/skillguard_runs/fulldataset_v33/figures_full.py`, described in
  `results/skillguard_runs/fulldataset_v33/FIGURES.md`. Four collection figures share a file name with a refined
  results figure (`fig_category_prevalence_full`, `fig_evidence_location_full`, `fig_prevalence_by_composition_full`,
  `fig_skillmd_vs_full_folder`). Their earlier versions are not exported, so no file name exists twice here; they remain in
  `results/skillguard_runs/fulldataset_v33/figures/`.

To use a supplementary figure, upload it into an Overleaf folder such as `figures_supp/` and reference it as
`figures_supp/<name>`.

### 6.3 The analyzer's name in figures

Figures are images and cannot use `\toolname`. The printed name comes from one constant, `TOOL_LABEL` in
`results/skillguard_runs/paper/generate_figures.py` (used in the detection-gap, coverage and optional held-out
figures). If the name changes, edit it there and rerun the build. In the exploratory collection, the name is in the
label strings of `results/skillguard_runs/fulldataset_v33/figures_full.py`; rebuild with `--regenerate-figures`.

## 7. Regenerating

From the repository root, with the project's Python 3.14 virtual environment:

```bash
.venv/bin/python -I results/skillguard_runs/paper/build_paper_package.py
```

This verifies the saved statistics, then writes macros, tables, the six results figures and the two optional ones
(always redrawn), the supplementary collection and `MANIFEST.json` here. It reruns no scan, Cisco or MalSkills. Add `--regenerate-figures`
to also redraw the exploratory collection from the committed tables first.
Then upload the changed files (compare `MANIFEST.json` hashes) to Overleaf.

```bash
.venv/bin/python -m unittest tests.test_paper_results -v
```

The tests check formatting, uniqueness, determinism, missing-input failures, population prefixes, that the tables
use only defined macros and `\toolname`, that every printed figure label equals its macro, that the results figures keep
their Overleaf file names and stay separate from the supplementary set, that the recall-family counts reproduce the
overall recall, and that this export matches a fresh build.

If verification fails, the build stops and writes nothing; read `results/skillguard_runs/paper/VERIFICATION_REPORT.md`.
If an experiment output changes on purpose, rerun the build and commit the new export together with the data.

## 8. Cautions for the text

- Full-release and sample rates are **detector-observed**, not true prevalence. Precision comes from the held-out
  evaluation.
- Held-out, development and exploratory labels are **AI-assisted** (blind, second rater on 40 held-out alerts), not
  independently human-validated.
- Cisco and MalSkills were **not** run on the full release. Do not state that they miss anything there.
- Cisco/MalSkills held-out precision is weighted (sampled alerts); main1000/next1000 rates are design-weighted, so
  `...Flagged` counts divided by `...N` are not the reported percentages.
- `\SampleRepoLevelReviewablePct` (16.4%) and `\FullPrimaryRepoLevelReviewablePct` (31.0%) measure different things;
  do not compare them.
- The documented discrepancies and the corrections made on 2026-12-06 are listed in
  `results/skillguard_runs/paper/VERIFICATION_REPORT.md` (section K).
