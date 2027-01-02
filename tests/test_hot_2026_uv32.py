"""Guard: uv pinned dev preset status entry (batch32)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_uv_status_preset_no_run():
    from src.common.uv_status import uv_status
    s = uv_status()
    assert s["provider"] == "uv"
    assert s["licence"] == "MIT OR Apache-2.0"  # batch17 wheel verbatim correction
    assert s["bundled"] is False
    assert s["runs_code"] is False
    assert s["approval_required"] is True


def test_uv_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"uv-check"' in api
