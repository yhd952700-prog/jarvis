"""patrol-entry-wiring12: markdownify html-to-markdown daily entry guard."""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)


def test_html_to_markdown_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "html-to-markdown"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "markdownify"
    assert cat["api_pending"] == 0


def test_html_to_markdown_runs_and_fails_closed():
    out = run_tool(
        "html-to-markdown",
        TextToolRunRequest(
            text="<h1>报价</h1><p>单价 <b>$7.19</b></p>"
                 "<ul><li>MOQ 500</li></ul>",
            options={},
        ),
    )
    result = out["result"]
    assert "# 报价" in result["markdown"]
    assert "**$7.19**" in result["markdown"]
    assert "MOQ 500" in result["markdown"]
    assert result["chars"] == len(result["markdown"])
    bad = [
        ("", {}),
        ("  ", {}),
        ("plain text no tags", {}),
        ("<script>alert(1)</script>", {}),
        ("<p>hi</p>", {"bogus": 1}),
        ("<p>" + "x" * 50001 + "</p>", {}),
    ]
    for text, options in bad:
        try:
            run_tool("html-to-markdown",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
