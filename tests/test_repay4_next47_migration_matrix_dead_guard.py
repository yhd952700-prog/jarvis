"""repay4-next47: migration-matrix must not present deleted faces as live.

src/identity, src/audit, src/mlops, src/storage, src/feedback, src/datasets
and src/security/audit_policy.py were truly deleted, but
docs/architecture/migration-matrix.md still listed them as KEEP/EXTEND
with Status PLANNED. Live authorities: src/kernels/identity,
src/permission_center, src/kernels/audit; the rest have no live equivalent.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEAD = (
    "src/identity/",
    "src/audit/",
    "src/mlops/",
    "src/storage/",
    "src/feedback/",
    "src/datasets/",
    "src/security/audit_policy.py",
)
MARKERS = ("truly deleted", "tombstone", "已真删")


def _lines():
    text = (ROOT / "docs/architecture/migration-matrix.md").read_text(
        encoding="utf-8"
    )
    return text.splitlines()


def test_migration_matrix_marks_deleted_faces():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD)
        and not any(m in line for m in MARKERS)
    ]
    assert bad == []


def test_migration_matrix_no_keep_extend_planned_for_deleted():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD)
        and any(a in line for a in ("**KEEP**", "**EXTEND**", "**REFAC**", "PLANNED"))
    ]
    assert bad == []
    text = "\n".join(_lines())
    assert "src/kernels/identity" in text
    assert "src/permission_center" in text
    assert "src/kernels/audit" in text


def test_deleted_absent_live_authorities_present():
    for dead in (
        "src/identity",
        "src/audit",
        "src/mlops",
        "src/storage",
        "src/feedback",
        "src/datasets",
        "src/security/audit_policy.py",
    ):
        assert not (ROOT / dead).exists(), dead
    assert (ROOT / "src/kernels/identity").exists()
    assert (ROOT / "src/permission_center").exists()
    assert (ROOT / "src/kernels/audit").exists()
