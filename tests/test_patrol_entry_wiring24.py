"""patrol-entry-wiring24: lxml OPML opml-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

OPML = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<opml version="2.0"><head><title>Secret Subs</title></head><body>'
    '<outline text="Secret Folder">'
    '<outline text="Secret Feed" title="Secret Feed" type="rss" '
    'xmlUrl="https://secret.example/feed.xml" '
    'htmlUrl="https://secret.example/"/>'
    '<outline text="Second Secret" type="rss" '
    'xmlUrl="https://second.example/rss"/>'
    '</outline>'
    '<outline text="Loose Secret" type="rss" '
    'xmlUrl="https://loose.example/feed"/>'
    '</body></opml>\n'
)


def test_opml_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "opml-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "lxml"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "fountain-check" in ids and "gemtext-check" in ids


def test_opml_check_runs_and_fails_closed():
    out = run_tool("opml-check",
                   TextToolRunRequest(text=OPML, options={}))
    result = out["result"]
    assert result["outline_count"] == 4
    assert result["feed_count"] == 3
    assert result["folder_count"] == 1
    assert result["has_title"] is True
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    bad = ["", "hello world", "<html><body>x</body></html>",
           '<opml version="2.0"><body/></opml>',
           '<opml><body><outline text="x"/></body></opml>']
    for text in bad:
        try:
            run_tool("opml-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("opml-check",
                 TextToolRunRequest(text=OPML, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.opml_summary import summarize_opml

    assert summarize_opml("x" * 1000001) is None
    assert summarize_opml(None) is None
