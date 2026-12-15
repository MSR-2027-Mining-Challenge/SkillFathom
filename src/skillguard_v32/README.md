# Frozen SkillFathom V3.2

Byte-identical copy of `src/skillfathom/` at the V3.2 freeze (combined source sha256
`c15e43c3d796dd5fc00aff62671fa2977adb7a76a18b7f888e39785e9f9aa82b`, the value recorded in every
next1000 SkillFathom summary). Kept for comparison with V3.3; do not edit.
`tests/test_skillguard_v32.py` checks the hash and runs the V3.2 tests against this copy.

    PYTHONPATH=src .venv/bin/python -m skillguard_v32 <skill-folder> [--json]
