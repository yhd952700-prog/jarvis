"""patrol-entry-wiring5: platformdirs platform-dirs-check daily entry guard."""
import sys
from pathlib import Path

from src.common.platform_dirs import legacy_user_data_bases, user_data_base
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_platform_dirs_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "platform-dirs-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "platformdirs"
    assert cat["api_pending"] == 0


def test_platform_dirs_runs_and_fails_closed():
    out = run_tool("platform-dirs-check", TextToolRunRequest(text="Jarvis"))
    result = out["result"]
    base = user_data_base()
    assert result["app"] == "Jarvis"
    assert result["platform"] == sys.platform
    assert result["user_data_base"] == str(base)
    assert Path(result["user_data_base"]).is_absolute()
    assert result["app_data_dir"] == str(base / "Jarvis")
    assert result["legacy_user_data_bases"] == [
        str(p) for p in legacy_user_data_bases()]
    for bad in ["", "  ", "..", ".", "a/b", "a\\b", "a\x00b", "x" * 129]:
        try:
            run_tool("platform-dirs-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError(f"bad app accepted: {bad!r}")
    try:
        run_tool("platform-dirs-check",
                 TextToolRunRequest(text="Jarvis", options={"x": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("options accepted")
