"""Guard: DeepSeek Harness pinned dev preset status entry (batch17)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_deepseek_harness_status_preset_no_run():
    from src.common.deepseek_harness_status import deepseek_harness_status
    s = deepseek_harness_status()
    assert s["provider"] == "deepseek-harness"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_agent"] is False
    assert s["second_authority"] is False
    assert s["approval_required"] is True


def test_deepseek_harness_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"deepseek-harness-check"' in api
    assert "_run_deepseek_harness_check" in api
