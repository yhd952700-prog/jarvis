"""repay4-next12: retired non-authoritative audit_policy truly deleted.

Module header said DEPRECATED/RETIRED, volatile in-memory, sole authority
src.kernels.audit. Production imports were zero; only tests/verify scripts
kept it alive. It must stay deleted, no import may return.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_audit_policy_module_deleted():
    assert not (ROOT / "src/security/audit_policy.py").exists()


def test_no_audit_policy_imports():
    pat = re.compile(r"(from|import)\s+src\.security\.audit_policy")
    hits = []
    for base in ("src", "tests", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            if p.name == pathlib.Path(__file__).name:
                continue
            if pat.search(p.read_text(errors="ignore")):
                hits.append(str(p.relative_to(ROOT)))
    assert hits == []
