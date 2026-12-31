"""Patrol takeover108: htmldate webpage-date single-exit guard."""
from src.common.html_date import extract_html_date


def test_meta_and_jsonld_dates():
    assert extract_html_date(
        '<html><head><meta property="article:published_time" '
        'content="2026-12-01T10:00:00+08:00"></head><body>x</body></html>'
    ) == "2026-12-01"
    assert extract_html_date(
        '<html><head><script type="application/ld+json">'
        '{"datePublished":"2025-01-02"}</script></head></html>'
    ) == "2025-01-02"
    assert extract_html_date(
        "<html><body><p>Published on March 5, 2024</p></body></html>"
    ) == "2024-03-05"


def test_no_date_and_future_return_none():
    assert extract_html_date("<html><body>no date</body></html>") is None
    assert extract_html_date(
        '<html><head><meta property="article:published_time" '
        'content="2999-01-01"></head></html>') is None


def test_garbage_fail_closed_no_fetch():
    for bad in [None, 123, b"<html></html>", [], "", "   ",
                "https://example.com/page", "not html {{{",
                "<html>" + "x" * 2_000_001]:
        assert extract_html_date(bad) is None, repr(bad)[:60]
