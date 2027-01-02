"""Deep-offset + merged-owner session search margin guard.

database-93dee95f89a3: at 500k rows the gateway page loop
re-ran the whole hit-set search once per 200 rows on deep
pages (offset 10000 = 51 scans, merged = 51 x owners), merged
search truncated at 200 candidates/owner so deep merged pages
came back empty, and the tantivy 1000-hit clamp emptied
indexed pages past offset 1000. Hardening: root/no-space
requests search once at the exact offset, merged fetches
offset+limit per owner in one search each, tantivy session
search raises its hit bound explicitly and fetches only the
page's wide rows. Public page cap stays 200.
"""
from __future__ import annotations

import pytest

import src.ai.conversation_store as conv_module
from src.gateway.account_context import AccountContext
from src.kernels.identity import _accounts


def _root_ctx(subtree=("owner",)):
    node = _accounts.AccountNode(
        principal=subtree[0], parent_id=None, depth=0,
        root_id=subtree[0])
    return AccountContext(
        principal=subtree[0], node=node, subtree=tuple(subtree))


def _seed(store, owner, sessions, turns, text="客户季度复盘"):
    for s in range(sessions):
        for turn in range(1, turns + 1):
            store.append_turn(
                f"jarvis-{owner}-session-{s:04d}", turn,
                f"{text}问题 {owner}-{s}-{turn}",
                f"{text}回答 {owner}-{s}-{turn}",
                owner_principal=owner)


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "c.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    conv_module._conversation_store = None
    conv = conv_module.get_conversation_store()
    yield conv
    conv_module._conversation_store = None


def test_root_deep_page_is_one_store_search(store, monkeypatch):
    import src.gateway.chat as chat

    _seed(store, "owner", 60, 5)  # 600 rows, all hit
    store.build_search_index()
    calls = []
    real = store.search

    def counting(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(store, "search", counting)
    out = chat.search_sessions(
        q="客", limit=20, offset=500, space_id=None,
        context=_root_ctx())
    assert out["count"] == 20 and out["total"] == 600, out
    assert out["has_more"] is True and out["mode"] == "scan"
    # One scan at the exact offset, not ceil(520/200)=3 re-scans.
    assert len(calls) == 1, calls
    assert calls[0][1]["offset"] == 500
    assert calls[0][1]["limit"] == 20


def test_merged_owner_deep_page_beyond_200_per_owner(store):
    import src.gateway.chat as chat

    owners = ("owner", "alice", "bob")
    for owner in owners:
        _seed(store, owner, 30, 5)  # 300 rows/owner, 900 total
    store.build_search_index()
    ctx = _root_ctx(owners)
    deep = chat._search_in_scope(ctx, "客", 20, 700)
    assert deep["total"] == 900 and deep["count"] == 20, deep
    assert deep["has_more"] is True
    assert {r["account"] for r in deep["results"]} <= set(owners)
    tail = chat._search_in_scope(ctx, "客", 20, 880)
    assert tail["count"] == 20 and tail["has_more"] is False
    deep_snips = {r["snippet"] for r in deep["results"]}
    tail_snips = {r["snippet"] for r in tail["results"]}
    assert not (deep_snips & tail_snips)
    past = chat._search_in_scope(ctx, "客", 20, 900)
    assert past["count"] == 0 and past["total"] == 900


def test_public_limit_cap_stays_200_window_is_internal(store):
    _seed(store, "owner", 60, 5)
    public = store.search("owner", "客", limit=500, offset=0,
                          known_principals=["owner"])
    assert public["count"] == 200 and public["limit"] == 200
    window = store.search("owner", "客", limit=500, offset=0,
                          known_principals=["owner"],
                          _limit_cap=500)
    assert window["count"] == 500 and window["total"] == 600
    garbage = store.search("owner", "客", limit="x", offset=0,
                           known_principals=["owner"],
                           _limit_cap=500)
    assert garbage["count"] == 20


def test_tantivy_hit_bound_only_widens_when_asked(tmp_path, monkeypatch):
    from src.common import fulltext_search as ft

    index = ft.ScopedFullTextIndex(tmp_path, "owner")
    index.directory.mkdir(parents=True, exist_ok=True)
    (index.directory / "meta.json").write_text("{}")
    seen = []

    class _Searcher:
        def search(self, parsed, limit):
            seen.append(limit)

            class _R:
                hits = []
                count = 0
            return _R()

        def doc(self, address):  # pragma: no cover
            raise AssertionError

    class _Index:
        schema = object()

        def reload(self):
            pass

        def searcher(self):
            return _Searcher()

    class _Query:
        @staticmethod
        def term_query(schema, field, term):
            return (field, term)

        @staticmethod
        def boost_query(q, boost):
            return q

        @staticmethod
        def boolean_query(sub):
            return sub

    class _Tantivy:
        class Occur:
            Should = 1
        Query = _Query

    monkeypatch.setattr(ft, "_load_tantivy", lambda: _Tantivy)
    monkeypatch.setattr(ft, "query_terms", lambda q: ["hello"])
    monkeypatch.setattr(index, "_open", lambda t, create: _Index())
    index.search("hello", limit=5000)
    index.search("hello", limit=5000, max_limit=5000)
    index.search("hello", limit=5000, max_limit="garbage")
    assert seen == [1000, 5000, 1000], seen


def test_deep_indexed_page_bypasses_tantivy_topk(store):
    # Runs 53283430830/53284467847: tantivy top-10020 p95
    # 4704.6ms, FTS5 window join p95 11099.2ms, scan deep
    # 704.2/999.8ms at 500k. Past 1000 candidates the honest
    # scan face serves deep pages, degraded + notice stated.
    _seed(store, "owner", 60, 10)  # 1200 rows
    store.build_search_index()
    deep = store.search("owner", "客户", limit=20, offset=1100,
                        known_principals=["owner"])
    assert deep["count"] == 20 and deep["total"] == 1200, deep
    assert deep["mode"] == "scan" and deep["degraded"] is True
    assert "变慢" in deep["notice"], deep
    assert deep["has_more"] is True
