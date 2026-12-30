"""patrol-entry-wiring6: portalocker instance-lock-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_instance_lock_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "instance-lock-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "portalocker"
    assert cat["api_pending"] == 0


def test_instance_lock_runs_and_fails_closed():
    out = run_tool("instance-lock-check", TextToolRunRequest(text="jarvis"))
    result = out["result"]
    assert result["name"] == "jarvis"
    assert result["acquired"] is True
    assert result["second_blocked"] is True
    assert result["released"] is True
    for bad in ["", "  ", "..", ".", "a/b", "a\\b", "a\x00b", "x" * 65]:
        try:
            run_tool("instance-lock-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError(f"bad name accepted: {bad!r}")
    try:
        run_tool("instance-lock-check",
                 TextToolRunRequest(text="jarvis", options={"x": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("options accepted")
