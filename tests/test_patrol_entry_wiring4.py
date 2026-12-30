"""patrol-entry-wiring4: pyasn1 oid-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

def test_oid_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "oid-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "pyasn1"
    assert cat["api_pending"] == 0

def test_oid_check_runs_and_fails_closed():
    out = run_tool("oid-check", TextToolRunRequest(text="1.2.840.113549.1.1.11"))
    result = out["result"]
    assert result["oid"] == "1.2.840.113549.1.1.11"
    assert result["arcs"] == [1, 2, 840, 113549, 1, 1, 11]
    assert result["der_hex"] == "06092a864886f70d01010b"
    assert result["byte_length"] == 11
    for bad in ["", "abc", "3.1", "1.40", "01.2", "1..2"]:
        try:
            run_tool("oid-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError(f"bad OID accepted: {bad!r}")
    try:
        run_tool("oid-check", TextToolRunRequest(text="1.2.3", options={"x": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("options accepted")
