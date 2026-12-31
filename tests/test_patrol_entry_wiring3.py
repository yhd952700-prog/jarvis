"""patrol-entry-wiring3: diskcache disk-cache-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool
_EXAMPLE = '{"supplier": "ABC", "price": 7.5, "qty": 500}'
def test_disk_cache_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "disk-cache-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "diskcache"
    assert cat["api_pending"] == 0
def test_disk_cache_check_runs_and_fails_closed():
    out = run_tool("disk-cache-check", TextToolRunRequest(text=_EXAMPLE))
    result = out["result"]
    assert result["roundtrip_ok"] is True
    assert result["key_count"] == 3
    assert result["keys"] == ["price", "qty", "supplier"]
    for bad in ["", "not json", "[1,2]", "{}"]:
        try:
            run_tool("disk-cache-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError("expected 400 for %r" % bad)
    try:
        run_tool("disk-cache-check", TextToolRunRequest(text=_EXAMPLE, options={"x": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("expected 400 for options")
