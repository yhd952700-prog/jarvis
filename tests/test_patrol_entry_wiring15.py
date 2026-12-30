"""patrol-entry-wiring15: feedparser feed-parse daily entry guard."""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

RSS = (
    '<rss version="2.0"><channel><title>供应商动态</title>'
    "<item><title>新品发布</title>"
    "<link>https://example.com/a</link>"
    "<pubDate>Wed, 30 Dec 2026 10:00:00 GMT</pubDate>"
    "<guid>urn:1</guid></item>"
    "<item><title>价格调整</title>"
    "<link>https://example.com/b</link>"
    "<guid>urn:2</guid></item>"
    "</channel></rss>"
)


def test_feed_parse_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "feed-parse"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "feedparser"
    assert cat["api_pending"] == 0


def test_feed_parse_runs_and_fails_closed():
    out = run_tool("feed-parse",
                   TextToolRunRequest(text=RSS, options={}))
    result = out["result"]
    assert result["feed_title"] == "供应商动态"
    assert result["entries"] == 2
    assert result["items"][0] == {
        "title": "新品发布", "link": "https://example.com/a",
        "published": "Wed, 30 Dec 2026 10:00:00 GMT",
        "id": "urn:1"}
    assert result["items"][1]["title"] == "价格调整"
    bad = ["", "not a feed at all", "<html><body>x</body></html>",
           '<rss version="2.0"><channel><title>空</title>'
           "</channel></rss>"]
    for text in bad:
        try:
            run_tool("feed-parse",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("feed-parse",
                 TextToolRunRequest(text=RSS, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.feed_parse import parse_feed

    assert parse_feed("x" * 100001) is None
    assert parse_feed(None) is None
