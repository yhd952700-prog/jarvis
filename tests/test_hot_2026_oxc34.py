"""Guard: oxc pinned dev preset status entry (batch34)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_oxc_status_preset_no_run():
    from src.common.oxc_status import oxc_status
    s = oxc_status()
    assert s["provider"] == "oxc"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_code"] is False
    assert s["approval_required"] is True


def test_oxc_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"oxc-check"' in api
