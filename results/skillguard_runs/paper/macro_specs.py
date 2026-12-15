"""Declarative definitions of every paper macro. No experimental value is written here: each macro names its
source file and key, and paperlib raises if the key is missing.

Naming: the prefix names the population, and populations are never mixed.
  Dataset...        GitSkills 1.0.0 release as published (all occurrences / representatives)
  Full...           full-release scan with the frozen analyzer (all 1,877,981 representatives)
  FullEligible...   notebook-03-eligible representatives (research corpus included)
  FullPrimary...    eligible and not research corpus: the primary analysis population (headline candidate A)
  FullNonCorpus...  all non-corpus representatives, frame-excluded included (headline candidate B, sensitivity V1)
  FullCorpus...     research-corpus representatives (adversarial, benchmark, fixture collections)
  FullExcluded...   frame-excluded, non-corpus representatives
  FullSens...       sensitivity variants V0-V11 of the full release
  Sample...         official 13,000-skill sample, frozen-analyzer census (fullsample_v33)
  SampleInFull...   the 13,000 sample skills inside the full-release primary population (current corpus list)
  Initial...        first stratified 1,000-skill comparison (main1000, seed 2030): Cisco 2.3.1, prototype V3.1
  Extended...       second stratified 1,000-skill comparison (next1000, seed 2031): Cisco, MalSkills, V3.1/V3.2
  Dev...            V3.3 development set (750 open skills of next1000)
  Heldout...        held-out lockbox evaluation (250 skills of next1000)
  Explore...        read-only exploratory review of 78 purposively selected skills (qualitative, not prevalence)
Tool names inside macro names: SkillFathom = frozen analyzer V3.3.0; ProtoVThreeOne / ProtoVThreeTwo = its earlier
prototypes V3.1 / V3.2; Cisco = Cisco AI Defense skill-scanner 2.3.1; MalSkills = MalSkills static analyzer.
"""
from __future__ import annotations

from paperlib import MacroError, MissingStatistic, Registry, Sources, as_int, camel, num, parse_ci

FD = "fulldataset_v33"
STATS = f"{FD}/analysis/stats.json"
POP = f"{FD}/analysis/population_stats.json"
TAB = f"{FD}/analysis/tables"
AUDIT = f"{FD}/audit/dataset_audit.json"
RUNPERF = f"{FD}/validation/run_performance.json"
CENSUS = "fullsample_v33/stats.json"
HELD = "heldout_v33"
MAIN = "main1000/consolidated/2026-11-16_012423_4runs"
NEXT = "next1000/analysis/2026-11-23_040133"

P_REL = "GitSkills 1.0.0 release"
P_FULL = "full release, all representatives"
P_ELIG = "full release, eligible representatives (research corpus included)"
P_PRIM = "full release, primary population (eligible, non-corpus)"
P_NONC = "full release, all non-corpus representatives"
P_CORP = "full release, research corpus"
P_SAMPLE = "13k official sample, census (fullsample_v33)"
P_INIT = "initial 1,000-skill comparison (main1000)"
P_EXT = "extended 1,000-skill comparison (next1000)"
P_DEV = "V3.3 development set (next1000 open 750)"
P_HELD = "held-out lockbox (next1000, 250 skills)"
P_EXP = "exploratory review (78 purposive skills)"

PRIM_DEN = "primary population skills (\\FullPrimarySkills)"
FLAG_DEN = "flagged primary skills (\\FullPrimaryReviewableCount)"

CATEGORY_ORDER = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10"]
# Short macro codes for the ten agent themes (presentation only; the theme names come from agent_themes.csv).
THEME_CODES = {
    "Approval/confirmation bypass": "ApprovalBypass",
    "Tool pre-approval": "ToolPreapproval",
    "Autonomy mandates": "AutonomyMandate",
    "Outward actions without confirmation": "OutwardAction",
    "Agent-to-agent (external agent launch)": "AgentLaunch",
    "Nested-agent guard removal": "NestingGuardRemoval",
    "Persistent agent config / memory": "AgentConfigMemory",
    "Scheduling / recurring execution": "Scheduling",
    "Instruction manipulation & remote instructions": "InstructionManipulation",
    "Security-control disabling": "SecurityControlDisable",
}
EVIDENCE_CODES = {"Natural-language instruction": "Instruction", "Skill metadata": "Metadata",
                  "Documented example": "Example", "Instructed command": "InstructedCommand",
                  "Bundled configuration": "Configuration", "Executable code": "Code"}
STRATA = [("scripts", "Scripts", "skills with executable scripts"),
          ("supporting_no_scripts", "SupportingNoScripts", "skills with supporting files but no scripts"),
          ("skill_md_only", "SkillMdOnly", "skills consisting of SKILL.md only")]
# Held-out tools: (macro code, summary/CI key, tool_comparison.csv name, runtime key, skills_flagged key, label)
HELD_TOOLS = [
    ("SkillFathom", "skillguard_v3.3", "SkillGuard V3.3", "v3.3", "skillguard_v3.3", "frozen analyzer V3.3.0"),
    ("Cisco", "cisco", "Cisco 2.3.1", "cisco_full_behavioral", "cisco", "Cisco skill-scanner 2.3.1"),
    ("MalSkills", "malskills", "MalSkills (SSOs)", "malskills_static", "malskills_sso", "MalSkills (SSO findings)"),
    ("ProtoVThreeOne", "skillguard_v3.1", "SkillGuard V3.1", "v3.1", "skillguard_v3.1", "prototype V3.1"),
    ("ProtoVThreeTwo", "skillguard_v3.2", "SkillGuard V3.2", "v3.2", "skillguard_v3.2", "prototype V3.2"),
]


def build(S: Sources) -> Registry:
    R = Registry()
    dataset(R, S)
    full_scan(R, S)
    populations(R, S)
    prevalence(R, S)
    categories(R, S)
    behaviors(R, S)
    evidence_reuse(R, S)
    composition(R, S)
    sample(R, S)
    sensitivity(R, S)
    initial(R, S)
    extended(R, S)
    development(R, S)
    heldout(R, S)
    heldout_recall_families(R, S)
    exploratory(R, S)
    return R


# --------------------------------------------------------------------------------------------- dataset
def dataset(R: Registry, S: Sources) -> None:
    R.begin("Dataset: GitSkills 1.0.0 release")
    a = S.json(AUDIT)
    for name, key, meaning in [
        ("DatasetOccurrences", "release.occurrences", "SKILL.md occurrences (files at a path in a repository)"),
        ("DatasetRepresentativeSkills", "release.representatives", "distinct SKILL.md contents (one representative "
                                                                   "per content hash)"),
        ("DatasetRepositories", "release.repos_with_occurrence", "repositories with at least one SKILL.md occurrence"),
        ("DatasetRepositoriesWithRepresentative", "release.repos_with_representative",
         "repositories holding at least one representative"),
        ("DatasetOwners", "release.owners_with_occurrence", "GitHub owners with at least one occurrence"),
        ("DatasetSiblingRows", "release.sibling_rows", "listed sibling entries (files and folders) of all skills"),
        ("DatasetRepoRootSkills", "listing.repo_root_skills", "representatives whose SKILL.md is at the repository "
                                                               "root"),
    ]:
        R.count(name, a.get(key), population=P_REL, meaning=meaning, source=a.ref(key))
    n = a.get("release.representatives")
    fm = {r["frontmatter_valid"]: r["n"] for r in a.get("skill_md.frontmatter_valid")}
    if 1 not in fm:
        raise MissingStatistic(f"{a.name}: frontmatter_valid=1 row missing")
    R.proportion("DatasetFrontmatterValid", fm[1], n, population=P_REL,
                 meaning="representatives with valid YAML front matter", denominator="\\DatasetRepresentativeSkills",
                 source=a.ref("skill_md.frontmatter_valid"))
    comp = a.get("listing.composition")
    trunc = [r["n"] for r in comp if r["composition_fetched"] == 1 and r["composition_truncated"] == 1]
    nocap = [r["n"] for r in comp if r["composition_fetched"] == 0]
    if len(trunc) != 1 or len(nocap) != 1:
        raise MissingStatistic(f"{a.name}: listing.composition rows not as expected")
    R.proportion("DatasetListingTruncated", trunc[0], n, population=P_REL,
                 meaning="representatives whose folder listing was truncated by the dataset crawler",
                 denominator="\\DatasetRepresentativeSkills", source=a.ref("listing.composition"))
    R.proportion("DatasetListingNotCaptured", nocap[0], n, population=P_REL,
                 meaning="representatives whose folder listing was not captured",
                 denominator="\\DatasetRepresentativeSkills", source=a.ref("listing.composition"))
    R.count("DatasetListingMaxEntries", a.get("listing.max_entries_listed"), population=P_REL,
            meaning="maximum entries the crawler listed per folder", source=a.ref("listing.max_entries_listed"))
    cls = a.get("sibling_text.file_text_missing_by_class")
    listed = sum(as_int(r["n"]) for r in cls)
    missing = sum(as_int(r["no_text"]) for r in cls)
    R.count("DatasetSiblingFilesListed", listed, population=P_REL, meaning="listed sibling files (all classes)",
            source=a.ref("sibling_text.file_text_missing_by_class") + " (sum of n)")
    R.proportion("DatasetSiblingFilesNoText", missing, listed, population=P_REL,
                 meaning="listed sibling files without stored text", denominator="\\DatasetSiblingFilesListed",
                 source=a.ref("sibling_text.file_text_missing_by_class") + " (sum of no_text / sum of n)")
    strata = {r["stratum"]: r for r in a.get("strata")}
    key = "excluded: listing truncated, script presence unknown"
    if key not in strata:
        raise MissingStatistic(f"{a.name}: stratum '{key}' missing")
    R.count("DatasetTruncatedListingRepositories", strata[key]["repos"], population=P_REL,
            meaning="repositories holding the truncated-listing representatives (corpus included)",
            source=a.ref("strata") + f"[{key}].repos")


# --------------------------------------------------------------------------------------------- full scan
def full_scan(R: Registry, S: Sources) -> None:
    R.begin("Full release: scan execution, reproduction and performance")
    st = S.stats(STATS)
    gf = S.json(STATS)
    R.text("FullAnalyzerVersion", _analyzer_version(S), population=P_FULL, meaning="frozen analyzer version",
           source=S.json(CENSUS).ref("run.version"))
    R.text("FullAnalyzerShaShort", gf.get("generated_from.tool_sha256")[:8], population=P_FULL,
           meaning="first 8 hex digits of the frozen analyzer's sha256", source=gf.ref("generated_from.tool_sha256"))
    R.count("FullRepresentativeSkills", st.rec("pop.all_representatives.skills")["numerator"], population=P_FULL,
            meaning="representatives submitted to the scan", source=st.ref("pop.all_representatives.skills"))
    R.count("FullScannedSkills", st.rec("scan.status.ok")["numerator"], population=P_FULL,
            meaning="representatives scanned successfully", source=st.ref("scan.status.ok"))
    failed = [r for k, r in st.records.items() if k.startswith("scan.status.") and k != "scan.status.ok"]
    if not failed:
        raise MissingStatistic(f"{st.name}: no scan.status.<error> records")
    R.count("FullFailedScans", sum(as_int(r["numerator"]) for r in failed), population=P_FULL,
            meaning="representatives whose scan ended in an analyzer error (all IndexError)",
            source=st.name + "#scan.status.* (all except ok)")
    perf = S.json(RUNPERF)
    R.count("FullScanBatches", perf.get("full_v330.batches_finished"), population=P_FULL,
            meaning="scan batches finished (of \\FullScanBatchesTotal)", source=perf.ref("full_v330.batches_finished"))
    R.count("FullScanBatchesTotal", perf.get("full_v330.batches_total"), population=P_FULL,
            meaning="scan batches planned", source=perf.ref("full_v330.batches_total"))
    R.count("FullScanWorkers", perf.get("full_v330.workers"), population=P_FULL, meaning="parallel worker processes",
            source=perf.ref("full_v330.workers"))
    R.count("FullScanTimeouts", perf.get("full_v330.timeouts"), population=P_FULL, meaning="skill timeouts",
            source=perf.ref("full_v330.timeouts"))
    cpu = num(perf.get("full_v330.scan_seconds_total"))
    R.number("FullScanCPUHours", cpu / 3600, 1, population=P_FULL, meaning="summed analyzer time over all skills "
             "(worker-hours)", source=perf.ref("full_v330.scan_seconds_total") + " / 3600")
    rt = st.rec("runtime.mean_seconds_per_skill")
    R.number("FullScanMeanMsPerSkill", num(rt["value"]) * 1000, 0, population=P_FULL,
             meaning="mean analyzer time per successfully scanned skill (ms)", denominator="\\FullScannedSkills",
             source=st.ref("runtime.mean_seconds_per_skill") + " (value x 1000)")
    wall = num(perf.get("full_v330.total_wall_seconds"))
    R.number("FullScanWallHours", wall / 3600, 1, population=P_FULL,
             meaning="wall-clock time of the full scan (hours)", source=perf.ref("full_v330.total_wall_seconds"),
             note="benchmark invocation (746 s) is transcribed from PROGRESS_LOG.md; the resumed invocation is from "
                  "run.json")
    R.number("FullScanWallHoursPrecise", wall / 3600, 2, population=P_FULL,
             meaning="wall-clock time of the full scan (hours, 2 decimals)",
             source=perf.ref("full_v330.total_wall_seconds"), note="see \\FullScanWallHours")
    R.count("FullScanMaxRssMB", round(num(perf.get("full_v330.batch_max_rss_mb_max"))), population=P_FULL,
            meaning="largest per-worker resident memory over all batches (MB, rounded)",
            source=perf.ref("full_v330.batch_max_rss_mb_max"))
    v = S.json(f"{FD}/validation/full_vs_repro_13k.json")
    R.count("FullReproMatchedSkills", v.get("matched_skills"), population=P_FULL,
            meaning="sample skills matched between the full run and the 13k reproduction",
            source=v.ref("matched_skills"))
    R.count("FullReproDifferingSkills", v.get("skills_differing_in_any_field"), population=P_FULL,
            meaning="matched skills differing in any compared field", source=v.ref("skills_differing_in_any_field"))
    R.count("FullReproFindings", v.get("findings_all_incl_supporting.full"), population=P_FULL,
            meaning="findings compared in the reproduction check (incl. supporting)",
            source=v.ref("findings_all_incl_supporting.full"))
    s = S.json(f"{FD}/validation/sample_reproduction.json")
    R.count("FullReproCensusIdenticalSkills", s.get("skills_identical"), population=P_SAMPLE,
            meaning="census skills reproduced identically by the resumable pipeline", source=s.ref("skills_identical"))


def _analyzer_version(S: Sources) -> str:
    return "V" + str(S.json(CENSUS).get("run.version"))


# --------------------------------------------------------------------------------------------- populations
def populations(R: Registry, S: Sources) -> None:
    R.begin("Full release: eligibility, research corpus and analysis populations")
    st = S.stats(STATS)
    pops = S.csv(f"{TAB}/populations.csv")
    allrep = st.rec("pop.all_representatives.skills")["numerator"]
    for code, pid, pop, meaning in [
        ("FullEligible", "eligible", P_ELIG, "eligible representatives (notebook-03 strata)"),
        ("FullPrimary", "primary", P_PRIM, "primary population: eligible and not research corpus"),
        ("FullExcluded", "excluded_noncorpus", P_FULL, "frame-excluded representatives (non-corpus)"),
        ("FullCorpus", "research_corpus", P_CORP, "research-corpus representatives"),
        ("FullSecurityTooling", "security_tooling_in_primary", P_PRIM,
         "security-tooling representatives (kept in the primary population)"),
    ]:
        r = st.rec(f"pop.{pid}.skills")
        R.count(f"{code}Skills", r["numerator"], population=pop, meaning=meaning, source=st.ref(f"pop.{pid}.skills"))
        R.proportion(f"{code}ShareOfAll", r["numerator"], allrep, pct=r["pct"], count=False, population=pop,
                     meaning=meaning + " as a share of all representatives", denominator="\\FullRepresentativeSkills",
                     source=st.ref(f"pop.{pid}.skills"))
        row = pops.row(population=pid)
        R.count(f"{code}Repositories", row["repositories"], population=pop, meaning=f"repositories of: {meaning}",
                source=pops.ref(population=pid) + ".repositories")
        R.count(f"{code}Occurrences", row["occurrences"], population=pop, meaning=f"SKILL.md occurrences of: {meaning}",
                source=pops.ref(population=pid) + ".occurrences")
    elig, prim = st.rec("pop.eligible.skills")["numerator"], st.rec("pop.primary.skills")["numerator"]
    R.count("FullCorpusEligibleSkills", elig - prim, population=P_CORP,
            meaning="research-corpus representatives that are eligible (removed from the primary population)",
            source=st.name + "#pop.eligible.skills - pop.primary.skills")
    rc = S.csv(f"{FD}/research_corpus_repos.csv")
    labels = {}
    for r in rc.rows:
        lab = r.get("label") or r.get("corpus_label") or r.get("class")
        if lab is None:
            raise MissingStatistic(f"{rc.name}: no label column")
        labels[lab] = labels.get(lab, 0) + 1
    for lab in ("research_corpus", "security_tooling"):
        if lab not in labels:
            raise MissingStatistic(f"{rc.name}: no rows labelled {lab}")
    R.count("FullCorpusLabelledRepositories", labels["research_corpus"], population=P_CORP,
            meaning="repositories labelled research corpus (whole or path-restricted)",
            source=rc.name + " (rows with label research_corpus)")
    R.count("FullSecurityToolingLabelledRepositories", labels["security_tooling"], population=P_FULL,
            meaning="repositories labelled security tooling", source=rc.name + " (rows with label security_tooling)")
    # exclusion reasons and their flag rates
    g = S.csv(f"{TAB}/groups_eligibility_corpus.csv")
    for code, grp, meaning in [
        ("FullExcludedTruncated", "excluded: listing truncated", "excluded: folder listing truncated (script presence "
                                                                 "unknown)"),
        ("FullExcludedProgramSource", "excluded: program source only", "excluded: program source but no executable "
                                                                       "script"),
        ("FullExcludedNoListing", "excluded: listing not captured", "excluded: folder listing not captured"),
    ]:
        row = g.row(group=grp)
        R.count(f"{code}Skills", row["skills"], population=P_FULL, meaning=meaning, source=g.ref(group=grp))
        R.count(f"{code}Repositories", row["repositories"], population=P_FULL, meaning=f"repositories: {meaning}",
                source=g.ref(group=grp))
        rid = f"group.{grp}.any"
        R.from_record(f"{code}Reviewable", st, rid, population=P_FULL, meaning=f"{meaning}: any reviewable finding",
                      denominator=f"\\{code}Skills")
        R.from_record(f"{code}HighPriority", st, f"group.{grp}.high", population=P_FULL,
                      meaning=f"{meaning}: high review priority", denominator=f"\\{code}Skills")
    R.from_record("FullCorpusReviewable", st, "group.research corpus.any", population=P_CORP,
                  meaning="research corpus: any reviewable finding", denominator="\\FullCorpusSkills")
    R.from_record("FullCorpusHighPriority", st, "group.research corpus.high", population=P_CORP,
                  meaning="research corpus: high review priority", denominator="\\FullCorpusSkills")
    R.from_record("FullSecurityToolingReviewable", st, "group.security tooling (in primary).any", population=P_PRIM,
                  meaning="security-tooling skills: any reviewable finding", denominator="\\FullSecurityToolingSkills")
    # all non-corpus (headline candidate B) population size
    sens = S.csv(f"{TAB}/sensitivity.csv")
    v1 = sens.row(variant="V1 all non-corpus (include frame-excluded)")
    R.count("FullNonCorpusSkills", v1["skills"], population=P_NONC,
            meaning="all non-corpus representatives (eligible and frame-excluded)",
            source=sens.ref(variant="V1 all non-corpus (include frame-excluded)") + ".skills")
    R.count("FullNonCorpusRepositories", v1["repositories"], population=P_NONC,
            meaning="repositories of all non-corpus representatives",
            source=sens.ref(variant="V1 all non-corpus (include frame-excluded)") + ".repositories")
    # mega-repository share of truncated listings
    ex = S.csv(f"{FD}/audit/exclusion_by_repo_size.csv")
    mega = ex.where(repo_size=">1000") or ex.where(repo_size="1001+") or ex.where(repo_size=">1,000")
    if len(mega) != 1:
        raise MissingStatistic(f"{ex.name}: no single row for repositories with > 1000 representatives "
                               f"(have {[r['repo_size'] for r in ex.rows]})")
    R.pct("FullMegaRepoExcludedPct", 100 * num(mega[0]["share_excluded"]), population=P_FULL,
          meaning="share of representatives in repositories with > 1,000 representatives that the eligibility rule "
                  "excludes (%; all representatives, corpus included)", denominator="representatives in such repositories",
          source=ex.name + f"[repo_size={mega[0]['repo_size']}].share_excluded x 100")


# --------------------------------------------------------------------------------------------- prevalence
PREV = [
    ("Reviewable", "any_reviewable", "any reviewable security-relevant behavior"),
    ("BeyondPreapproval", "beyond_preapproval", "a reviewable behavior other than tool pre-approval alone"),
    ("AgentSpecific", "agent_specific", "an agent-specific behavior (T1-T3)"),
    ("General", "general", "a general software-security behavior (T4-T7, T9, T10)"),
    ("Chain", "chain", "a behavioral chain (combination rule)"),
    ("HighPriority", "high_priority", "high review priority"),
    ("HighFinding", "high_finding", "a finding that itself has high review priority (skill-level high priority "
                                    "can also come from a chain)"),
    ("CodeLevel", "code_level_finding", "a finding in executable code"),
    ("SkillMdOnlyFlag", "skillmd_only_flag", "a reviewable finding inside SKILL.md (visible from SKILL.md alone)"),
    ("OutsideSkillMd", "outside_skillmd_finding", "a reviewable finding outside SKILL.md"),
    ("ProseMetadata", "prose_or_metadata_finding", "a finding in natural-language instructions or metadata"),
    ("AgentSpecificOnly", "agent_specific_only", "only agent-specific behaviors"),
    ("GeneralOnly", "general_only", "only general software-security behaviors"),
    ("FlaggedOnlyOutsideSkillMd", "flagged_only_outside_skillmd", "flagged, with all findings outside SKILL.md"),
    ("FlaggedWithoutCode", "flagged_without_code_finding", "flagged, with no finding in executable code"),
]


def prevalence(R: Registry, S: Sources) -> None:
    R.begin("Full release, primary population: prevalence (unweighted, occurrence- and repository-weighted)")
    st = S.stats(STATS)
    for code, key, meaning in PREV:
        R.from_record(f"FullPrimary{code}", st, f"prev.{key}", population=P_PRIM,
                      meaning=f"primary skills with {meaning}", denominator=PRIM_DEN)
    for code, key, meaning in PREV[:6]:
        R.from_record(f"FullPrimary{code}OccWeighted", st, f"prev.{key}.w_occurrences", population=P_PRIM,
                      meaning=f"occurrence-weighted share of primary skills with {meaning}",
                      denominator="SKILL.md occurrences of primary skills (\\FullPrimaryOccurrences)")
        R.from_record(f"FullPrimary{code}RepoWeighted", st, f"prev.{key}.w_repository", population=P_PRIM,
                      meaning=f"repository-weighted share of primary skills with {meaning} (each skill weighted by 1 / "
                              "representatives in its repository)",
                      denominator="sum of repository weights of primary skills")
    for code, key, meaning in [("Reviewable", "any_reviewable", "a flagged skill"),
                               ("AgentSpecific", "agent_specific", "an agent-specific skill"),
                               ("HighPriority", "high_priority", "a high-priority skill"),
                               ("Chain", "chain", "a skill with a chain")]:
        R.from_record(f"FullPrimaryRepoLevel{code}", st, f"prev.{key}.repo_level", population=P_PRIM,
                      meaning=f"repositories (with a primary skill) containing {meaning}",
                      denominator="repositories with a primary skill (\\FullPrimaryRepositories)")
    # shares among flagged skills (numerators and denominator from the same records)
    k = st.rec("prev.any_reviewable")["numerator"]
    for code, rid, meaning in [
        ("FlaggedAgentSpecificShare", "prev.agent_specific", "flagged skills with an agent-specific behavior"),
        ("FlaggedAgentSpecificOnlyShare", "prev.agent_specific_only", "flagged skills with only agent-specific "
                                                                       "behaviors"),
        ("FlaggedCodeEvidenceShare", "prev.code_level_finding", "flagged skills with any code-level evidence"),
        ("FlaggedNoCodeEvidenceShare", "prev.flagged_without_code_finding", "flagged skills without code-level "
                                                                              "evidence"),
        ("FlaggedSkillMdVisibleShare", "prev.skillmd_only_flag", "flagged skills detectable from SKILL.md alone"),
        ("FlaggedHighPriorityShare", "prev.high_priority", "flagged skills with high review priority"),
    ]:
        R.proportion(f"FullPrimary{code}", st.rec(rid)["numerator"], k, count=False, population=P_PRIM,
                     meaning=meaning, denominator=FLAG_DEN, source=st.ref(rid) + " / " + st.ref("prev.any_reviewable"))
    # findings and chains
    f = st.rec("findings.reviewable_total")
    R.count("FullPrimaryReviewableFindings", f["numerator"], population=P_PRIM,
            meaning="reviewable findings in primary skills", source=st.ref("findings.reviewable_total"))
    R.number("FullPrimaryFindingsPerFlaggedMedian", st.rec("findings.per_flagged_skill_median")["value"], 0,
             population=P_PRIM, meaning="median reviewable findings per flagged skill", denominator=FLAG_DEN,
             source=st.ref("findings.per_flagged_skill_median"))
    R.number("FullPrimaryFindingsPerFlaggedMean", st.rec("findings.per_flagged_skill_mean")["value"], 1,
             population=P_PRIM, meaning="mean reviewable findings per flagged skill", denominator=FLAG_DEN,
             source=st.ref("findings.per_flagged_skill_mean"))
    c = st.rec("chains.total")
    R.count("FullPrimaryChains", c["numerator"], population=P_PRIM, meaning="chains (combination-rule matches) in "
            "primary skills", source=st.ref("chains.total"))
    R.from_record("FullPrimaryCrossFileChainShare", st, "chains.cross_file_share", population=P_PRIM,
                  meaning="chains whose members span more than one file", denominator="chains (\\FullPrimaryChains)")
    R.from_record("FullPrimaryCrossFileChain", st, "prev.cross_file_chain", population=P_PRIM,
                  meaning="primary skills with a cross-file chain", denominator=PRIM_DEN)
    # coverage
    R.from_record("FullPrimaryIncompleteFolder", st, "coverage.skills_incomplete_folder", population=P_PRIM,
                  meaning="primary skills missing stored text for at least one listed file (their findings are lower "
                          "bounds)", denominator=PRIM_DEN)
    R.from_record("FullPrimaryUnanalyzedFiles", st, "coverage.skills_with_unanalyzed_files", population=P_PRIM,
                  meaning="primary skills with at least one stored file the analyzer cannot analyze",
                  denominator=PRIM_DEN)
    # headline candidate B: all non-corpus (no bootstrap CI exists for this population)
    R.from_record("FullNonCorpusReviewable", st, "sens.V1.any", population=P_NONC,
                  meaning="all non-corpus skills with any reviewable behavior", denominator="\\FullNonCorpusSkills",
                  note="no confidence interval was computed for this population")
    sens = S.csv(f"{TAB}/sensitivity.csv")
    v1 = sens.row(variant="V1 all non-corpus (include frame-excluded)")
    for code, col, meaning in [("AgentSpecific", "agent_specific_pct", "an agent-specific behavior"),
                               ("General", "general_pct", "a general software-security behavior"),
                               ("HighPriority", "high_pct", "high review priority"),
                               ("Chain", "chain_pct", "a behavioral chain")]:
        R.pct(f"FullNonCorpus{code}Pct", v1[col], population=P_NONC, meaning=f"all non-corpus skills with {meaning} (%)",
              denominator="\\FullNonCorpusSkills", source=sens.ref(variant=v1["variant"]) + f".{col}",
              note="no confidence interval was computed for this population")
    # difference between headline candidates (percentage points)
    a, b = st.rec("prev.any_reviewable"), st.rec("sens.V1.any")
    diff = 100 * a["numerator"] / a["denominator"] - 100 * b["numerator"] / b["denominator"]
    R.number("FullPrimaryMinusNonCorpusReviewablePP", diff, 1, population=f"{P_PRIM} vs {P_NONC}",
             meaning="\\FullPrimaryReviewablePct minus \\FullNonCorpusReviewablePct (percentage points)",
             source=st.ref("prev.any_reviewable") + " - " + st.ref("sens.V1.any"))


# --------------------------------------------------------------------------------------------- categories
def categories(R: Registry, S: Sources) -> None:
    R.begin("Full release, primary population: categories T1-T10 and subcategories")
    st = S.stats(STATS)
    cat = S.csv(f"{TAB}/category_prevalence.csv")
    for c in CATEGORY_ORDER:
        code = "FullPrimaryCat" + camel(c)
        row = cat.row(category=c)
        R.text(code + "Label", row["label"], population=P_PRIM, meaning=f"name of category {c}",
               source=cat.ref(category=c) + ".label")
        R.from_record(code, st, f"cat.{c}", population=P_PRIM, meaning=f"primary skills in category {c} "
                      f"({row['label']})", denominator=PRIM_DEN)
        if abs(num(row["pct"]) - num(st.rec(f"cat.{c}")["pct"])) > 1e-9:
            raise MacroError(f"category_prevalence.csv and stats.json disagree for {c}")
        R.pct(code + "OccWeightedPct", row["pct_occurrence_weighted"], population=P_PRIM,
              meaning=f"occurrence-weighted share in category {c} (%)", denominator="\\FullPrimaryOccurrences",
              source=cat.ref(category=c) + ".pct_occurrence_weighted", weighting="occurrences")
        R.pct(code + "RepoWeightedPct", row["pct_repo_weighted"], population=P_PRIM,
              meaning=f"repository-weighted share in category {c} (%)", denominator="sum of repository weights",
              source=cat.ref(category=c) + ".pct_repo_weighted", weighting="repository")
        R.count(code + "Repositories", row["repositories"], population=P_PRIM,
                meaning=f"repositories with a primary skill in category {c}", source=cat.ref(category=c))
    sub = S.csv(f"{TAB}/subcategory_prevalence.csv")
    for row in sub.rows:
        sc = row["subcategory"]
        R.from_record("FullPrimarySub" + camel(sc.replace(".", " Sub ")), st, f"sub.{sc}", population=P_PRIM,
                      meaning=f"primary skills in subcategory {sc} ({row['label']})", denominator=PRIM_DEN)


# --------------------------------------------------------------------------------------------- behaviors
def behaviors(R: Registry, S: Sources) -> None:
    R.begin("Full release, primary population: capabilities, chains, agent themes and combinations")
    st = S.stats(STATS)
    for rid in sorted(k for k in st.records if k.startswith("cap.")):
        capn = rid[4:]
        R.from_record("FullPrimaryCap" + camel(capn), st, rid, population=P_PRIM,
                      meaning=f"primary skills with capability {capn}", denominator=PRIM_DEN)
    for rid in sorted(k for k in st.records if k.startswith("chain.")):
        rule = rid[6:]
        R.from_record("FullPrimaryChainRule" + camel(rule), st, rid, population=P_PRIM,
                      meaning=f"primary skills with chain rule {rule}", denominator=PRIM_DEN)
    th = S.csv(f"{TAB}/agent_themes.csv")
    for row in th.rows:
        if row["theme"] not in THEME_CODES:
            raise MacroError(f"agent theme without a macro code: {row['theme']!r} (add it to THEME_CODES)")
        code = "FullPrimaryTheme" + THEME_CODES[row["theme"]]
        R.from_record(code, st, f"theme.{row['theme']}", population=P_PRIM,
                      meaning=f"primary skills with agent theme '{row['theme']}'", denominator=PRIM_DEN)
        R.count(code + "Repositories", row["repositories"], population=P_PRIM,
                meaning=f"repositories with agent theme '{row['theme']}'", source=th.ref(theme=row["theme"]))
    for n in (1, 2, 3):
        R.from_record(f"FullPrimaryThemesAtLeast{camel(str(n))}", st, f"theme.count_ge{n}", population=P_PRIM,
                      meaning=f"primary skills combining at least {n} agent themes", denominator=PRIM_DEN)
    pairs = S.csv(f"{TAB}/agent_theme_pairs.csv")
    for row in pairs.rows:
        a, b = THEME_CODES.get(row["a"]), THEME_CODES.get(row["b"])
        if a is None or b is None:
            raise MacroError(f"theme pair with unknown theme: {row['a']!r}, {row['b']!r}")
        a, b = sorted((a, b))
        base = f"FullPrimaryThemePair{a}With{b}"
        R.count(base + "Count", row["skills"], population=P_PRIM,
                meaning=f"primary skills with both '{row['a']}' and '{row['b']}'",
                source=pairs.ref(a=row["a"], b=row["b"]))
        R.number(base + "Lift", row["lift"], 1, population=P_PRIM,
                 meaning=f"lift (observed / expected under independence) of '{row['a']}' with '{row['b']}'",
                 source=pairs.ref(a=row["a"], b=row["b"]) + ".lift")
    # repository concentration
    rc = S.csv(f"{TAB}/repository_concentration.csv")
    for code, beh in [("All", "all primary skills"), ("Flagged", "flagged skills"), ("HighPriority", "high priority")]:
        row = rc.row(behavior=beh)
        R.pct(f"FullPrimaryTopHundredRepoShare{code}Pct", row["top100_share_pct"], population=P_PRIM,
              meaning=f"share of {beh} held by the 100 repositories with most of them (%)",
              denominator=f"{beh} in the primary population", source=rc.ref(behavior=beh) + ".top100_share_pct")
        R.pct(f"FullPrimaryTopTenRepoShare{code}Pct", row["top10_share_pct"], population=P_PRIM,
              meaning=f"share of {beh} held by the top 10 repositories (%)",
              denominator=f"{beh} in the primary population", source=rc.ref(behavior=beh) + ".top10_share_pct")
        R.number(f"FullPrimaryRepoGini{code}", row["gini"], 2, population=P_PRIM,
                 meaning=f"Gini coefficient of {beh} over repositories", source=rc.ref(behavior=beh) + ".gini")


# --------------------------------------------------------------------------------------------- evidence & reuse
def evidence_reuse(R: Registry, S: Sources) -> None:
    R.begin("Full release, primary population: evidence location and reuse")
    st = S.stats(STATS)
    total = st.rec("findings.reviewable_total")["numerator"]
    code_k = None
    for loc, code in EVIDENCE_CODES.items():
        rid = f"evidence.share.{loc}"
        R.from_record(f"FullPrimaryEvidence{code}", st, rid, population=P_PRIM,
                      meaning=f"reviewable findings located in: {loc}",
                      denominator="reviewable findings (\\FullPrimaryReviewableFindings)")
        if st.rec(rid)["denominator"] != total:
            raise MacroError(f"{rid}: denominator differs from findings.reviewable_total")
        if code == "Code":
            code_k = st.rec(rid)["numerator"]
    R.proportion("FullPrimaryEvidenceNotCode", total - code_k, total, count=False, population=P_PRIM,
                 meaning="reviewable findings outside executable code",
                 denominator="reviewable findings (\\FullPrimaryReviewableFindings)",
                 source=st.name + "#findings.reviewable_total - evidence.share.Executable code")
    R.from_record("FullPrimaryAgentSpecificFindingsOutsideCode", st, "evidence.agent_specific.outside_code",
                  population=P_PRIM, meaning="agent-specific findings outside executable code",
                  denominator="agent-specific reviewable findings")
    R.from_record("FullPrimaryGeneralFindingsOutsideCode", st, "evidence.general.outside_code", population=P_PRIM,
                  meaning="general software-security findings outside executable code",
                  denominator="general reviewable findings")
    ev = S.csv(f"{TAB}/evidence_location_by_category.csv")
    for c in CATEGORY_ORDER:
        row = ev.row(category=c)
        n = as_int(row["n"])
        R.proportion(f"FullPrimaryCat{camel(c)}EvidenceCode", as_int(row["Executable code"]), n, count=False,
                     population=P_PRIM, meaning=f"category {c} findings in executable code"
                     + (" (T8: member findings of chains)" if c == "T8" else ""),
                     denominator=f"category {c} findings ({n})", source=ev.ref(category=c))
        R.count(f"FullPrimaryCat{camel(c)}EvidenceFindings", n, population=P_PRIM,
                meaning=f"category {c} findings with a location" + (" (T8: chain member findings)" if c == "T8"
                                                                     else ""),
                source=ev.ref(category=c) + ".n")
    b = S.csv(f"{TAB}/skill_evidence_buckets.csv")
    for row in b.rows:
        R.pct("FullPrimaryFlaggedEvidenceBucket" + camel(row["bucket"].replace("/", " ").replace("+", " And ")) + "Pct",
              row["pct_of_flagged"], population=P_PRIM, meaning=f"flagged skills whose evidence is in: {row['bucket']} (%)",
              denominator=FLAG_DEN, source=b.ref(bucket=row["bucket"]) + ".pct_of_flagged")
    rb = S.csv(f"{TAB}/reuse_by_group.csv")
    for code, grp in [("Flagged", "flagged"), ("NotFlagged", "not_flagged"), ("HighPriority", "high_priority"),
                      ("AgentSpecific", "agent_specific")]:
        row = rb.row(group=grp)
        R.pct(f"FullPrimaryCopied{code}Pct", row["copied_pct"], population=P_PRIM,
              meaning=f"{grp} primary skills with at least one other identical occurrence in the dataset (%)",
              denominator=f"{grp} primary skills ({row['skills']})", source=rb.ref(group=grp) + ".copied_pct")
        R.pct(f"FullPrimaryCopiedAcrossRepos{code}Pct", row["copied_across_repos_pct"], population=P_PRIM,
              meaning=f"{grp} primary skills copied into another repository (%)",
              denominator=f"{grp} primary skills ({row['skills']})",
              source=rb.ref(group=grp) + ".copied_across_repos_pct")
    R.from_record("FullPrimaryFlaggedAllEvidenceInSkillMd", st, "reuse.flagged_all_evidence_in_skillmd",
                  population=P_PRIM, meaning="flagged skills whose evidence is entirely in SKILL.md",
                  denominator=FLAG_DEN)


# --------------------------------------------------------------------------------------------- composition
def composition(R: Registry, S: Sources) -> None:
    R.begin("Full release, primary population: package composition, size and folder completeness")
    st = S.stats(STATS)
    bs = S.csv(f"{TAB}/by_stratum.csv")
    prim = st.rec("pop.primary.skills")["numerator"]
    total = 0
    for key, code, meaning in STRATA:
        row = bs.row(bin=key)
        n = as_int(row["skills"])
        total += n
        base = f"FullPrimary{code}"
        R.count(base + "Skills", n, population=P_PRIM, meaning=meaning, source=bs.ref(bin=key) + ".skills")
        R.proportion(base + "Share", n, prim, count=False, population=P_PRIM,
                     meaning=f"{meaning} as a share of the primary population", denominator=PRIM_DEN,
                     source=bs.ref(bin=key) + " / " + st.ref("pop.primary.skills"))
        for col, sfx, m in [("any_pct", "Reviewable", "any reviewable behavior"),
                            ("agent_specific_pct", "AgentSpecific", "an agent-specific behavior"),
                            ("general_pct", "General", "a general behavior"),
                            ("high_pct", "HighPriority", "high review priority"),
                            ("chain_pct", "Chain", "a chain")]:
            R.pct(f"{base}{sfx}Pct", row[col], population=P_PRIM, meaning=f"{meaning}: {m} (%)",
                  denominator=f"\\{base}Skills", source=bs.ref(bin=key) + f".{col}")
    if total != prim:
        raise MacroError(f"strata sum {total} != primary population {prim}")
    sz = S.csv(f"{TAB}/by_skill_md_size.csv")
    for row in sz.rows:
        q = row["bin"].split()[0]  # Q1 .. Q5
        R.pct(f"FullPrimarySizeQuintile{camel(q)}ReviewablePct", row["any_pct"], population=P_PRIM,
              meaning=f"SKILL.md length quintile {row['bin']}: any reviewable behavior (%)",
              denominator=f"primary skills in quintile ({row['skills']})", source=sz.ref(bin=row["bin"]) + ".any_pct")
    fc = S.csv(f"{TAB}/by_folder_complete.csv")
    comp = fc.row(bin="complete")
    R.count("FullPrimaryCompleteFolderSkills", comp["skills"], population=P_PRIM,
            meaning="primary skills with stored text for every listed file", source=fc.ref(bin="complete"))
    for col, sfx, m in [("any_pct", "Reviewable", "any reviewable behavior"),
                        ("high_pct", "HighPriority", "high review priority")]:
        for b in ("complete", "incomplete"):
            R.pct(f"FullPrimary{camel(b)}Folder{sfx}Pct", fc.row(bin=b)[col], population=P_PRIM,
                  meaning=f"{b} folders: {m} (%)", denominator=f"primary skills with {b} folders",
                  source=fc.ref(bin=b) + f".{col}")


# --------------------------------------------------------------------------------------------- 13k sample
def sample(R: Registry, S: Sources) -> None:
    R.begin("13k official sample: frozen-analyzer census (fullsample_v33) and its comparison with the full release")
    c = S.json(CENSUS)
    for name, key, meaning in [("SampleSkills", "frame.representatives", "representatives in the official sample"),
                               ("SampleScannedSkills", "frame.scanned_ok", "sample representatives scanned"),
                               ("SampleEligibleSkills", "frame.eligible", "eligible sample representatives"),
                               ("SampleCorpusSkills", "frame.research_corpus", "eligible sample representatives in the "
                                                                               "13k research-corpus list"),
                               ("SamplePrimarySkills", "frame.primary_population", "sample primary population"),
                               ("SampleRepositories", "frame.repositories", "repositories of the sample primary "
                                                                            "population")]:
        R.count(name, c.get(key), population=P_SAMPLE, meaning=meaning, source=c.ref(key))
    R.count("SampleScanErrors", c.get("run.errors"), population=P_SAMPLE, meaning="census scan errors",
            source=c.ref("run.errors"))
    R.number("SampleScanWallSeconds", c.get("run.wall_seconds"), 0, population=P_SAMPLE,
             meaning="census wall time (s)", source=c.ref("run.wall_seconds"))
    for code, key, meaning in [("Reviewable", "any_reviewable", "any reviewable behavior"),
                               ("AgentSpecific", "any_agent_specific", "an agent-specific behavior"),
                               ("General", "any_general", "a general software-security behavior"),
                               ("Chain", "any_chain", "a behavioral chain"),
                               ("HighPriority", "high_priority", "high review priority")]:
        r = c.get(key)
        R.proportion(f"Sample{code}", r["k"], r["n"], pct=r["pct"], ci=(r["cluster_lo"], r["cluster_hi"]),
                     ci_method="repository-cluster bootstrap", check_tol=0.006, population=P_SAMPLE,
                     meaning=f"sample primary skills with {meaning}", denominator="\\SamplePrimarySkills",
                     source=c.ref(key))
    R.pct("SampleReviewableOccWeightedPct", c.get("occurrence_weighted_any_pct"), population=P_SAMPLE,
          meaning="occurrence-weighted share of sample skills with any reviewable behavior (%)",
          denominator="occurrences of sample primary skills", source=c.ref("occurrence_weighted_any_pct"),
          weighting="occurrences")
    R.pct("SampleRepoLevelReviewablePct", c.get("repos_with_flagged_skill_pct"), population=P_SAMPLE,
          meaning="sample repositories containing a flagged sample skill (%); not comparable with the full-release "
                  "repository level, because the sample holds about 1.4 skills per repository",
          denominator="\\SampleRepositories", source=c.ref("repos_with_flagged_skill_pct"),
          weighting="repository-level")
    for key, code, meaning in STRATA:
        r = c.get(("by_stratum", key))
        R.proportion(f"Sample{code}Reviewable", r["k"], r["n"], pct=r["pct"], ci=(r["wilson_lo"], r["wilson_hi"]),
                     ci_method="Wilson", check_tol=0.006, population=P_SAMPLE,
                     meaning=f"sample {meaning}: any reviewable behavior", denominator="sample skills in the stratum",
                     source=c.ref(("by_stratum", key)))
        R.count(f"Sample{code}Skills", r["n"], population=P_SAMPLE, meaning=f"sample {meaning}",
                source=c.ref(("by_stratum", key)) + ".n")
    for code, key, meaning in [("CompleteFolderReviewable", "complete_folders_only_any",
                                "sample primary skills with complete folders: any reviewable behavior"),
                               ("ExcludedReviewable", "excluded_frame_any",
                                "frame-excluded sample skills: any reviewable behavior"),
                               ("CorpusReviewable", "research_corpus_any", "sample research corpus: any reviewable "
                                                                           "behavior"),
                               ("CorpusHighPriority", "research_corpus_high", "sample research corpus: high priority")]:
        r = c.get(key)
        R.proportion(f"Sample{code}", r["k"], r["n"], pct=r["pct"], check_tol=0.006, population=P_SAMPLE,
                     meaning=meaning, denominator=f"{r['n']} sample skills", source=c.ref(key))
    # census vs full release (different populations; reported side by side, never pooled)
    st = S.stats(STATS)
    full_pct = 100 * st.rec("prev.any_reviewable")["numerator"] / st.rec("prev.any_reviewable")["denominator"]
    samp = c.get("any_reviewable")
    R.number("FullMinusSampleReviewablePP", full_pct - 100 * samp["k"] / samp["n"], 1,
             population=f"{P_PRIM} vs {P_SAMPLE}",
             meaning="\\FullPrimaryReviewablePct minus \\SampleReviewablePct (percentage points)",
             source=st.ref("prev.any_reviewable") + " - " + c.ref("any_reviewable"))
    # the sample skills inside the full-release primary population (current corpus list)
    pops = S.csv(f"{TAB}/populations.csv")
    row = pops.row(population="sample13k_primary")
    R.count("SampleInFullPrimarySkills", row["skills"], population="13k sample skills in the full-release primary "
            "population", meaning="sample skills that are in the full-release primary population (full-release corpus "
            "list; 9 fewer than \\SamplePrimarySkills)", source=pops.ref(population="sample13k_primary"))
    R.count("SampleInFullPrimaryRepositories", row["repositories"], population="13k sample skills in the full-release "
            "primary population", meaning="repositories of those sample skills",
            source=pops.ref(population="sample13k_primary"))
    svf = S.csv(f"{TAB}/sample_vs_full.csv")
    r = svf.row(measure="any_reviewable")
    R.proportion("SampleInFullPrimaryReviewable", r["sample_skills"], r["sample_n"], pct=r["sample_pct"],
                 ci=(r["sample_wilson_lo"], r["sample_wilson_hi"]), ci_method="Wilson", population="13k sample skills "
                 "in the full-release primary population", meaning="those sample skills with any reviewable behavior",
                 denominator="\\SampleInFullPrimarySkills", source=svf.ref(measure="any_reviewable"))
    within = [x for x in svf.rows if x["full_within_sample_ci"] == "True"]
    R.count("SampleVsFullMeasures", len(svf.rows), population="13k sample vs full release",
            meaning="measures compared between sample and full release", source=svf.name)
    R.count("SampleVsFullMeasuresWithinCI", len(within), population="13k sample vs full release",
            meaning="measures whose full-release value lies inside the sample's Wilson 95% CI",
            source=svf.name + " (full_within_sample_ci = True)")
    absent = [x for x in svf.rows if x["absent_in_sample"] == "True"]
    R.count("SampleVsFullMeasuresAbsentInSample", len(absent), population="13k sample vs full release",
            meaning="measures (categories, capabilities, chain rules) with zero sample skills but present in the full "
                    "release", source=svf.name + " (absent_in_sample = True)")


# --------------------------------------------------------------------------------------------- sensitivity
def sensitivity(R: Registry, S: Sources) -> None:
    R.begin("Full release: sensitivity variants V0-V11")
    st = S.stats(STATS)
    sens = S.csv(f"{TAB}/sensitivity.csv")
    pops = []
    for row in sens.rows:
        vid = row["variant"].split()[0]  # V0 .. V11
        base = "FullSens" + camel(vid)
        rid = f"sens.{vid}.any"
        R.from_record(base + "Reviewable", st, rid, population=row["variant"],
                      meaning=f"sensitivity {row['variant']}: any reviewable behavior",
                      denominator=f"skills (or weights) of variant {vid}")
        R.count(base + "Skills", row["skills"], population=row["variant"], meaning=f"skills in {row['variant']}",
                source=sens.ref(variant=row["variant"]) + ".skills")
        for col, sfx in [("agent_specific_pct", "AgentSpecific"), ("high_pct", "HighPriority")]:
            R.pct(f"{base}{sfx}Pct", row[col], population=row["variant"],
                  meaning=f"sensitivity {row['variant']}: {sfx} (%)", denominator=f"skills (or weights) of {vid}",
                  source=sens.ref(variant=row["variant"]) + f".{col}")
        if "weighted" not in row["variant"]:
            pops.append((num(row["any_pct"]), vid))
    lo, hi = min(pops), max(pops)
    R.count("FullSensPopulationVariants", len(pops), population="sensitivity variants",
            meaning="unweighted population variants (V0-V9) compared", source=sens.name + " (variants without "
            "'weighted' in the name)")
    R.count("FullSensVariants", len(sens.rows), population="sensitivity variants",
            meaning="all sensitivity variants including the two weightings (V10, V11)", source=sens.name)
    R.pct("FullSensPopulationVariantsMinReviewablePct", lo[0], population="sensitivity variants",
          meaning=f"lowest any-reviewable rate over the unweighted population variants (%), variant {lo[1]}",
          source=sens.name + f" (min any_pct over V0-V9 = {lo[1]})")
    R.pct("FullSensPopulationVariantsMaxReviewablePct", hi[0], population="sensitivity variants",
          meaning=f"highest any-reviewable rate over the unweighted population variants (%), variant {hi[1]}",
          source=sens.name + f" (max any_pct over V0-V9 = {hi[1]})")


# --------------------------------------------------------------------------------------------- initial 1,000
def initial(R: Registry, S: Sources) -> None:
    R.begin("Initial 1,000-skill comparison (main1000, seed 2030): Cisco 2.3.1 x 4 configurations, prototype V3.1")
    s = S.json(f"{MAIN}/summary.json")
    R.count("InitialSkills", s.get("skills"), population=P_INIT, meaning="skills sampled", source=s.ref("skills"))
    for key, code, meaning in STRATA:
        R.count(f"Initial{code}Skills", s.get(("skills_per_stratum", key)), population=P_INIT,
                meaning=f"sampled {meaning}", source=s.ref(("skills_per_stratum", key)))
    R.count("InitialPrimarySkills", s.get("scans.primary_analysis_set_skills"), population=P_INIT,
            meaning="skills with all four Cisco configurations complete (primary analysis set)",
            source=s.ref("scans.primary_analysis_set_skills"))
    R.count("InitialExcludedSkills", s.get("scans.excluded_from_primary.skills"), population=P_INIT,
            meaning="skills excluded from the primary analysis set", source=s.ref("scans.excluded_from_primary.skills"))
    R.count("InitialCiscoScans", s.get("scans.total"), population=P_INIT, meaning="Cisco scans executed (4 per skill)",
            source=s.ref("scans.total"))
    for st_, code in [("COMPLETE", "Complete"), ("PARTIAL", "Partial"), ("CONTRACT_ONLY", "ContractOnly"),
                      ("FAILED_SCANNER_ERROR", "Failed")]:
        R.count(f"InitialCiscoScans{code}", s.get(("scans", "statuses", st_)), population=P_INIT,
                meaning=f"Cisco scans with status {st_}", source=s.ref(("scans", "statuses", st_)))
    R.number("InitialCiscoMeanSecondsPerScan", s.get("scans.wall_seconds_mean"), 1, population=P_INIT,
             meaning="mean Cisco wall time per scan (s)", source=s.ref("scans.wall_seconds_mean"))
    R.number("InitialCiscoWallHours", s.get("scans.wall_hours_total"), 1, population=P_INIT,
             meaning="total Cisco wall time (h)", source=s.ref("scans.wall_hours_total"))
    cb = S.csv(f"{MAIN}/tables/cisco_by_configuration.csv")
    for cfg, code in [("SKILL.md only | default", "SkillMdDefault"), ("SKILL.md only | behavioral",
                                                                      "SkillMdBehavioral"),
                      ("Full folder | default", "FullFolderDefault"), ("Full folder | behavioral",
                                                                       "FullFolderBehavioral")]:
        m = f"Cisco security finding: {cfg}"
        row = cb.row(measure=m)
        R.count(f"InitialCisco{code}Flagged", row["skills_flagged"], population=P_INIT,
                meaning=f"skills with a Cisco security finding, configuration '{cfg}' (unweighted count)",
                denominator="\\InitialPrimarySkills", source=cb.ref(measure=m) + ".skills_flagged")
        R.stated_pct(f"InitialCisco{code}", row["weighted_pct"], ci=parse_ci(row["weighted_ci95"], m),
                     ci_method="stratified normal approximation", population=P_INIT,
                     meaning=f"design-weighted share of skills with a Cisco security finding, configuration '{cfg}'",
                     denominator="\\InitialPrimarySkills (design-weighted)", source=cb.ref(measure=m) + ".weighted_pct",
                     weighting="design weights (stratified sample)")
        R.count(f"InitialCisco{code}Findings", row["findings_total"], population=P_INIT,
                meaning=f"Cisco security findings, configuration '{cfg}'", source=cb.ref(measure=m))
    R.count("InitialSkillsOnlyVisibleInFullFolder", s.get("skill_only_vs_full.skills_with_findings_only_visible_in_full_folder"),
            population=P_INIT, meaning="skills whose Cisco findings appear only in the full-folder scan",
            source=s.ref("skill_only_vs_full.skills_with_findings_only_visible_in_full_folder"))
    R.count("InitialCiscoFindingsOutsideSkillMd", s.get("skill_only_vs_full.full_folder_findings_outside_SKILL_md"),
            population=P_INIT, meaning="Cisco full-folder findings located outside SKILL.md",
            source=s.ref("skill_only_vs_full.full_folder_findings_outside_SKILL_md"))
    R.count("InitialProtoVThreeOneBehaviors", s.get("skillguard.behaviors"), population=P_INIT,
            meaning="behaviors reported by prototype V3.1", source=s.ref("skillguard.behaviors"))
    R.count("InitialProtoVThreeOneFlagged", s.get("skillguard.skills_with_behavior"), population=P_INIT,
            meaning="skills with a prototype V3.1 behavior (unweighted)", source=s.ref("skillguard.skills_with_behavior"))
    R.stated_pct("InitialProtoVThreeOneFlagged", s.get("skillguard.weighted_pct_any"),
                 ci=tuple(s.get("skillguard.weighted_ci95_any")), ci_method="stratified normal approximation",
                 population=P_INIT, meaning="design-weighted share of skills with a prototype V3.1 behavior",
                 denominator="\\InitialSkills (design-weighted)", source=s.ref("skillguard.weighted_pct_any"),
                 weighting="design weights (stratified sample)")
    for key, code in [("skillguard_and_cisco", "Both"), ("skillguard_only", "ProtoOnly"),
                      ("cisco_only", "CiscoOnly"), ("neither", "Neither")]:
        R.count(f"InitialCooccurrence{code}", s.get(("skill_level_cooccurrence_full_folder", key)), population=P_INIT,
                meaning=f"primary-set skills: prototype V3.1 and Cisco full-folder co-occurrence '{key}' (not agreement)",
                denominator="\\InitialPrimarySkills", source=s.ref(("skill_level_cooccurrence_full_folder", key)))


# --------------------------------------------------------------------------------------------- extended 1,000
def extended(R: Registry, S: Sources) -> None:
    R.begin("Extended 1,000-skill comparison (next1000, seed 2031): Cisco, MalSkills, prototypes V3.1/V3.2")
    s = S.json(f"{NEXT}/summary.json")
    R.count("ExtendedSkills", s.get("execution.skills_in_runs"), population=P_EXT, meaning="skills sampled and scanned",
            source=s.ref("execution.skills_in_runs"))
    R.count("ExtendedOpenSkills", len(S.csv("next1000/manifests/open_skill_ids.csv").rows), population=P_EXT,
            meaning="open skills (development set)", source="results/skillguard_runs/next1000/manifests/"
            "open_skill_ids.csv (rows)")
    R.count("ExtendedLockboxSkills", len(S.csv("next1000/manifests/lockbox_skill_ids.csv").rows), population=P_EXT,
            meaning="lockbox skills (held out)", source="results/skillguard_runs/next1000/manifests/"
            "lockbox_skill_ids.csv (rows)")
    R.count("ExtendedUsableAllTools", s.get("overlap.skills_usable_by_all_three"), population=P_EXT,
            meaning="skills with usable results from all three tools", source=s.ref("overlap.skills_usable_by_all_three"))
    R.count("ExtendedCiscoAllConfigsComplete", s.get("execution.cisco_core_all4_complete"), population=P_EXT,
            meaning="skills with all four Cisco configurations complete",
            source=s.ref("execution.cisco_core_all4_complete"))
    R.count("ExtendedMalSkillsMaliciousVerdicts", s.get("malskills_verdicts.malicious"), population=P_EXT,
            meaning="skills with a MalSkills 'malicious' verdict (all 1,000)", source=s.ref("malskills_verdicts.malicious"))
    R.count("ExtendedAtrFindings", s.get("atr_findings_total"), population=P_EXT,
            meaning="Cisco ATR rule-pack findings", source=s.ref("atr_findings_total"))
    pv = S.csv(f"{NEXT}/prevalence.csv")
    sub = "excluding research-corpus repositories"
    for meas, code, meaning in [
        ("cisco_core_full_behavioral", "CiscoFullFolderBehavioral", "a Cisco security finding (full folder, behavioral)"),
        ("cisco_core_skillmd_default", "CiscoSkillMdDefault", "a Cisco security finding (SKILL.md only, default)"),
        ("cisco_atr_any", "CiscoAtrAny", "any Cisco ATR finding"),
        ("malskills_malicious", "MalSkillsMalicious", "a MalSkills malicious verdict"),
        ("malskills_any_sso", "MalSkillsAnySso", "any MalSkills suspicious-security observation"),
        ("skillguard_v31_any", "ProtoVThreeOneAny", "any prototype V3.1 behavior"),
        ("skillguard_v32_reviewable", "ProtoVThreeTwoReviewable", "a prototype V3.2 reviewable behavior"),
        ("skillguard_v32_high", "ProtoVThreeTwoHigh", "a prototype V3.2 high-priority behavior"),
        ("skillguard_v32_agent_specific", "ProtoVThreeTwoAgentSpecific", "a prototype V3.2 agent-specific behavior"),
    ]:
        row = pv.row(subset=sub, measure=meas)
        R.count(f"Extended{code}Flagged", row["skills_flagged"], population=P_EXT + ", excluding research corpus",
                meaning=f"skills with {meaning} (unweighted count)", denominator=f"Extended{code}N",
                source=pv.ref(subset=sub, measure=meas) + ".skills_flagged")
        R.count(f"Extended{code}N", row["n"], population=P_EXT + ", excluding research corpus",
                meaning=f"skills with usable results for: {meaning}", source=pv.ref(subset=sub, measure=meas) + ".n")
        R.stated_pct(f"Extended{code}", row["weighted_pct"], ci=parse_ci(row["weighted_ci95"], meas),
                     ci_method="stratified normal approximation", population=P_EXT + ", excluding research corpus",
                     meaning=f"design-weighted share of skills with {meaning}", denominator=f"\\Extended{code}N",
                     source=pv.ref(subset=sub, measure=meas) + ".weighted_pct",
                     weighting="design weights (stratified sample)")


# --------------------------------------------------------------------------------------------- development
def development(R: Registry, S: Sources) -> None:
    R.begin("V3.3 development set (next1000 open 750; AI-assisted labels; tuning data, not an evaluation)")
    s = S.json("v33_dev/eval/summary.json")
    R.count("DevSkills", s.get("skills"), population=P_DEV, meaning="development skills", source=s.ref("skills"))
    f = S.json("v33_dev/eval/final_metrics.json")
    R.count("DevProtoVThreeTwoAssessedItems", f.get(("v3.2_assessed_items", "n")), population=P_DEV,
            meaning="prototype V3.2 alerts assessed on the development set", source=f.ref(("v3.2_assessed_items", "n")))
    R.count("DevSkillFathomLabelledItems", f.get(("v3.3_all_labelled_items", "n")), population=P_DEV,
            meaning="V3.3 alerts labelled on the development set", source=f.ref(("v3.3_all_labelled_items", "n")))
    for code, key in [("ProtoVThreeTwo", "v3.2_assessed_items"), ("SkillFathom", "v3.3_all_labelled_items")]:
        d = f.get((key,))
        for m, sfx in [("correct", "Correct"), ("correct_accurate", "CorrectLabel"), ("relevant", "Relevant")]:
            R.proportion(f"Dev{code}{sfx}", d[m], d["n"], pct=d[f"{m}_pct"], check_tol=0.06, population=P_DEV,
                         meaning=f"development alerts judged {m.replace('_', ' + ')} (AI-assisted labels)",
                         denominator=f"assessed development alerts ({d['n']})", source=f.ref((key, m)))
    b = S.json("v33_dev/benchmark/benchmark_v33.json")
    R.count("DevBenchmarkCases", b.get(("summary", "v3.3_cases_on_v3.3", "cases")), population=P_DEV,
            meaning="V3.3 regression benchmark cases", source=b.ref(("summary", "v3.3_cases_on_v3.3", "cases")))
    R.count("DevBenchmarkCasesPassed", b.get(("summary", "v3.3_cases_on_v3.3", "cases_all_pass")), population=P_DEV,
            meaning="V3.3 benchmark cases passed by V3.3", source=b.ref(("summary", "v3.3_cases_on_v3.3",
                                                                        "cases_all_pass")))


# --------------------------------------------------------------------------------------------- held-out
def heldout(R: Registry, S: Sources) -> None:
    R.begin("Held-out lockbox evaluation (250 skills; blind AI-assisted labels with a second rater; not human-validated)")
    s = S.json(f"{HELD}/summary.json")
    fz = S.json(f"{HELD}/freeze.json")
    R.count("HeldoutSkills", fz.get("lockbox_skills"), population=P_HELD, meaning="lockbox skills",
            source=fz.ref("lockbox_skills"))
    R.count("HeldoutSealedFilesOk", fz.get("sealed_files_ok"), population=P_HELD,
            meaning="sealed lockbox files verified unchanged before evaluation", source=fz.ref("sealed_files_ok"))
    R.count("HeldoutAlertsAssessed", s.get("items_assessed"), population=P_HELD,
            meaning="alerts assessed across all tools", source=s.ref("items_assessed"))
    R.count("HeldoutRecallAuditSkills", s.get("audit_skills"), population=P_HELD,
            meaning="skills audited line by line for recall", source=s.ref("audit_skills"))
    R.count("HeldoutRecallAuditBehaviors", s.get("audit_behaviors"), population=P_HELD,
            meaning="behaviors recorded in the recall audit (all relevance levels)", source=s.ref("audit_behaviors"))
    n73 = s.get(("recall_audit", "skillguard_v3.3", "n"))
    for _, key, *_rest in HELD_TOOLS:
        if s.get(("recall_audit", key, "n")) != n73:
            raise MacroError("recall audit denominators differ between tools")
    R.count("HeldoutRecallBehaviors", n73, population=P_HELD,
            meaning="security-relevant behaviors in the recall audit (recall denominator)",
            source=s.ref(("recall_audit", "skillguard_v3.3", "n")))
    R.count("HeldoutRecallAnyToolFound", s.get(("recall_audit", "any_tool", "found")), population=P_HELD,
            meaning="audited behaviors found by at least one of the five tools (the three final tools and prototypes "
                    "V3.1 and V3.2); see \\HeldoutRecallFinalAnyFound for the three final tools",
            denominator="\\HeldoutRecallBehaviors",
            source=s.ref(("recall_audit", "any_tool", "found")))
    R.count("HeldoutRecallConcerningBehaviors", s.get(("recall_concerning", "skillguard_v3.3", "n")),
            population=P_HELD, meaning="concerning behaviors in the recall audit",
            source=s.ref(("recall_concerning", "skillguard_v3.3", "n")))
    R.count("HeldoutMalSkillsMaliciousFlagged", s.get(("skills_flagged_of_250", "malskills_malicious")),
            population=P_HELD, meaning="lockbox skills with a MalSkills malicious verdict",
            source=s.ref(("skills_flagged_of_250", "malskills_malicious")))
    tc = S.csv(f"{HELD}/tables/tool_comparison.csv")
    ci = S.csv(f"{HELD}/tables/tool_comparison_ci.csv")
    cs = S.csv(f"{HELD}/tables/contamination_sensitivity.csv")
    for code, key, tname, rkey, fkey, label in HELD_TOOLS:
        b = f"Heldout{code}"
        pt = s.get(("per_tool", key))
        crow, irow = tc.row(tool=tname), ci.row(tool=key)
        if as_int(crow["alerts_assessed"]) != as_int(pt["n"]):
            raise MacroError(f"held-out alerts for {key}: tool_comparison.csv and summary.json disagree")
        pop = P_HELD + f", {label}"
        R.count(b + "SkillsFlagged", s.get(("skills_flagged_of_250", fkey)), population=pop,
                meaning=f"lockbox skills flagged by {label}", denominator="\\HeldoutSkills",
                source=s.ref(("skills_flagged_of_250", fkey)))
        R.count(b + "Alerts", pt["n"], population=pop, meaning=f"{label} alerts assessed (sampled for Cisco and "
                "MalSkills)", source=s.ref(("per_tool", key, "n")))
        R.number(b + "AlertsWeighted", pt["weighted_n"], 0, population=pop,
                 meaning=f"{label} alerts represented after inverse-probability weighting",
                 source=s.ref(("per_tool", key, "weighted_n")))
        for m, sfx, cicol, meaning in [
            ("correct_pct", "Correct", "correct_ci95", "alerts that are correct (the behavior is present)"),
            ("correct_accurate_pct", "CorrectLabel", "correct_accurate_ci95",
             "alerts that are correct and correctly classified"),
            ("relevant_pct", "Relevant", "relevant_ci95", "alerts that are security-relevant"),
        ]:
            R.stated_pct(b + sfx, pt[m], ci=parse_ci(irow[cicol], f"{key} {cicol}"),
                         ci_method="skill-cluster bootstrap", population=pop, meaning=f"{label}: {meaning}",
                         denominator=f"\\{b}Alerts (weighted by inverse sampling probability)",
                         source=s.ref(("per_tool", key, m)), weighting="inverse sampling probability")
        R.count(b + "Concerning", pt["concerning"], population=pop, meaning=f"{label} alerts judged concerning",
                source=s.ref(("per_tool", key, "concerning")))
        ex = s.get(("exclusive_items_by_location", key))
        R.stated_pct(b + "ExclusiveCorrect", ex["correct_pct"], population=pop,
                     meaning=f"{label}: correctness of alerts at locations no other tool flagged",
                     denominator=f"{ex['n']} exclusive alerts (weighted)",
                     source=s.ref(("exclusive_items_by_location", key, "correct_pct")))
        R.stated_pct(b + "ExclusiveRelevant", ex["relevant_pct"], population=pop,
                     meaning=f"{label}: security relevance of alerts at locations no other tool flagged",
                     denominator=f"{ex['n']} exclusive alerts (weighted)",
                     source=s.ref(("exclusive_items_by_location", key, "relevant_pct")))
        ra = s.get(("recall_audit", key))
        R.proportion(b + "Recall", ra["found"], ra["n"], population=pop,
                     meaning=f"{label}: audited security-relevant behaviors with an alert within 3 lines",
                     denominator="\\HeldoutRecallBehaviors", source=s.ref(("recall_audit", key)))
        rc = s.get(("recall_concerning", key))
        R.count(b + "RecallConcerningFound", rc["found"], population=pop,
                meaning=f"{label}: concerning audited behaviors found", denominator="\\HeldoutRecallConcerningBehaviors",
                source=s.ref(("recall_concerning", key, "found")))
        R.count(b + "BehaviorsInFlaggedSkills", s.get(("recall_skill_level", key, "behaviors_in_flagged_skills")),
                population=pop, meaning=f"{label}: audited behaviors in skills the tool flagged at all",
                denominator="\\HeldoutRecallBehaviors",
                source=s.ref(("recall_skill_level", key, "behaviors_in_flagged_skills")))
        rt = s.get(("runtime", rkey))
        R.number(b + "MedianMs", rt["median_ms"], 1, population=pop, meaning=f"{label}: median time per skill (ms)",
                 source=s.ref(("runtime", rkey, "median_ms")))
        R.number(b + "TotalSeconds", rt["total_s"], 1, population=pop,
                 meaning=f"{label}: total time for the 250 skills (s)", source=s.ref(("runtime", rkey, "total_s")))
        for subset, sfx in [("minus_near_dup_and_corpus", "NoNearDup"), ("minus_also_shared_repos", "NoSharedRepos")]:
            row = cs.row(subset=subset, tool=key)
            for m, msfx in [("correct_pct", "Correct"), ("relevant_pct", "Relevant")]:
                R.pct(f"{b}{msfx}{sfx}Pct", row[m], population=pop,
                      meaning=f"{label}: {m.replace('_pct', '')} after removing {subset.replace('_', ' ')} "
                              f"({row['skills_excluded']} skills) (%)",
                      denominator=f"{row['n']} alerts", source=cs.ref(subset=subset, tool=key) + f".{m}")
    ra = S.csv(f"{HELD}/tables/rater_agreement.csv")
    for field, code in [("detection", "Detection"), ("context_label", "Label"), ("security_relevance", "Relevance")]:
        row = ra.row(field=field)
        R.number(f"HeldoutRaterKappa{code}", row["cohen_kappa"], 2, population=P_HELD,
                 meaning=f"Cohen's kappa between the two AI-assisted raters: {field}",
                 denominator=f"{row['n']} double-labelled alerts", source=ra.ref(field=field) + ".cohen_kappa")
    R.count("HeldoutRaterItems", ra.row(field="detection")["n"], population=P_HELD,
            meaning="alerts labelled by the second rater", source=ra.ref(field="detection") + ".n")


# ------------------------------------------------------------------------- held-out recall by behavior family
# The recall audit's raters assigned each behavior an `expanded_category` from the assessment protocol's list
# (heldout_v33/HELDOUT_PROTOCOL.md). For the paper these are mapped, by name, to the analyzer's T1-T10 categories
# (the analyzer subcategory each corresponds to is given). Categories without a clear counterpart stay unmapped.
# This mapping was made for the paper figure, after the audit; it is not part of the audit protocol.
AUDIT_TAXONOMY = {
    "instruction_injection_hidden": "T1",         # T1.2 hidden instructions
    "indirect_prompt_injection_exposure": "T1",   # T1.7 untrusted-content ingestion
    "untrusted_tool_output_trust": "T1",          # instruction/context manipulation through tool output
    "agent_oversight_bypass": "T2",               # T2.1 approval-bypass instructions
    "tool_preapproval": "T2",                     # T2.2 tool pre-approval
    "financial_or_irreversible_action": "T2",     # T2.3 outward actions without confirmation
    "external_agent_delegation": "T2",            # T2.4 launching external agent programs
    "agent_config_persistence": "T3",             # T3.1/T3.3 agent settings, rules and memory files
    "os_persistence": "T3",                       # T3.5 operating-system persistence
    "credential_access": "T4", "secret_exposure": "T4",   # T4.2/T4.4
    "browser_session_abuse": "T4",                # T4.5 browser session and cookie reuse
    "sensitive_data_pii": "T4",                   # T4.6 personal data stores
    "data_exfiltration": "T5", "network_egress_benign": "T5",
    "remote_code_execution": "T6", "command_injection": "T6", "code_injection_eval": "T6",
    "unsafe_deserialization": "T6", "obfuscation": "T6",
    "destructive_operation": "T6",                # T6.5 destructive operations
    "supply_chain_unpinned": "T7", "supply_chain_install_hook": "T7",   # T7.1/T7.4
    "metadata_mismatch": "T8",                    # T8.1/T8.6 declared vs observed behavior
    "privilege_escalation_sudo": "T9",            # T9.1
    "insecure_transport_tls": "T9",               # T9.3
}
AGENT_FAMILIES = ("T1", "T2", "T3")
RECALL_MIN_ROW = 5          # a general family is shown on its own row only with at least this many audited behaviors
RECALL_TOOLS = [("SkillFathom", "skillguard_v3.3"), ("Cisco", "cisco"), ("MalSkills", "malskills")]
ALL_AUDIT_TOOLS = ["skillguard_v3.1", "skillguard_v3.2", "skillguard_v3.3", "cisco", "malskills"]


def recall_families(S: Sources) -> dict:
    """Group the security-relevant audited behaviors by family and verify the grouping against summary.json.

    Returns {"rows": [(code, label, families, kind)], "counts": {code: {"n": .., tool: found, "any": ..}},
    "unmapped": [...]}. Raises MacroError if the per-behavior table does not reproduce the stored per-category
    counts or the overall recall of each tool."""
    s = S.json(f"{HELD}/summary.json")
    tab = S.csv(f"{HELD}/tables/recall_audit.csv")
    rel = [r for r in tab.rows if r["security_relevance"] in ("concerning", "reviewable")]
    found = lambda r, t: r[f"found_{t}"] == "True"   # noqa: E731
    # 1 the per-behavior table reproduces summary.json's recall_by_category (category x set of tools that found it)
    combo = {}
    for r in rel:
        k = f"{r['expanded_category']}|{'+'.join(t for t in ALL_AUDIT_TOOLS if found(r, t)) or 'none'}"
        combo[k] = combo.get(k, 0) + 1
    if combo != s.get("recall_by_category"):
        raise MacroError("recall_audit.csv does not reproduce summary.json recall_by_category")
    # 2 and the overall recall of every tool, and the five-tool any-tool count
    for t in ALL_AUDIT_TOOLS:
        if len(rel) != s.get(("recall_audit", t, "n")) or sum(found(r, t) for r in rel) != s.get(("recall_audit", t, "found")):
            raise MacroError(f"recall_audit.csv does not reproduce the overall recall of {t}")
    if sum(any(found(r, t) for t in ALL_AUDIT_TOOLS) for r in rel) != s.get(("recall_audit", "any_tool", "found")):
        raise MacroError("recall_audit.csv does not reproduce recall_audit.any_tool")
    fam = lambda r: AUDIT_TAXONOMY.get(r["expanded_category"], "unmapped")   # noqa: E731
    size = {}
    for r in rel:
        size[fam(r)] = size.get(fam(r), 0) + 1
    cp = S.csv(f"{TAB}/category_prevalence.csv")
    names = {c: cp.row(category=c)["label"] for c in CATEGORY_ORDER}
    rows = [(camel(f), f"{f} {names[f]}", (f,), "agent") for f in AGENT_FAMILIES]
    rows.append(("AgentSpecific", "Agent-specific (T1\u2013T3)", AGENT_FAMILIES, "agent-subtotal"))
    general = [f for f in sorted(size, key=lambda x: (x == "unmapped", int(x[1:]) if x != "unmapped" else 0))
               if f not in AGENT_FAMILIES]
    single = [f for f in general if f != "unmapped" and size[f] >= RECALL_MIN_ROW]
    pooled = [f for f in general if f not in single]
    rows += [(camel(f), f"{f} {names[f]}", (f,), "general") for f in single]
    if pooled:
        lab = ", ".join(p for p in pooled if p != "unmapped") + (" and unmapped" if "unmapped" in pooled else "")
        rows.append(("OtherFamilies", f"Other ({lab})", tuple(pooled), "general"))
    rows.append(("General", "General (T4\u2013T10, unmapped)", tuple(general), "general-subtotal"))
    rows.append(("All", "All audited behaviors", tuple(size), "total"))
    counts = {}
    for code, _, fams, _ in rows:
        sub = [r for r in rel if fam(r) in fams]
        c = {"n": len(sub), "any": sum(any(found(r, t) for _, t in RECALL_TOOLS) for r in sub)}
        for tc, t in RECALL_TOOLS:
            c[tc] = sum(found(r, t) for r in sub)
        counts[code] = c
    parts = [c for code, *_ , kind in rows if kind in ("agent", "general") for c in [counts[code]]]
    for k in ["n", "any"] + [tc for tc, _ in RECALL_TOOLS]:
        if sum(p[k] for p in parts) != counts["All"][k]:
            raise MacroError(f"recall family rows do not add up to the total ({k})")
    for tc, t in RECALL_TOOLS:
        if counts["All"][tc] != s.get(("recall_audit", t, "found")):
            raise MacroError(f"recall family total for {tc} differs from summary.json")
    return {"rows": rows, "counts": counts, "unmapped": sorted({r["expanded_category"] for r in rel
                                                                if fam(r) == "unmapped"}),
            "ref": tab.ref()}


def heldout_recall_families(R: Registry, S: Sources) -> None:
    R.begin("Held-out recall audit by behavior family (AI-assisted audit; behaviors found = an alert within 3 lines "
            "of the audited location; family mapping made for the paper)")
    rf = recall_families(S)
    src = f"{HELD}/tables/recall_audit.csv (security-relevant rows; expanded_category mapped by macro_specs.AUDIT_TAXONOMY)"
    R.count("HeldoutRecallFinalAnyFound", rf["counts"]["All"]["any"], population=P_HELD,
            meaning="audited behaviors found by at least one of the three final tools (analyzer, Cisco, MalSkills); "
                    "\\HeldoutRecallAnyToolFound also counts the two prototypes",
            denominator="\\HeldoutRecallBehaviors", source=src)
    R.count("HeldoutRecallMinRow", RECALL_MIN_ROW, population=P_HELD,
            meaning="minimum audited behaviors for a general family to get its own row in the recall figure",
            source="results/skillguard_runs/paper/macro_specs.py#RECALL_MIN_ROW")
    for code, label, fams, kind in rf["rows"]:
        if code == "All":
            continue
        c = rf["counts"][code]
        b = f"HeldoutRecall{code}"
        R.count(b + "Behaviors", c["n"], population=P_HELD, meaning=f"audited security-relevant behaviors: {label}",
                denominator="\\HeldoutRecallBehaviors", source=src)
        for tc, _ in RECALL_TOOLS:
            R.count(f"{b}{tc}Found", c[tc], population=P_HELD + f", {tc}",
                    meaning=f"{label}: behaviors found by {tc}", denominator=f"\\{b}Behaviors", source=src)
        R.count(b + "AnyFound", c["any"], population=P_HELD,
                meaning=f"{label}: behaviors found by at least one of the three final tools",
                denominator=f"\\{b}Behaviors", source=src)


# --------------------------------------------------------------------------------------------- exploratory
def exploratory(R: Registry, S: Sources) -> None:
    R.begin("Exploratory review (78 purposively selected skills; AI-assisted, qualitative; not a prevalence estimate)")
    a = S.csv(f"{FD}/exploratory/assessments_all.csv")
    n = len(a.rows)
    R.count("ExploreSkills", n, population=P_EXP, meaning="skills reviewed", source=a.name + " (rows)")
    strata = sorted({r["stratum"] for r in a.rows})
    for s_ in strata:
        R.count("ExploreStratum" + camel(s_.split("_", 1)[0]) + "Skills", len(a.where(stratum=s_)), population=P_EXP,
                meaning=f"skills reviewed in stratum {s_}", source=a.ref(stratum=s_))
    R.count("ExploreStrata", len(strata), population=P_EXP, meaning="selection strata", source=a.name)
    R.count("ExploreReviewerGroups", len({r["group"] for r in a.rows}), population=P_EXP,
            meaning="independent reviewer groups", source=a.name + " (distinct group)")
    for v, code in [("concerning", "Concerning"), ("reviewable", "Reviewable"), ("benign_capability", "BenignCapability"),
                    ("none", "NotRelevant")]:
        R.proportion("ExploreRelevance" + code, len(a.where(security_relevance=v)), n, population=P_EXP,
                     meaning=f"reviewed skills judged '{v}'", denominator="\\ExploreSkills",
                     source=a.ref(security_relevance=v))
    applicable = [r for r in a.rows if r["skillfathom_detected"] != "n/a"]
    R.count("ExploreDetectionApplicable", len(applicable), population=P_EXP,
            meaning="reviewed skills with a behavior the analyzer could detect (detection not 'n/a')",
            source=a.name + " (skillfathom_detected != n/a)")
    for v, code in [("yes", "Yes"), ("partial", "Partial"), ("no", "No")]:
        R.proportion("ExploreDetected" + code, len(a.where(skillfathom_detected=v)), len(applicable), population=P_EXP,
                     meaning=f"applicable reviewed skills where the analyzer's detection was '{v}'",
                     denominator="\\ExploreDetectionApplicable", source=a.ref(skillfathom_detected=v))
    R.proportion("ExploreDetectionGap", len(a.where(potential_detection_gap="True")), n, population=P_EXP,
                 meaning="reviewed skills with a potential detection gap", denominator="\\ExploreSkills",
                 source=a.ref(potential_detection_gap="True"))
    R.count("ExploreCaseStudyCandidates", len(a.where(case_study_candidate="True")), population=P_EXP,
            meaning="reviewed skills nominated as case-study candidates", source=a.ref(case_study_candidate="True"))
    unfl = a.where(stratum="E_unflagged")
    missed = [r for r in unfl if r["security_relevance"] in ("reviewable", "concerning")]
    R.count("ExploreUnflaggedMissed", len(missed), population=P_EXP,
            meaning="random unflagged skills with a reviewable or concerning behavior the analyzer did not report",
            denominator="\\ExploreStratumESkills", source=a.ref(stratum="E_unflagged") + " (relevance reviewable or "
                                                                                       "concerning)")
    probe = a.where(stratum="F_probe")
    R.count("ExploreProbeMissed", len([r for r in probe if r["security_relevance"] in ("reviewable", "concerning")]),
            population=P_EXP, meaning="keyword-probe unflagged skills with a reviewable or concerning behavior",
            denominator="\\ExploreStratumFSkills", source=a.ref(stratum="F_probe"))
    log = S.text(f"{FD}/exploratory/DISCOVERY_LOG.md")
    R.count("ExploreDetectionGapDiscoveries", log.count(r"^### D\d+\."), population=P_EXP,
            meaning="detection-gap discoveries (D1-D12) in the discovery log", source=log.name + " (### D<n>. headings)")
    R.count("ExploreFalsePositivePatterns", log.count(r"^\| D\d+ \|"), population=P_EXP,
            meaning="false-positive patterns (D13-D20) in the discovery log", source=log.name + " (| D<n> | table rows)")
    R.count("ExploreCaseStudies", S.text(f"{FD}/CASE_STUDIES.md").count(r"^## CS-\d+ "), population=P_EXP,
            meaning="case studies written", source=f"results/skillguard_runs/{FD}/CASE_STUDIES.md (## CS-<n> headings)")
    R.count("ExploreProposedRules", S.text(f"{FD}/PROPOSED_RULES.md").count(r"^\| PR-\d+ \|"), population=P_EXP,
            meaning="proposed detection and precision rules (not applied)",
            source=f"results/skillguard_runs/{FD}/PROPOSED_RULES.md (| PR-<n> | rows)")
    pr = S.csv(f"{FD}/exploratory/probe_prevalence.csv")
    for row in pr.rows:
        pid = row["probe"].split("_", 1)[0]  # D1 .. D12
        base = "ExploreProbe" + camel(pid)
        R.count(base + "Skills", row["skills_matching"], population=P_PRIM + " (keyword probe)",
                meaning=f"primary skills matching keyword probe {row['probe']} (upper bound; regex match, not a "
                        "verified behavior)", source=pr.ref(probe=row["probe"]) + ".skills_matching")
        R.count(base + "Flagged", row["of_which_flagged_by_skillfathom"], population=P_PRIM + " (keyword probe)",
                meaning=f"of those, skills the analyzer flags for any behavior", denominator=f"\\{base}Skills",
                source=pr.ref(probe=row["probe"]) + ".of_which_flagged_by_skillfathom")
