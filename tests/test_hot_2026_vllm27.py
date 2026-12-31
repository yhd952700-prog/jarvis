"""Guard: vLLM pinned dev preset status entry (batch27)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_vllm_status_preset_no_run():
    from src.common.vllm_status import vllm_status
    s = vllm_status()
    assert s["provider"] == "vllm"
    assert s["licence"] == "Apache-2.0"
    assert s["pinned_version"] == "0.36.0"
    assert s["bundled"] is False
    assert s["runs_vllm"] is False
    assert s["approval_required"] is True


def test_vllm_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"vllm-check"' in api
