"""patrol-entry-wiring11: latex2mathml latex-mathml daily entry guard."""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)


def test_latex_mathml_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "latex-mathml"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "latex2mathml"
    assert cat["api_pending"] == 0


def test_latex_mathml_runs_and_fails_closed():
    out = run_tool(
        "latex-mathml",
        TextToolRunRequest(text=r"x^2 + \frac{1}{2}", options={}),
    )
    result = out["result"]
    assert result["mathml"].startswith("<math ")
    assert "<msup>" in result["mathml"]
    assert "<mfrac>" in result["mathml"]
    assert result["chars"] == len(result["mathml"])
    bad = [
        ("", {}),
        ("  ", {}),
        (r"\badcmd{", {}),
        ("x^2", {"bogus": 1}),
        ("x" * 10001, {}),
    ]
    for text, options in bad:
        try:
            run_tool("latex-mathml",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
