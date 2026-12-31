"""Guard: rolldown pinned dev preset status entry (batch35)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_rolldown_status_preset_no_run():
    from src.common.rolldown_status import rolldown_status
    s = rolldown_status()
    assert s["provider"] == "rolldown"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_code"] is False
    assert s["approval_required"] is True


def test_rolldown_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"rolldown-check"' in api
