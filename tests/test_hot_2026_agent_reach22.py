"""Guard: Agent-Reach pinned dev preset status entry (batch22)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_agent_reach_status_preset_no_import():
    from src.common.agent_reach_status import agent_reach_status
    s = agent_reach_status()
    assert s["provider"] == "agent-reach"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_reader"] is False
    assert s["approval_required"] is True
    assert "agent_reach" not in sys.modules


def test_agent_reach_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"agent-reach-check"' in api
