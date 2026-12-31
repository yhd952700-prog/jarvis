"""Guard: OR-Tools pinned dev preset status entry (batch21)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_ortools_status_preset_no_import():
    from src.common.ortools_status import ortools_status
    s = ortools_status()
    assert s["provider"] == "ortools"
    assert s["licence"] == "Apache-2.0"
    assert s["bundled"] is False
    assert s["runs_solver"] is False
    assert s["approval_required"] is True
    assert "ortools" not in sys.modules


def test_ortools_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"ortools-check"' in api
