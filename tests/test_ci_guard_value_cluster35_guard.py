"""Guard: shared literal vocabularies live once (cluster35).

The lowercase severity words, the reserved Space prefixes and the
reserved Space ids were copied as named literals in 5/4/3 modules
and inline in 0/6/11 more beside their leaf authorities; one
drifted copy would judge the same word differently per slice.
Surfaces alias or derive from policy_value.SEVERITY_WORDS /
principal_names.RESERVED_SPACE_* instead of re-spelling them.
probation_value's five-level set (with "normal") is a different
vocabulary and stays.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"
SEVERITY = {"low", "medium", "high", "critical"}
PREFIXES = {"role:", "principal:"}
SPACE_IDS = {"global_legacy", "__unassigned__"}
AUTHORITIES = {"policy_value.py", "principal_names.py"}


def _literal_sets(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            try:
                vals = [ast.literal_eval(e) for e in node.elts]
            except Exception:
                continue
            yield {v for v in vals if isinstance(v, str)}


def test_no_literal_copies_outside_authorities():
    offenders = []
    for path in sorted(COMMON.glob("*.py")):
        if path.name in AUTHORITIES:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for s in _literal_sets(tree):
            if s == SEVERITY or s == SEVERITY | {"unknown"} \
                    or s == PREFIXES or SPACE_IDS <= s:
                offenders.append((path.name, sorted(s)))
    assert offenders == []


def test_authority_values():
    policy = (COMMON / "policy_value.py").read_text(encoding="utf-8")
    principal = (COMMON / "principal_names.py").read_text(
        encoding="utf-8")
    assert 'SEVERITY_WORDS = ("low", "medium", "high", "critical")' \
        in policy
    assert "RESERVED_SPACE_PREFIXES = (RESERVED_ROLE_PREFIX," \
        in principal
    assert 'RESERVED_SPACE_IDS = frozenset({"global_legacy",' \
        in principal
