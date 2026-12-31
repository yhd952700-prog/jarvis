"""Guard: llama.cpp pinned dev preset status entry (batch30)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_llama_cpp_status_preset_no_run():
    from src.common.llama_cpp_status import llama_cpp_status
    s = llama_cpp_status()
    assert s["provider"] == "llama.cpp"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_llama_cpp"] is False
    assert s["approval_required"] is True


def test_llama_cpp_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"llama-cpp-check"' in api
