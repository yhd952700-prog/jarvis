"""ddgs 通用网页搜索 provider（2026-12-20 全球专业工具审计真装入）。

本机出口对搜索引擎受限（primp DNS/挑战页），真网实测归 Hughes 机器；
此处以注入 fake DDGS 类验证接线契约：结果映射、无 URL 丢弃、
timelimit 传递、默认启用与披露在位。失败隔离由既有 search 测试覆盖。
"""
import sys
import types

from src.ai import web_research as wr


def _fake_ddgs_module(rows, captured):
    module = types.ModuleType("ddgs")

    class DDGS:
        def __init__(self, timeout=None):
            captured["timeout"] = timeout

        def text(self, phrase, max_results=None, timelimit=None, backend=None):
            captured.update(phrase=phrase, max_results=max_results,
                            timelimit=timelimit, backend=backend)
            return rows

    module.DDGS = DDGS
    return module


def test_ddgs_maps_results_and_drops_urlless(monkeypatch):
    captured = {}
    rows = [
        {"title": "Example", "href": "https://example.com/a", "body": "snippet"},
        {"title": "No URL", "href": "", "body": "x"},
        {"title": "", "href": "https://example.com/b", "body": "y"},
        "not-a-dict",
    ]
    monkeypatch.setitem(sys.modules, "ddgs", _fake_ddgs_module(rows, captured))
    items = wr._ddgs("open source", 5, 8.0, 7)
    assert [i.url for i in items] == ["https://example.com/a"]
    assert items[0].site == "example.com"
    assert items[0].snippet == "snippet"
    assert captured == {"timeout": 8, "phrase": "open source",
                        "max_results": 5, "timelimit": "w",
                        "backend": "duckduckgo,bing,brave"}


def test_ddgs_empty_phrase_no_call(monkeypatch):
    captured = {}
    monkeypatch.setitem(sys.modules, "ddgs", _fake_ddgs_module([], captured))
    assert wr._ddgs("", 5, 8.0, None) == []
    assert captured == {}


def test_ddgs_default_enabled_and_disclosed(monkeypatch):
    monkeypatch.delenv(wr.PROVIDERS_ENV, raising=False)
    assert wr.provider_names()[0] == "ddgs"
    assert "ddgs" in wr.PROVIDERS
    assert "html.duckduckgo.com" in wr.disclosure_text()
