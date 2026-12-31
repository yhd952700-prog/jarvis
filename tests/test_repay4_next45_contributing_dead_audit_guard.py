"""repay4-next45: CONTRIBUTING/lint header must not present deleted HC-10 as live.

src/security/audit_policy.py (AuditKernel, HC-10) was truly deleted
(repay4-next12), but CONTRIBUTING.md and the lint_audit_claims.py header
still described it as a live VOLATILE subsystem. The lint ref patterns are
retained as a tombstone so resurrected claims stay blocked.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEAD = ("audit_policy", "AuditKernel")
MARKERS = ("truly deleted", "tombstone", "已真删")


def _unmarked(text, limit=None):
    lines = text.splitlines()[:limit]
    return [
        (i + 1, line)
        for i, line in enumerate(lines)
        if any(d in line for d in DEAD)
        and "re.compile" not in line
        and not any(m in line for m in MARKERS)
    ]


def test_contributing_marks_deleted_audit_policy():
    text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert _unmarked(text) == []


def test_lint_header_marks_deleted_and_keeps_tombstone_patterns():
    text = (ROOT / "scripts/lint_audit_claims.py").read_text(encoding="utf-8")
    assert _unmarked(text, limit=30) == []
    assert 're.compile(r"audit_policy")' in text
    assert 're.compile(r"AuditKernel")' in text


def test_deleted_absent_live_authorities_present():
    assert not (ROOT / "src/security/audit_policy.py").exists()
    assert (ROOT / "src/security/audit_logger.py").exists()
    assert (ROOT / "src/kernels/audit").exists()
