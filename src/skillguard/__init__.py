"""Compatibility alias: SkillGuard was renamed SkillFathom. New code should `import skillfathom`.

Keeps older scripts (results/skillguard_runs/main1000, next1000, v32_*) and `python -m skillguard` working.
`skillguard.<module>` and `skillfathom.<module>` are the same module objects, so the frozen hash is unchanged.
"""

import importlib
import sys

from skillfathom import SCHEMA_VERSION, VERSION, format_text, scan  # noqa: F401

for _name in ("engine", "configs", "jsts", "crossfile", "scanner", "taxonomy", "context", "extended"):
    sys.modules[f"{__name__}.{_name}"] = importlib.import_module(f"skillfathom.{_name}")

__all__ = ["scan", "format_text", "VERSION", "SCHEMA_VERSION"]
