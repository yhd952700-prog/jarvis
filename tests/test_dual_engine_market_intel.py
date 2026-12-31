"""Dual-engine 227A: market intel digest judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.data_ops.market_intel import MarketIntelError, build_digest
from src.dual_engine.market_intel_judgement import build_request


def test_contract_shape():
    request = build_request(
        "market_intel", "space-a", {"phase": "digest"})
    assert request["method"] == "market_intel"
    assert request["space_id"] == "space-a"


ENTRIES = [
    {"space_id": "space-a", "title": "AI Chips Surge!",
     "url": "https://example.test/1", "source": "wire",
     "summary": "GPU demand grows"},
    {"space_id": "space-a", "title": "ai chips surge",
     "url": "https://example.test/2", "source": "blog",
     "summary": "duplicate normalized title"},
    {"space_id": "space-b", "title": "Foreign item",
     "url": "", "source": "", "summary": ""},
    {"title": "  ", "summary": "blank title skipped"},
    {"title": "Local News", "summary": ""},
]


def test_digest_dedupe_foreign_topics():
    out = build_digest(
        space_id="space-a", entries=ENTRIES,
        topics={"chips": ["gpu", "chip"], "none": ["zzz"]})
    assert out["space_id"] == "space-a"
    assert out["total_in"] == 5
    assert out["kept"] == 2
    assert out["duplicates_dropped"] == 1
    assert out["foreign_dropped"] == 1
    assert out["items"][0]["topics"] == ["chips"]
    assert out["items"][1]["topics"] == []
    assert out["digest_markdown"] == (
        "# 市场情报摘要（space-a）\n\n"
        "- AI Chips Surge! [chips]（来源：wire）\n"
        "  GPU demand grows\n"
        "- Local News\n")


def test_digest_limit_and_summary_truncation():
    entries = [
        {"title": f"Item {i}", "summary": "x" * 600}
        for i in range(3)
    ]
    out = build_digest(space_id="s", entries=entries, limit=2)
    assert out["kept"] == 2
    assert len(out["items"][0]["summary"]) == 500
    out_bool = build_digest(space_id="s", entries=entries, limit=True)
    assert out_bool["kept"] == 1


def test_digest_evil_lt_negative_limit_slice_count():
    class LyingLt(int):
        def __lt__(self, other):
            return False

    entries = [{"title": t} for t in "ABC"]
    out = build_digest(
        space_id="s", entries=entries, limit=LyingLt(-1))
    assert out["kept"] == 2
    assert [item["title"] for item in out["items"]] == ["A", "B"]


def test_digest_gates_fail_closed():
    with pytest.raises(MarketIntelError):
        build_digest(space_id="  ", entries=[])
    with pytest.raises(MarketIntelError):
        build_digest(space_id="s", entries="nope")
    with pytest.raises(MarketIntelError):
        build_digest(space_id="s", entries=[], topics=["nope"])
    with pytest.raises(MarketIntelError):
        build_digest(space_id="s", entries=[], limit=0)
    with pytest.raises(MarketIntelError):
        build_digest(space_id="s", entries=["nope"])


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.market_intel_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        build_digest(space_id="s", entries=ENTRIES)
