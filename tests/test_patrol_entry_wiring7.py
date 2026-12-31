"""patrol-entry-wiring7: pydantic-core json-codec-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_json_codec_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "json-codec-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "pydantic-core"
    assert cat["api_pending"] == 0


def test_json_codec_runs_and_fails_closed():
    out = run_tool("json-codec-check",
                   TextToolRunRequest(text='{"供应商": "甲", "n": [1, 2]}'))
    result = out["result"]
    assert result["value_type"] == "object"
    assert result["roundtrip_ok"] is True
    assert result["compact_bytes"] < result["input_bytes"] + 20
    assert result["serialize_engine"] == "pydantic-core"
    for bad in ["", "  ", "{bad", "[1,"]:
        try:
            run_tool("json-codec-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError(f"bad json accepted: {bad[:20]!r}")
    try:
        run_tool("json-codec-check",
                 TextToolRunRequest(text="{}", options={"x": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("options accepted")
