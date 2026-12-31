"""patrol-entry-wiring26: creoleparser creole-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

CREOLE = (
    "= Secret Title\n\n"
    "Secret para **bold** //italic// "
    "[[https://secret.example|Secret link]] "
    "{{https://secret.example/i.png}}\n\n"
    "== Secret Section\n\n"
    "* Secret item one\n"
    "* Secret item two\n\n"
    "# Secret numbered\n\n"
    "|Secret Head|Other|\n"
    "|a|b|\n\n"
    "----\n\n"
    "{{{\nSecret code\n}}}\n"
)


def test_creole_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "creole-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "creoleparser"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "textile-check" in ids and "musicxml-check" in ids


def test_creole_check_runs_and_fails_closed():
    out = run_tool("creole-check",
                   TextToolRunRequest(text=CREOLE, options={}))
    result = out["result"]
    assert result["heading1_count"] == 1
    assert result["heading2_count"] == 1
    assert result["bullet_count"] == 2
    assert result["numbered_count"] == 1
    assert result["table_row_count"] == 2
    assert result["bold_count"] == 1
    assert result["italic_count"] == 1
    assert result["link_count"] == 1
    assert result["image_count"] == 1
    assert result["nowiki_count"] == 1
    assert result["rule_count"] == 1
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    for text in ["", "hello world", "just some prose\n\nmore prose"]:
        try:
            run_tool("creole-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("creole-check",
                 TextToolRunRequest(text=CREOLE, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.creole_summary import summarize_creole

    assert summarize_creole("= Title\n" + "x" * 1000001) is None
    assert summarize_creole(None) is None
