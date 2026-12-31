"""Guard: browser-use pinned dev preset status entry (batch8)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_browser_use_status_pinned_no_import():
    from src.common.browser_use_status import (
        PINNED_VERSION, TELEMETRY_OFF_ENV, browser_use_status)
    assert PINNED_VERSION == "1.0.12"
    assert TELEMETRY_OFF_ENV == {"ANONYMIZED_TELEMETRY": "false"}
    s = browser_use_status()
    assert s["provider"] == "browser-use"
    assert s["licence"] == "MIT"
    assert s["bundled"] is False
    assert s["runs_browser"] is False
    assert "browser_use" not in sys.modules


def test_browser_use_check_entry_wired():
    api = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text()
    assert '"browser-use-check"' in api
    assert "_run_browser_use_check" in api
