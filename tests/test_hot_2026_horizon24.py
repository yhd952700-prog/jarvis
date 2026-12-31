"""Guard: Horizon pinned dev preset status entry (batch24)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_horizon_status_preset_no_import():
    from src.common.horizon_status import horizon_status
    s = horizon_status()
    assert s["provider"] == "horizon"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_radar"] is False
    assert s["approval_required"] is True
    assert "horizon" not in sys.modules


def test_horizon_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"horizon-check"' in api
