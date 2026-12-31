"""patrol-entry-wiring10: tantivy fulltext-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_fulltext_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "fulltext-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "tantivy"
    assert cat["api_pending"] == 0


def test_fulltext_runs_and_fails_closed():
    out = run_tool(
        "fulltext-check",
        TextToolRunRequest(text="status", options={}),
    )
    result = out["result"]
    assert result["engine"] == "tantivy"
    assert isinstance(result["available"], bool)
    assert result["mode"] in ("tantivy_bm25", "fts5_bm25")
    bad = [
        ("", {}),
        ("  ", {}),
        ("bogus", {}),
        ("status", {"bogus": 1}),
    ]
    for text, options in bad:
        try:
            run_tool("fulltext-check",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
