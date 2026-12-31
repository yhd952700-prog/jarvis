"""Guard: Rakazo pinned dev preset status entry (batch19)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_rakazo_status_preset_no_run():
    from src.common.rakazo_status import rakazo_status
    s = rakazo_status()
    assert s["provider"] == "rakazo"
    assert s["licence"] == "Apache-2.0"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_rakazo_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"rakazo-check"' in api
    assert "_run_rakazo_check" in api
