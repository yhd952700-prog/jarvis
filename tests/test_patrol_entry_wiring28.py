"""patrol-entry-wiring28: all2md adoc-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

ADOC = (
    "= SecretTitleXYZ\n"
    ":toc:\n"
    "== SecretSectionXYZ\n"
    "Body link:https://secret.example/x[SecretLinkXYZ] and "
    "image::secret.png[SecretAltXYZ]\n"
    "=== SecretSubXYZ\n"
    "* item one\n"
    "* item two\n"
    "|===\n|a |b\n|===\n"
    "[source,python]\n----\nprint('SecretCodeXYZ')\n----\n"
)


def test_adoc_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "adoc-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "all2md"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "tex-check" in ids and "svg-check" in ids


def test_adoc_check_runs_and_fails_closed():
    out = run_tool("adoc-check",
                   TextToolRunRequest(text=ADOC, options={}))
    result = out["result"]
    assert result["title_count"] == 1
    assert result["section_count"] == 1
    assert result["subsection_count"] == 1
    assert result["list_item_count"] == 2
    assert result["table_count"] == 1
    assert result["code_block_count"] == 1
    assert result["link_count"] == 1
    assert result["image_count"] == 1
    assert result["has_toc"] is True
    blob = json.dumps(result)
    for secret in ("Secret", "secret.example", "secret.png"):
        assert secret not in blob
    for text in ["", "hello world", "<html></html>"]:
        try:
            run_tool("adoc-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("adoc-check",
                 TextToolRunRequest(text=ADOC, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.adoc_summary import summarize_adoc

    assert summarize_adoc(ADOC + "x" * 1000001) is None
    assert summarize_adoc(None) is None
