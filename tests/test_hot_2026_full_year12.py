"""Guard: Hermes pinned dev preset status entry (batch12)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_hermes_status_preset_no_run():
    from src.common.hermes_status import hermes_status
    s = hermes_status()
    assert s["provider"] == "hermes-agent"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_gateway"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_hermes_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"hermes-check"' in api
    assert "_run_hermes_check" in api
