"""garak status entry guard, Hughes 2026-12-30 batch 5."""
import sys

from src.common.garak_status import garak_status


def test_garak_status_shape_no_import():
    out = garak_status()
    assert out["provider"] == "garak"
    assert isinstance(out["installed"], bool)
    assert "garak" not in sys.modules or out["installed"]
    if out["installed"]:
        assert out["sdk_version"]
    else:
        assert out["sdk_version"] is None


def test_garak_status_note_honest_dev_only():
    out = garak_status()
    assert "dev-only" in out["note"]
    assert "authorized" in out["note"]
