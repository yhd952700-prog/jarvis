"""patrol-entry-wiring25: textile textile-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

TEXTILE = (
    "h1. Secret Title\n\n"
    "p. Secret para with \"Secret link\":https://secret.example/x "
    "and !https://secret.example/i.png!\n\n"
    "h2. Secret Section\n\n"
    "* Secret item one\n"
    "* Secret item two\n\n"
    "bq. Secret quote\n\n"
    "|_. Secret Head|_. Other|\n"
    "|a|b|\n"
)


def test_textile_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "textile-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "textile"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "opml-check" in ids and "tcx-check" in ids


def test_textile_check_runs_and_fails_closed():
    out = run_tool("textile-check",
                   TextToolRunRequest(text=TEXTILE, options={}))
    result = out["result"]
    assert result["heading1_count"] == 1
    assert result["heading2_count"] == 1
    assert result["list_item_count"] == 2
    assert result["link_count"] == 1
    assert result["image_count"] == 1
    assert result["blockquote_count"] == 1
    assert result["table_header_count"] == 1
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    for text in ["", "hello world", "just some prose\n\nmore prose"]:
        try:
            run_tool("textile-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("textile-check",
                 TextToolRunRequest(text=TEXTILE, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.textile_summary import summarize_textile

    assert summarize_textile("h1. " + "x" * 1000001) is None
    assert summarize_textile(None) is None
