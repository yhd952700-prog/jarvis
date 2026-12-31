"""Guard: Deno pinned dev preset status entry (batch26)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_deno_status_preset_no_run():
    from src.common.deno_status import deno_status
    s = deno_status()
    assert s["provider"] == "deno"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_code"] is False
    assert s["approval_required"] is True


def test_deno_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"deno-check"' in api
