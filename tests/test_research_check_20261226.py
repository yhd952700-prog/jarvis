"""Research shape guards (research-check 20261226)."""
from __future__ import annotations

import json

from src.ai import deep_research as dr
from src.ai import web_research as wr


def test_query_and_phrase_shapes_never_repr_or_crash():
    assert wr.is_time_sensitive(["today"]) is False
    assert wr.build_search_phrase(["secret", "query"]) == ""
    assert wr.scrub_personal_data(["alice@example.com"]) == ""
    assert wr.sanitize_phrase("hello world", limit="5") == "hello world"
    assert wr.sanitize_phrase("hello world", limit=-1) == "h"
    report = wr.search(["q"], providers=[])
    assert report.ok is False and report.query == ""


def test_toggle_and_timeout_shapes():
    assert wr._enabled_value("false") is False
    assert wr._enabled_value("true") is True
    assert wr._enabled_value(0) is False
    assert wr._enabled_value("junk") is None
    import os
    old = os.environ.get(wr.TIMEOUT_ENV)
    try:
        for raw in ("inf", "nan", "1e9", "-5", "junk"):
            os.environ[wr.TIMEOUT_ENV] = raw
            assert 2.0 <= wr.timeout_seconds() <= 60.0
    finally:
        if old is None:
            os.environ.pop(wr.TIMEOUT_ENV, None)
        else:
            os.environ[wr.TIMEOUT_ENV] = old


def test_provider_selection_and_payload_shapes(monkeypatch):
    assert wr._resolve_providers("github") == [("github", wr.PROVIDERS["github"])]
    assert wr._resolve_providers([["github"], 123, " GitHub "]) == [
        ("github", wr.PROVIDERS["github"])]
    assert "github" in wr.disclosure_text("github")
    assert "g、i" not in wr.disclosure_text("github")
    wr.register_provider(["x"], lambda *a: [])
    wr.register_provider("junk-provider", "not-callable")
    assert "junk-provider" not in wr.PROVIDERS

    monkeypatch.setattr(wr, "http_get", lambda u, t, headers=None: "[]")
    assert wr._hackernews("q", 1, 1, None) == []
    assert wr._github("q", 1, 1, None) == []
    monkeypatch.setattr(wr, "http_get", lambda u, t, headers=None: json.dumps(
        {"hits": [123, {"title": ["t"], "url": ["https://x"],
                        "objectID": "42"}]}))
    hits = wr._hackernews("q", 5, 1, None)
    assert hits == []  # repr title/url never becomes a source
    monkeypatch.setattr(wr, "http_get", lambda u, t, headers=None: json.dumps(
        {"items": [{"full_name": "a/b", "html_url": "https://github.com/a/b",
                    "stargazers_count": ["9"], "description": ["d"]}]}))
    repos = wr._github("q", 5, 1, None)
    assert len(repos) == 1 and "['9']" not in repos[0].snippet


def test_search_never_raises_on_garbage_provider_output():
    def bad(phrase, limit, timeout, since):
        assert limit <= 50 and timeout <= 60
        return [wr.SourceItem(title=["t"], url=["https://x"], site="x"),
                {"title": "d", "url": "https://d.example"},
                wr.SourceItem("ok", "https://ok.example", "ok.example")]
    report = wr.search("q", limit=10 ** 9, timeout=float("inf"),
                       providers=[bad] * 100)
    assert report.ok is True
    assert sorted(s.url for s in report.sources) == [
        "https://d.example", "https://ok.example"]
    assert len(report.providers) <= 8
    assert wr.format_sources("abc", "now") == ""
    assert "['t']" not in wr.format_source_dicts(
        [{"title": ["t"], "url": ["https://x"]}], ["now"])


def test_deep_research_input_and_source_shapes():
    assert dr.decompose(["q"]) == []
    assert dr.decompose("main question", sub_questions="abc") == [
        "main question", "abc"]
    subs = dr.decompose("main", sub_questions=[["x"], 123, "real sub"])
    assert "['x']" not in subs and "123" not in subs
    assert dr._as_source_dicts(
        [{"title": ["t"], "url": ["https://x"], "live": "false"}]) == []
    assert dr._as_source_dicts(
        [{"title": "t", "url": "javascript:alert(1)"}]) == []
    live = dr._as_source_dicts(
        [{"title": "t", "url": "https://x.example", "live": "false"}])
    assert live[0]["live"] is False
    many = [{"title": "t", "url": f"https://x.example/{i}"}
            for i in range(500)]
    report = dr.run("question here", max_rounds=1,
                    search_fn=lambda q, limit: many,
                    read_fn=lambda u: {"text": "x"})
    assert len(report.sources) <= 50
    text = dr.format_report(dr.DeepResearchReport(
        question="q", sources=[{"title": "t"}], findings=[{}], ok=True))
    assert "研究报告" in text
