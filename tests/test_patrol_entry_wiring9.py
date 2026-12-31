"""patrol-entry-wiring9: pybreaker circuit-breaker-check daily entry guard."""
from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_circuit_breaker_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "circuit-breaker-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "pybreaker"
    assert cat["api_pending"] == 0


def test_circuit_breaker_runs_and_fails_closed():
    out = run_tool(
        "circuit-breaker-check",
        TextToolRunRequest(
            text="supplier-api",
            options={"fail_max": 3, "failures": 5},
        ),
    )
    result = out["result"]
    assert result["state"] == "open"
    assert result["executed"] == 3
    assert result["rejected"] == 2
    assert result["fail_counter"] == 3
    assert result["can_execute"] is False
    bad = [
        ("", {}),
        ("  ", {}),
        ("k", {"fail_max": 0}),
        ("k", {"fail_max": True}),
        ("k", {"failures": 0}),
        ("k", {"failures": 10001}),
        ("k", {"bogus": 1}),
        ("bad\nkey", {}),
    ]
    for text, options in bad:
        try:
            run_tool("circuit-breaker-check",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
