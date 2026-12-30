"""repay4-next49: CACHE-LAYER-DESIGN must not claim deleted src/performance live."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "CACHE-LAYER-DESIGN.md"


def test_dead_performance_refs_carry_tombstone():
    bad = [
        ln for ln in DOC.read_text(encoding="utf-8").splitlines()
        if "src/performance" in ln and "truly deleted" not in ln
    ]
    assert bad == [], bad


def test_no_live_implemented_claim_for_deleted_cache():
    text = DOC.read_text(encoding="utf-8")
    assert "已实现并验证" not in text
    assert "truly deleted" in text


def test_deleted_absent_live_authority_present():
    assert not (ROOT / "src" / "performance").exists()
    assert (ROOT / "src" / "common" / "disk_cache.py").is_file()
