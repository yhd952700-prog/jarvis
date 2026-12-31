"""Guard: OpenMausBot pinned dev preset status entry (batch20)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_openmausbot_status_preset_no_run():
    from src.common.openmausbot_status import openmausbot_status
    s = openmausbot_status()
    assert s["provider"] == "openmausbot"
    assert s["licence"] == "Apache-2.0"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_openmausbot_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"openmausbot-check"' in api
    assert "_run_openmausbot_check" in api
