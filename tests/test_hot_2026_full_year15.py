"""Guard: Orca pinned dev preset status entry (batch15)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_orca_status_preset_no_run():
    from src.common.orca_status import orca_status
    s = orca_status()
    assert s["provider"] == "orca"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_orca_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"orca-check"' in api
    assert "_run_orca_check" in api
