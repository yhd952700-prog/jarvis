"""Guard: ComfyUI pinned dev preset status entry (batch31)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_comfyui_status_preset_no_run():
    from src.common.comfyui_status import comfyui_status
    s = comfyui_status()
    assert s["provider"] == "ComfyUI"
    assert s["licence"] == "GPL-3.0"
    assert s["bundled"] is False
    assert s["runs_comfyui"] is False
    assert s["approval_required"] is True


def test_comfyui_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"comfyui-check"' in api
