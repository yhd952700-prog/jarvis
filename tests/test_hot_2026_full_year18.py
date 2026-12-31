"""Guard: Paperclip pinned dev preset status entry (batch18)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_paperclip_status_preset_no_run():
    from src.common.paperclip_status import paperclip_status
    s = paperclip_status()
    assert s["provider"] == "paperclip"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_paperclip_entry_registered():
    root = Path(__file__).resolve().parents[1]
    api = (root / "src/gateway/text_tools_api.py").read_text()
    assert api.count("paperclip-check") >= 3
    assert "_run_paperclip_check" in api
    assert "t3code-check" in api
