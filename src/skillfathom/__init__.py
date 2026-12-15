"""SkillFathom (formerly SkillGuard) V3.3: static, read-only security analysis of AI agent skill folders.

The eight analysis modules hashed by scanner._tool_sha() are frozen byte-for-byte (V3.3.0, sha256 e40dc4dd...),
so they still say "SkillGuard" internally and the JSON output keeps tool name "SkillGuard" and schema
"skillguard/result". The old import name `skillguard` still works through the alias package src/skillguard/.

Frozen V3.1 remains in src/skillguard_capabilities.py and is not imported by this package.
"""

from .scanner import SCHEMA_VERSION, VERSION, format_text, scan

__all__ = ["scan", "format_text", "VERSION", "SCHEMA_VERSION"]
