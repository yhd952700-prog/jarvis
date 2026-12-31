"""search-check-d: residual search entrances fail-closed.

Probe-proven defects: knowledge document search fed container
queries (secret repr) to the embedder and echoed them back,
garbage top_k/threshold rode to the store, a garbage scope
crashed, abstain="false" read truthy; CLI memory search crashed
on container queries and tampered entry rows, bool/huge limits
rode through.  Judgement sole authority: search_value.
"""
from __future__ import annotations

import pytest

from src.cli.memory_commands import (
    CliMemoryEntry,
    CliMemoryType,
    MemoryCommandManager,
)
from src.knowledge.documents import KnowledgeDocumentService


def _cli(entries=()):
    manager = MemoryCommandManager.__new__(MemoryCommandManager)
    manager._memories = {e.memory_id: e for e in entries}
    return manager


def _docs(calls):
    service = KnowledgeDocumentService.__new__(KnowledgeDocumentService)
    service.status = lambda: {"enabled": True, "provider": "fake"}

    class _Emb:
        name = "fake"
        model = "m"

        def embed(self, texts):
            calls.append(("embed", texts))
            return [[0.1, 0.2]]

    class _Store:
        def search(self, vec, top_k=None, threshold=None, **kw):
            calls.append(("store", top_k, threshold, kw))
            return []

    service._embedding = lambda: _Emb()
    service._store = lambda: _Store()
    return service


def test_cli_container_query_never_crashes_or_echoes():
    manager = _cli()
    for garbage in ({"secret": "x"}, None, 123, ["a"]):
        out = manager.search_memory(garbage)
        assert out["items"] == [] and out["total"] == 0
        assert "secret" not in repr(out)


def test_cli_limit_judged_and_filters_judged():
    entry = CliMemoryEntry(
        memory_id="1", content="hello world",
        memory_type=CliMemoryType.SEMANTIC)
    manager = _cli([entry])
    out = manager.search_memory("hello", limit=True)
    assert out["limit"] == 10 and out["total"] == 1
    out = manager.search_memory("hello", limit=10 ** 9)
    assert out["limit"] == 1000
    out = manager.search_memory(
        "hello", memory_type={"x": 1}, category=["x"])
    assert out["total"] == 1  # garbage filters read as no filter


def test_cli_tampered_entry_row_never_crashes_search():
    entry = CliMemoryEntry(
        memory_id="1", content="hello",
        memory_type=CliMemoryType.SEMANTIC)
    entry.content = {"secret": "x"}
    entry.category = {"a": 1}
    entry.tags = "secret-tag"
    entry.importance = "high"
    manager = _cli([entry])
    out = manager.search_memory("secret")
    # Bare-string tag is one judged tag and may match; the
    # tampered container fields must never echo back.
    for item in out["items"]:
        assert item["content"] == "" and item["category"] == ""
        assert item["importance"] == 0.0


def test_docs_container_query_never_reaches_embedder_or_echo():
    calls = []
    service = _docs(calls)
    out = service.search({"secret": "x"})
    assert out["hits"] == [] and out["count"] == 0
    assert "secret" not in repr(out)
    assert calls == []
    out = service.search("")
    assert out["hits"] == [] and calls == []


def test_docs_topk_threshold_abstain_scope_judged():
    calls = []
    service = _docs(calls)
    out = service.search("hi", top_k="x")
    assert out["top_k"] == 4
    out = service.search("hi", top_k=-3)
    assert out["top_k"] == 1
    with pytest.raises(ValueError):
        service.search("hi", threshold="x")
    out = service.search("hi", scope={"x": 1})
    assert out["hits"] == []  # garbage scope fail-closed, no widen
    out = service.search("hi", abstention_config={"x": 1})
    assert out["hits"] == []
