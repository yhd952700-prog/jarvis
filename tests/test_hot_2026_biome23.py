"""Guard: Biome pinned dev preset status entry (batch23)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_biome_status_preset_no_run():
    from src.common.biome_status import biome_status
    s = biome_status()
    assert s["provider"] == "biome"
    assert s["licence"] == "MIT OR Apache-2.0"
    assert s["pinned_version"] == "2.6.12"
    assert s["bundled"] is False
    assert s["runs_biome"] is False
    assert s["approval_required"] is True


def test_biome_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"biome-check"' in api
