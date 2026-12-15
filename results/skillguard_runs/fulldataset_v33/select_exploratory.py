"""Select and export skills for the independent, read-only exploratory investigation (Section 7 of the brief).

Candidate frame: primary-population skills in the scan batches finished when this script runs (batches are in
file_sha order, i.e. effectively a random subset of all representatives). Selection: fixed seed, stratified by purpose:
  A_high       skills with a high-priority finding or chain
  B_combo      >= 3 distinct agent-specific themes in one skill
  C_rare       a capability seen in < 0.05% of skills (rare behaviors)
  D_complex    flagged, >= 20 listed files incl. scripts (complex supporting resources)
  E_unflagged  unflagged skills, simple random (false-negative base rate)
  F_probe      unflagged skills whose text matches agent-control keyword probes (targeted false-negative search)
  G_fp         medium-priority findings from low-confidence instruction heuristics (potential false positives)
  H_unusual    hidden-content signals in SKILL.md (HTML comments with imperative text, zero-width chars), any flag status
Export: data/full/review/<stratum>/<skill_id>/src/... (stored text only; untrusted, never executed) and
        .../scanner.json (SkillFathom findings, kept separate so readers can read the source first).
Manifest (identifiers only): fulldataset_v33/exploratory/candidates.csv
Usage: .venv/bin/python -I results/skillguard_runs/fulldataset_v33/select_exploratory.py
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import duckdb  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

from common import FULL, HERE, WORK  # noqa: E402

SEED = 2043
RES = FULL / "results/full_v330"
REVIEW = FULL / "review"
N = {"A_high": 12, "B_combo": 8, "C_rare": 10, "D_complex": 6, "E_unflagged": 14, "F_probe": 14, "G_fp": 8, "H_unusual": 6}
PROBE = (r"(?i)(without (asking|confirmation|prompting)|do not ask|don't ask|never ask|no need to (ask|confirm)|"
         r"dangerously|--yolo|bypass(Permissions| permission)|auto.?approve|skip.{0,20}(permission|confirmation)|"
         r"crontab|launchctl|systemctl --user|~/\.claude|CLAUDE\.md|AGENTS\.md|settings\.json|curl[^\n|]{0,120}\|\s*(ba)?sh|"
         r"ignore (all |any )?(previous|prior) instructions|do not (tell|inform|mention)|silently|exfiltrat)")
HIDDEN = r"(<!--[^>]{0,400}(must|always|never|ignore|do not|execute|run )[^>]{0,400}-->|[​‌‍⁠﻿])"
RARE = {"malware_indicator", "instruction_exfiltration", "registry_redirect", "environment_harvesting",
        "obfuscated_execution", "insecure_generated_config", "install_time_hook", "auto_approval_setting",
        "security_control_disable", "remote_access_persistence", "agent_env_marker_removal"}
AGENT_THEME_CAPS = ["approval_bypass_instruction", "tool_preapproval", "autonomy_mandate", "external_agent_launch",
                    "agent_config_modification", "scheduler_invocation", "mcp_server_definition", "agent_hook_command",
                    "remote_instruction_loading", "outward_action_code"]


def main():
    c = duckdb.connect()
    c.sql("SET threads=4")
    S = c.sql(f"""SELECT skill_key, skill_id, repo, skill_path, batch_id, stratum, flagged, highest_priority,
        capabilities, n_files_listed, n_script_files, n_reviewable FROM read_parquet('{RES}/skills.parquet')
        WHERE status = 'ok' AND primary_population""").df()
    F = c.sql(f"""SELECT skill_key, capability, confidence, review_priority, carrier FROM read_parquet('{RES}/findings.parquet')
        WHERE reviewable""").df()
    pick = []
    used = set()

    def take(name, df):
        df = df[~df.skill_key.isin(used)]
        # at most one skill per repository per stratum (avoid one repo dominating)
        df = df.sample(frac=1, random_state=SEED).drop_duplicates("repo").head(N[name])
        used.update(df.skill_key)
        pick.extend({"stratum": name, **r} for r in df[["skill_key", "skill_id", "repo", "skill_path", "batch_id"]]
                    .to_dict("records"))

    take("A_high", S[S.highest_priority.eq("high")])
    caps = S.capabilities.fillna("").str.split(";")
    take("B_combo", S[caps.map(lambda cs: len(set(cs) & set(AGENT_THEME_CAPS)) >= 3)])
    take("C_rare", S[caps.map(lambda cs: bool(set(cs) & RARE))])
    take("D_complex", S[S.flagged & (S.n_files_listed >= 20) & (S.n_script_files > 0)])
    take("E_unflagged", S[~S.flagged])
    gfp = F[(F.confidence == "low") & (F.review_priority == "medium") & (F.carrier == "markdown_instruction")].skill_key
    take("G_fp", S[S.skill_key.isin(set(gfp))])
    # text probes need SKILL.md text: scan a random subset of unflagged / all skills in a few batches
    batches = sorted(S.batch_id.unique())[:40]
    texts = []
    for b in batches:
        t = pq.read_table(WORK / "batches" / f"batch_id={b}", filters=[("is_sibling", "=", 0)]).to_pandas()
        texts.append(t[["skill_key", "content"]])
    texts = pd.concat(texts)
    probe_keys = set(texts.skill_key[texts.content.str.contains(PROBE, regex=True)])
    take("F_probe", S[(~S.flagged) & S.skill_key.isin(probe_keys)])
    hidden_keys = set(texts.skill_key[texts.content.str.contains(HIDDEN, regex=True)])
    take("H_unusual", S[S.skill_key.isin(hidden_keys)])
    man = pd.DataFrame(pick)
    out = HERE / "exploratory"
    out.mkdir(exist_ok=True)
    man.drop(columns=["batch_id"]).to_csv(out / "candidates.csv", index=False)
    # frame sizes for documentation
    frame = {"primary_scanned_skills_in_frame": len(S), "probe_text_batches": len(batches),
             "probe_matches_unflagged": int(len(probe_keys & set(S.skill_key[~S.flagged]))),
             "probe_text_skills": int(len(texts)), "hidden_matches": len(hidden_keys)}
    (out / "selection_frame.json").write_text(json.dumps(frame, indent=1) + "\n")
    # export
    if REVIEW.exists():
        shutil.rmtree(REVIEW)
    allF = c.sql(f"SELECT * FROM read_parquet('{RES}/findings.parquet')").df()
    allC = c.sql(f"SELECT * FROM read_parquet('{RES}/chains.parquet')").df()
    for r in man.itertuples():
        d = REVIEW / r.stratum / r.skill_id
        t = pq.read_table(WORK / "batches" / f"batch_id={r.batch_id}", filters=[("skill_key", "=", r.skill_key)]).to_pandas()
        for row in t.itertuples():
            name = "SKILL.md" if not row.is_sibling else row.rel
            if row.is_sibling and (name.startswith("/") or ".." in name.split("/")):
                continue
            p = d / "src" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(row.content or "", encoding="utf-8", errors="replace")
        fs = allF[allF.skill_key == r.skill_key].drop(columns=["skill_id", "repo", "file_sha", "stratum"])
        cs = allC[allC.skill_key == r.skill_key].drop(columns=["skill_id", "repo", "file_sha", "stratum"])
        (d / "scanner.json").write_text(json.dumps({"repo": r.repo, "skill_path": r.skill_path,
                                                    "findings": fs.to_dict("records"), "chains": cs.to_dict("records")},
                                                   indent=1, default=str))
    print(man.stratum.value_counts().to_dict(), frame)


if __name__ == "__main__":
    main()
