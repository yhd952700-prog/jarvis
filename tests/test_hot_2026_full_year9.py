"""Guard: REA pinned dev preset status entry (batch9)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_rea_status_pinned_no_run():
    from src.common.rea_status import PINNED_VERSION, rea_status
    assert PINNED_VERSION == "7.2.0"
    s = rea_status()
    assert s["provider"] == "rea-agents"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_reverse_engineering"] is False
    assert s["own_or_authorised_only"] is True
    assert s["approval_required"] is True


def test_rea_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"rea-check"' in api
    assert "_run_rea_check" in api
