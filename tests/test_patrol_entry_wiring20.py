"""patrol-entry-wiring20: orgparse org-check daily entry guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

ORG = (
    "#+TITLE: Secret Title\n"
    "#+AUTHOR: Secret Author\n"
    "* TODO Secret task :work:home:\n"
    "SCHEDULED: <2026-01-01 Thu> DEADLINE: <2026-01-02 Fri>\n"
    "- secret item\n"
    "- another item\n"
    "| secret | table |\n"
    "#+BEGIN_SRC python\n"
    "print('secret code')\n"
    "#+END_SRC\n"
    "[[https://secret.example.com][secret link]]\n"
    "** DONE Secret subtask\n"
    "*** Plain deep\n"
    "* Plain top\n"
)


def test_org_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "org-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "orgparse"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "vcard-check" in ids and "geojson-check" in ids


def test_org_check_runs_and_fails_closed():
    out = run_tool("org-check",
                   TextToolRunRequest(text=ORG, options={}))
    result = out["result"]
    assert result == {
        "headline_count": 4,
        "level1_count": 2,
        "level2_count": 1,
        "level3plus_count": 1,
        "todo_count": 1,
        "done_count": 1,
        "scheduled_count": 1,
        "deadline_count": 1,
        "list_item_count": 2,
        "table_row_count": 1,
        "src_block_count": 1,
        "link_count": 1,
        "tag_count": 2,
        "has_title": True,
        "has_author": True,
    }
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    assert "work" not in json.dumps(result)
    bad = ["", "hello world", "#+TITLE: Only title\n",
           "* \n", "just * not headline\n"]
    for text in bad:
        try:
            run_tool("org-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("org-check",
                 TextToolRunRequest(text=ORG, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.org_summary import summarize_org

    assert summarize_org("x" * 100001) is None
    assert summarize_org(None) is None
