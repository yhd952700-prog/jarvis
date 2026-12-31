"""repay4-next53: access-control design dead orphan refs must carry tombstone.

Section 4 still lists four orphan files as current zero-reference files
(src/security/vault_client.py, vault_transit.py, rbac_abac.py,
src/storage/repository.py). All four were truly deleted 2026-09-15
(orphan-registry.yaml history) and verified absent against git ls-tree;
src/security/rbac.py named as live counterpart is also gone. Delete-face
配套 blind spot: code deleted, design doc still presenting air as live
orphans awaiting disposal.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "ACCESS-CONTROL-CONVERGENCE-DESIGN.md"
DEAD = (
    "src/security/vault_client.py",
    "src/security/vault_transit.py",
    "src/security/rbac_abac.py",
    "src/storage/repository.py",
    "src/security/rbac.py",
)
LIVE = (
    "src/integrations/vault/client.py",
    "src/integrations/storage.py",
    "src/permission_center",
    "src/kernels/identity",
)


def _lines():
    return DOC.read_text(encoding="utf-8").splitlines()


def test_dead_refs_carry_tombstone():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD) and "truly deleted" not in line
    ]
    assert bad == [], bad


def test_no_live_orphan_claim_for_dead():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if any(d in line for d in DEAD)
        and "truly deleted" in line
        and "tombstone" not in line
    ]
    assert bad == [], bad


def test_dead_absent_live_present():
    for d in DEAD:
        assert not (ROOT / d).exists(), d
    for live in LIVE:
        assert (ROOT / live).exists(), live
