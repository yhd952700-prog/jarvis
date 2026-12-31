"""Search residual check 2026-12-26 red-first tests.

query/filter/vector/chunk/research checks covered query terms,
offsets, embeddings and provider search. Residual entrances:
conversation search judged nothing (garbage query/limit/offset
crashed, garbage principal normalised to empty and widened to
ALL accounts, bare-string known_principals split per character),
enterprise knowledge search (garbage query/top_k/category crashed,
include_expired="false" included expired, NaN/str min_score),
and memory backend search (garbage query crashed, negative limit
sliced, empty query returned everything, garbage mem0 rows crashed
the whole result list).
Registration: docs/SEARCH-CHECK-B-20261226.md
"""
import math


def test_search_value_authority():
    from src.common.search_value import (
        known_principals_clean,
        search_flag,
        search_identity_or_none,
        search_limit,
        search_min_score,
        search_offset,
        search_query_or_none,
    )
    assert search_query_or_none("  hello ") == "hello"
    assert search_query_or_none(["hello"]) is None
    assert search_query_or_none("") is None
    assert search_query_or_none("hello\ud800") is None
    assert search_query_or_none("x" * 2001) is None
    assert search_limit("x", default=20, high=200) == 20
    assert search_limit(True, default=20, high=200) == 20
    assert search_limit(-5, default=20, high=200) == 1
    assert search_limit(10**9, default=20, high=200) == 200
    assert search_offset(10**30) <= 1_000_000
    assert search_offset("x") == 0
    assert search_min_score(math.nan) == 0.0
    assert search_min_score("0.5") == 0.0
    assert search_min_score(2) == 1.0
    assert search_flag("false") is False
    assert search_flag(True) is True
    assert search_identity_or_none(["cat"]) is None
    assert search_identity_or_none(" cat ") == "cat"
    assert known_principals_clean("alice") == ["alice"]
    assert known_principals_clean(["alice", 123, None, "bob"]) == [
        "alice", "bob"]
    assert known_principals_clean(123) == []


def test_conversation_search_garbage_fail_closed(tmp_path):
    from src.ai.conversation_store import ConversationStore
    store = ConversationStore(str(tmp_path / "c.db"))
    out = store.search("alice", ["hello"])
    assert out["results"] == [] and out["mode"] == "empty"
    out = store.search("alice", ["hello"], limit="x", offset="y")
    assert out["limit"] == 20 and out["offset"] == 0
    out = store.search("alice", ["hello"], limit=math.nan,
                       offset=10**30)
    assert out["offset"] <= 1_000_000
    # Garbage principal must never widen to all accounts.
    out = store.search(["alice"], "hello")
    assert out["results"] == [] and out["total"] == 0
    out = store.search("alice", "hello\ud800")
    assert out["results"] == []
    out = store.search("alice", "x" * 5000)
    assert out["results"] == []


def test_enterprise_search_garbage_judged():
    from src.ai.knowledge import service as ks
    viewer = ks.Viewer(principal="alice", subtree=("alice",))
    for kwargs in (
        {"query": ["hello"]},
        {"query": "hello\ud800"},
        {"query": "x" * 5000},
        {"query": "hello", "category_id": ["cat"]},
        {"query": "hello", "project_id": {"p": 1}},
    ):
        try:
            ks.search(viewer, **kwargs)
        except ks.KnowledgeError:
            pass
        else:
            raise AssertionError(f"not judged: {kwargs!r}")


def test_inmemory_search_garbage(tmp_path, monkeypatch):
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path))
    from src.knowledge.memory import InMemoryBackend, MemoryItem
    backend = InMemoryBackend(user_id="alice")
    backend._store = {}
    for i in range(3):
        item = MemoryItem(id=str(i), content=f"hello {i}",
                          user_id="alice")
        backend._store[item.id] = item
    assert backend.search(["hello"], user_id="alice") == []
    assert backend.search("", user_id="alice") == []
    assert [x.id for x in backend.search(
        "hello", user_id="alice", limit=-1)] == ["0"]
    assert len(backend.search("hello", user_id="alice",
                              limit="x")) == 3
    assert backend.search("hello", user_id=["alice"]) == []
    assert backend.search("hello", user_id="alice",
                          space_id=["s1"]) == []
    assert backend.search("hello", user_id="alice",
                          tier="semantic") == []
    bad = MemoryItem(id="g", content="hello", user_id="alice")
    bad.content = ["hello"]  # tampered stock row, read face judged
    bad.access_count = "x"
    backend._store["g"] = bad
    assert len(backend.search("hello", user_id="alice")) == 3


def test_mem0_search_garbage_zero_call_and_bad_rows():
    from src.knowledge.memory import Mem0Backend
    backend = object.__new__(Mem0Backend)
    calls = []

    class FakeMemory:
        def search(self, **kwargs):
            calls.append(kwargs)
            return {"results": [
                ["bad-row"],
                {"id": "1", "memory": "hi",
                 "metadata": {"tier": "nope", "user_id": "alice"}},
                {"id": ["2"], "memory": ["hi"],
                 "metadata": {"user_id": "alice",
                              "access_count": "x", "tags": "abc"}},
                {"id": "3", "memory": "hello",
                 "metadata": {"user_id": "alice"}},
            ]}

    backend._memory = FakeMemory()
    assert backend.search(["hello"], user_id="alice") == []
    assert backend.search("hello", user_id=["alice"]) == []
    assert backend.search("hello", user_id="alice",
                          tier="semantic") == []
    assert calls == []
    out = backend.search("hello", user_id="alice", limit="x",
                         filters=["nope"])
    assert [x.id for x in out] == ["3"]
    assert calls[0]["top_k"] == 10
    assert calls[0]["filters"] == {"user_id": "alice"}
