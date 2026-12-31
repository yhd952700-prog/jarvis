"""patrol-entry-wiring21: mwparserfromhell mediawiki-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

WIKI = (
    "= Secret Title =\n"
    "== Secret Section ==\n"
    "=== Secret Deep ===\n"
    "'''boldsecret''' ''italsecret''\n"
    "* secret item\n"
    "** secret sub\n"
    "# secret num\n"
    "{|\n"
    "| secret cell\n"
    "|}\n"
    "[[SecretPage|label]] [[File:Secret.png]] "
    "[[Category:SecretCat]] {{SecretTpl|param}} "
    "[https://secret.example.com label] "
    "<ref>secretref</ref>\n"
    "----\n"
    "__TOC__\n"
)


def test_mediawiki_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "mediawiki-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "mwparserfromhell"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "org-check" in ids and "vcard-check" in ids


def test_mediawiki_check_runs_and_fails_closed():
    out = run_tool("mediawiki-check",
                   TextToolRunRequest(text=WIKI, options={}))
    result = out["result"]
    assert result == {
        "heading1_count": 1,
        "heading2_count": 1,
        "heading3plus_count": 1,
        "bullet_count": 2,
        "numbered_count": 1,
        "table_count": 1,
        "bold_count": 1,
        "italic_count": 1,
        "link_count": 1,
        "file_count": 1,
        "external_link_count": 1,
        "template_count": 1,
        "ref_count": 1,
        "category_count": 1,
        "rule_count": 1,
        "has_toc": True,
    }
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    bad = ["", "hello world", "just [[Page]] no heading\n",
           "* only bullet\n"]
    for text in bad:
        try:
            run_tool("mediawiki-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("mediawiki-check",
                 TextToolRunRequest(text=WIKI, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.mediawiki_summary import summarize_mediawiki

    assert summarize_mediawiki("x" * 100001) is None
    assert summarize_mediawiki(None) is None
