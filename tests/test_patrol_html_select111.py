"""Guard patrol111: parsel html_select + html-select entry."""
import pytest
from fastapi import HTTPException

from src.common.html_select import html_select
from src.gateway.text_tools_api import _CATALOG, _EXAMPLES, _RUNNERS, _run_html_select

HTML = (
    '<div class="price">US$7.50</div>'
    '<div class="price">US$9.00</div>'
    '<a href="/item/1">item</a>'
)


def test_css_and_xpath_known_answers():
    assert html_select(HTML, ".price::text") == ["US$7.50", "US$9.00"]
    assert html_select(HTML, "a::attr(href)") == ["/item/1"]
    assert html_select(HTML, "//div[@class='price']/text()") == [
        "US$7.50", "US$9.00"]


def test_no_match_empty():
    assert html_select(HTML, ".missing::text") == []


def test_fail_closed():
    assert html_select("", ".price::text") is None
    assert html_select(None, ".price::text") is None
    assert html_select(HTML, "") is None
    assert html_select(HTML, None) is None
    assert html_select(HTML, "[[[invalid") is None


def test_entry_catalog_and_run():
    ids = [t[0] for t in _CATALOG]
    assert "html-select" in ids
    assert "html-select" in _RUNNERS
    assert "html-select" in _EXAMPLES
    out = _run_html_select(HTML, {"selector": ".price::text"})
    assert out["matches"] == ["US$7.50", "US$9.00"]
    assert out["count"] == 2
    with pytest.raises(HTTPException) as exc:
        _run_html_select(HTML, {})
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        _run_html_select(HTML, {"selector": ".price::text", "x": 1})
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc:
        _run_html_select(HTML, {"selector": "[[[invalid"})
    assert exc.value.status_code == 400
