"""patrol-entry-wiring1: htmldate html-date daily entry guard."""
from src.gateway.text_tools_api import get_catalog, run_tool, TextToolRunRequest


def test_html_date_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "html-date"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "htmldate"
    assert cat["api_pending"] == 0


def test_html_date_runs_and_fails_closed():
    out = run_tool("html-date", TextToolRunRequest(
        text='<html><head><meta property="article:published_time" '
             'content="2026-12-01T10:00:00+08:00"></head></html>'))
    assert out["result"] == {"date": "2026-12-01"}
    for bad in ["https://example.com/page", "<html><body>no date</body></html>", ""]:
        try:
            run_tool("html-date", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError("expected 400 for %r" % bad)
