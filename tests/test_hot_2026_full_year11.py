"""Guard: OpenClaw pinned dev preset status entry (batch11)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_openclaw_status_preset_no_run():
    from src.common.openclaw_status import openclaw_status
    s = openclaw_status()
    assert s["provider"] == "openclaw"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_gateway"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_openclaw_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"openclaw-check"' in api
    assert "_run_openclaw_check" in api
