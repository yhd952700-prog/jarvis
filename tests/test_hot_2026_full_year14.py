"""Guard: goose pinned dev preset status entry (batch14)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_goose_status_preset_no_run():
    from src.common.goose_status import goose_status
    s = goose_status()
    assert s["provider"] == "goose"
    assert s["licence"] == "Apache-2.0"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_goose_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"goose-check"' in api
    assert "_run_goose_check" in api
