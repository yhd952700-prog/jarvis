"""repay4-next46: MASTER_PROJECT_READINESS must not present deleted faces as live.

src/audit/ (legacy AuditStore) was truly deleted and the gateway/auth
SecretStore no longer exists, but MASTER_PROJECT_READINESS.md still claimed
two AuditStore implementations with "No deletion warranted" and two live
SecretStore roles. Live authorities: src/kernels/audit (sole AuditStore)
and src/security/secret_store.py (sole SecretStore).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKERS = ("truly deleted", "tombstone", "已真删", "no longer exists")


def _text():
    return (ROOT / "MASTER_PROJECT_READINESS.md").read_text(encoding="utf-8")


def test_readiness_marks_deleted_src_audit():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_text().splitlines())
        if "src/audit/" in line and not any(m in line for m in MARKERS)
    ]
    assert bad == []


def test_readiness_no_two_live_copies_claim():
    text = _text()
    assert "the two `AuditStore`" not in text
    assert "both `SecretStore` are live" not in text
    assert "src/kernels/audit" in text
    assert "src/security/secret_store.py" in text


def test_deleted_absent_live_authorities_present():
    assert not (ROOT / "src/audit").exists()
    assert (ROOT / "src/kernels/audit").exists()
    assert (ROOT / "src/security/secret_store.py").exists()
