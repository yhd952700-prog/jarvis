"""patrol-entry-wiring23: fountain-parser fountain-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

FOUNTAIN = (
    "Title: Secret Title\n"
    "Author: Secret Author\n"
    "\n"
    "# Secret Section\n"
    "= Secret synopsis\n"
    "\n"
    "INT. SECRET ROOM - DAY\n"
    "\n"
    "Secret action [[secret note]].\n"
    "\n"
    "SECRET HERO\n"
    "(secretly)\n"
    "Secret dialogue.\n"
    "\n"
    "> SECRET CENTERED <\n"
    "\n"
    "CUT TO:\n"
    "\n"
    "===\n"
)


def test_fountain_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "fountain-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "fountain-parser"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "gemtext-check" in ids and "kml-check" in ids


def test_fountain_check_runs_and_fails_closed():
    out = run_tool("fountain-check",
                   TextToolRunRequest(text=FOUNTAIN, options={}))
    result = out["result"]
    assert result["scene_count"] == 1
    assert result["character_count"] == 1
    assert result["dialogue_count"] == 1
    assert result["titlepage_count"] == 2
    assert "Secret" not in json.dumps(result)
    assert "SECRET" not in json.dumps(result)
    bad = ["", "hello world", "just action lines\n\nmore action\n"]
    for text in bad:
        try:
            run_tool("fountain-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("fountain-check",
                 TextToolRunRequest(text=FOUNTAIN, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.fountain_summary import summarize_fountain

    assert summarize_fountain("x" * 100001) is None
    assert summarize_fountain(None) is None
