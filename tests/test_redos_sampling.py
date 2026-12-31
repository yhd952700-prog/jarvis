"""ReDoS 抽样修配套测试（安全706 ReDoS/over-broad/bad-tag 类）。

真缺陷三类：survey 脱敏无界正则、web_scraper 正则回退无界、
natural-schedule cron 字符类 `/-a` 误含标点区间。
误报类（不在此改）：terminal 检测已有命令长度上限、external_requests
已有 _MAX_TEXT、emoji unicode 区间为设计内、vendor/ui 副本待排除登记。
"""
import time

from src.data_ops.survey_analysis import _redact


def test_redact_normal_email_and_phone_still_masked():
    out = _redact("联系 a.b+tag@example.co.uk 或 +86 138-0013-8000 谢谢")
    assert "example" not in out and "138" not in out
    assert out.count("[已脱敏]") == 2


def test_redact_long_word_and_digit_runs_fast():
    evil = ("a" * 200_000) + "@" + ("b" * 200_000) + " " + \
        ("1 " * 100_000) + ("9" * 100_000)
    start = time.monotonic()
    out = _redact(evil)
    assert time.monotonic() - start < 2.0
    assert len(out) <= 4000


def test_scraper_regex_fallback_bounded_and_correct():
    from plugins.web_scraper.web_scraper_plugin import WebScraperPlugin

    plugin = WebScraperPlugin.__new__(WebScraperPlugin)
    html = ("<html><head><title>T</title>"
            "<script>var x=1;</script><style>.a{}</style></head>"
            "<body><p>Hello <b>world</b></p></body></html>")
    meta = plugin._extract_metadata_regex(html, "https://example.com/")
    assert meta.title == "T"
    evil = "<script" * 50_000 + "<title>" + ("x" * 200_000)
    start = time.monotonic()
    plugin._extract_metadata_regex(evil, "https://example.com/")
    assert time.monotonic() - start < 2.0


def test_natural_schedule_cron_class_escaped():
    src = open("sidecar/src/natural-schedule.ts", encoding="utf-8").read()
    assert r"[0-9*,/\-a-zA-Z]" in src
    assert "[0-9*,/-a-zA-Z]" not in src
