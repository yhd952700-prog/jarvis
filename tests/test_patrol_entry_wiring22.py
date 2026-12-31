"""patrol-entry-wiring22: gemtext gemtext-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

GMI = (
    "# Secret Title\n"
    "## Secret Section\n"
    "### Secret Deep\n"
    "=> gemini://secret.example.com Secret label\n"
    "* secret item\n"
    "> secret quote\n"
    "```secret alt\n"
    "secret code\n"
    "```\n"
    "secret plain line\n"
)


def test_gemtext_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "gemtext-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "gemtext"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "mediawiki-check" in ids and "org-check" in ids


def test_gemtext_check_runs_and_fails_closed():
    out = run_tool("gemtext-check",
                   TextToolRunRequest(text=GMI, options={}))
    result = out["result"]
    assert result == {
        "heading1_count": 1,
        "heading2_count": 1,
        "heading3_count": 1,
        "link_count": 1,
        "list_count": 1,
        "quote_count": 1,
        "preformatted_count": 1,
        "text_count": 1,
    }
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    bad = ["", "hello world", "* only bullet\n", "> only quote\n"]
    for text in bad:
        try:
            run_tool("gemtext-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("gemtext-check",
                 TextToolRunRequest(text=GMI, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.gemtext_summary import summarize_gemtext

    assert summarize_gemtext("x" * 100001) is None
    assert summarize_gemtext(None) is None
