"""Guard: T3 Code pinned dev preset status entry (batch16)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_t3code_status_preset_no_run():
    from src.common.t3code_status import t3code_status
    s = t3code_status()
    assert s["provider"] == "t3code"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_t3code_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"t3code-check"' in api
    assert "_run_t3code_check" in api
