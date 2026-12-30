"""patrol-entry-wiring8: limits rate-limit-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_rate_limit_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "rate-limit-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "limits"
    assert cat["api_pending"] == 0


def test_rate_limit_runs_and_fails_closed():
    out = run_tool(
        "rate-limit-check",
        TextToolRunRequest(
            text="supplier-api",
            options={"limit": 3, "window_seconds": 60, "hits": 5},
        ),
    )
    result = out["result"]
    assert result["allowed"] == 3
    assert result["blocked"] == 2
    assert result["remaining"] == 0
    assert result["limit"] == 3
    bad = [
        ("", {}),
        ("  ", {}),
        ("k", {"limit": 0}),
        ("k", {"limit": True}),
        ("k", {"hits": 0}),
        ("k", {"hits": 10001}),
        ("k", {"window_seconds": -1}),
        ("k", {"window_seconds": "60"}),
        ("k", {"bogus": 1}),
        ("bad\nkey", {}),
    ]
    for text, options in bad:
        try:
            run_tool("rate-limit-check",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
