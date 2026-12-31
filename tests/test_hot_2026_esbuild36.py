"""Guard: esbuild pinned dev preset status entry (batch36)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_esbuild_status_preset_no_run():
    from src.common.esbuild_status import esbuild_status
    s = esbuild_status()
    assert s["provider"] == "esbuild"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_code"] is False
    assert s["approval_required"] is True


def test_esbuild_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"esbuild-check"' in api
