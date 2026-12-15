"""Shared constants for the full-GitSkills SkillGuard (SkillFathom) V3.3.0 investigation.

Nothing here changes detection: the analyzer is imported unchanged from src/skillfathom and its combined sha256 is
asserted against FROZEN before any scan.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FULL = REPO / "data/full"                      # git-ignored
PARQUET = FULL / "hf_parquet/data"             # Hugging Face mirror, pinned revision (see DATASET.md)
WORK = FULL / "work"                           # derived index + batch content (local only)
SCANS = FULL / "scans"                         # raw scan outputs (local only)
SAMPLE_DB = REPO / "data/sample/agent_skills_sample.db"

FROZEN = "e40dc4ddb476783cea6d97c943f7706e3d576c9410439e55edf01c567b5a6925"   # SkillGuard V3.3.0
HF_REVISION = "ebab17454a7c236f8f26b183567f1a126f42e3f8"
ZENODO_RECORD = "10.5281/zenodo.21875637"  # GitSkills 1.0.0 (2026-08-10), agent_skills_release.db md5 b058631f...

# Notebook-03 definitions, copied verbatim so that strata are computed exactly as for the 13,000-skill sample.
SCRIPT_EXTENSIONS = {"py", "sh", "bash", "zsh", "fish", "ps1", "psm1", "bat", "cmd", "js", "mjs", "cjs", "ts", "mts",
                     "cts", "rb", "pl", "php", "lua", "r", "exs"}
PROGRAM_SOURCE_EXTENSIONS = {"go", "java", "rs", "c", "h", "cc", "cpp", "hpp", "cs", "kt", "kts", "swift", "scala", "ex",
                             "jsx", "tsx", "dart", "m", "vb", "fs", "clj"}
# Additional composition classes (descriptive only; not used for strata)
MARKDOWN_EXTENSIONS = {"md", "mdx", "markdown", "txt", "rst"}
CONFIG_EXTENSIONS = {"json", "jsonc", "yaml", "yml", "toml", "ini", "cfg", "conf", "env", "plist", "xml"}

# Research-corpus repositories already used for the 13,000-skill census (adversarial benchmarks, scanner fixtures).
ADVERSARIAL_REPOS_13K = {
    "lxyeternal/MalSkillBench", "qyb156/PoisonedSkills", "knownasnaffy/prompthound", "ShoumikSaha/agent-skill-security",
    "manolaz/morale-skills", "ch040602/skill-vaccine", "MohibShaikh/clawvet", "alperarinc/skillguard",
    "mikecavallo/clawguard", "seifreed/skill-veil", "pdugan20/claudelint", "rogerchappel/skill-redaction-audit",
}
SENSITIVE_CAPS = {"embedded_secret", "agent_credential_access", "developer_credential_access", "os_secret_store_access",
                  "browser_session_access", "agent_history_access"}
AGENT_SPECIFIC = {"T1", "T2", "T3"}
CAT_NAMES = {
    "T1": "Instruction & context manipulation", "T2": "Autonomy & oversight", "T3": "Agent environment & persistence",
    "T4": "Credentials & sensitive data", "T5": "Data egress", "T6": "Code execution", "T7": "Supply chain",
    "T8": "Composition (chains)", "T9": "System integrity & privilege", "T10": "Malware indicators"}
STRATA = ["scripts", "supporting_no_scripts", "skill_md_only"]

SECRETISH = re.compile(
    r"(?i)(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|"
    r"AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"(?:api[_-]?key|token|secret|password|passwd|authorization|bearer)[\"']?\s*[:=]?\s*[\"']?[A-Za-z0-9_\-./+=]{12,})")


def skill_id_for(repo: str, skill_path: str) -> str:
    """Same identifier as notebooks 01/03 and the 13,000-skill census: <folder>-<12 hex of sha256(repo\\npath)>."""
    stem = re.sub(r"[^a-zA-Z0-9_-]", "-", Path(skill_path).parent.name)[:35].strip("-") or "skill"
    digest = hashlib.sha256(f"{repo}\n{skill_path}".encode()).hexdigest()[:12]
    return f"{stem}-{digest}"


def redact(text: str, limit: int = 200) -> str:
    """Excerpt for derived outputs: truncated and with anything secret-shaped masked."""
    text = (text or "").replace("\r", " ").replace("\n", " ")[:limit]
    return SECRETISH.sub(lambda m: m.group(0)[:6] + "…[redacted]", text)
