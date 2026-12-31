"""Guard: freefall pinned dev preset status entry (batch10)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_freefall_status_preset_no_run():
    from src.common.freefall_status import freefall_status
    s = freefall_status()
    assert s["provider"] == "freefall"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_desktop_agent"] is False
    assert s["second_authority"] is False
    assert s["security_advisories"] == 6
    assert s["approval_required"] is True


def test_freefall_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"freefall-check"' in api
    assert "_run_freefall_check" in api
