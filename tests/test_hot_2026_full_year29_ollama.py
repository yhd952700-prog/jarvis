"""Guard: Ollama pinned dev preset status entry (batch29)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_ollama_status_preset_no_run():
    from src.common.ollama_status import ollama_status
    s = ollama_status()
    assert s["provider"] == "ollama"
    assert s["licence"] == "MIT"
    assert s["pinned_version"] == "0.40.26"
    assert s["bundled"] is False
    assert s["runs_ollama"] is False
    assert s["approval_required"] is True


def test_ollama_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"ollama-check"' in api
