"""repay4-next50: GAP-MIGRATION-MATRIX must not schedule deleted packages."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "spec" / "GAP-MIGRATION-MATRIX.md"
DEAD = ["identity","audit","storage","feedback","mlops","datasets","performance","pipelines","core","sre","ui","deployment"]
def test_dead_package_refs_carry_tombstone():
    bad=[ln for ln in DOC.read_text(encoding="utf-8").splitlines() for n in DEAD if f"src/{n}/" in ln and "truly deleted" not in ln]
    assert bad==[], bad
def test_no_move_or_merge_scheduled_for_dead():
    for ln in DOC.read_text(encoding="utf-8").splitlines():
        if "**DELETED**" in ln:
            assert "**搬迁**" not in ln and "**合并**" not in ln, ln
        if "truly deleted" in ln and ("**搬迁**" in ln or "**合并**" in ln):
            assert "仅" in ln, ln
def test_deleted_absent_live_authority_present():
    for n in DEAD:
        assert not (ROOT/"src"/n).exists(), n
    assert (ROOT/"src"/"kernels"/"identity").exists()
    assert (ROOT/"src"/"kernels"/"audit").exists()
