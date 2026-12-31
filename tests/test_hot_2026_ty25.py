"""Guard: ty pinned dev preset status entry (batch25)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_ty_status_preset_no_run():
    from src.common.ty_status import ty_status
    s = ty_status()
    assert s["provider"] == "ty"
    assert s["licence"] == "MIT"
    assert s["pinned_version"] == "1.5.0"
    assert s["bundled"] is False
    assert s["runs_ty"] is False
    assert s["approval_required"] is True


def test_ty_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"ty-check"' in api
