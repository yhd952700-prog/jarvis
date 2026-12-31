"""Guard: OpenCode pinned dev preset status entry (batch13)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_opencode_status_preset_no_run():
    from src.common.opencode_status import opencode_status
    s = opencode_status()
    assert s["provider"] == "opencode"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_opencode_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"opencode-check"' in api
    assert "_run_opencode_check" in api
