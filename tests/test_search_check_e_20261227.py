"""search-check-e: residual search merge/fulltext/file shapes.

Probe-proven: evil str subclass strip() leaked a secret as the
query; gateway session-search merge crashed on garbage store
verdicts (int(list)) and bool("false") read ready/degraded;
fulltext hits with NO scope_id passed the isolation recheck;
file search roots crashed on a garbage limit.  Judgement sole
authority: search_value (fulltext hit scope judged there too).
"""
from __future__ import annotations

from src.common.search_value import (
    known_principals_clean,
    search_query_or_none,
    search_tags_clean,
)


class _EvilStr(str):
    def strip(self):  # noqa: D102
        return "SECRET-LEAKED"


def test_evil_str_subclass_never_becomes_query_or_identity():
    assert search_query_or_none(_EvilStr("hello")) is None
    assert known_principals_clean([_EvilStr("alice"), "bob"]) == ["bob"]
    assert search_tags_clean([_EvilStr("t"), "ok"]) == ["ok"]
    assert search_query_or_none(" hello ") == "hello"


def test_bounded_scan_garbage_lists():
    # Scan is capped: a valid item past the scan cap is not found
    # by walking an unbounded garbage list.
    assert search_tags_clean([123] * 20000 + ["late"]) == []
    assert known_principals_clean([123] * 20000 + ["late"]) == []


def test_gateway_merge_garbage_store_verdict_fail_closed(monkeypatch):
    import src.gateway.chat as chat

    class _Ctx:
        subtree = ["alice", "bob"]
        principal = "alice"

    monkeypatch.setattr(
        chat, "_readable_session_owners", lambda c: ["alice", "bob"])

    class _Store:
        def search(self, owner, q, limit=20, offset=0,
                   known_principals=None):
            if owner == "alice":
                return {
                    "total": [999], "ready": "false",
                    "degraded": "false", "indexed": {"x": 1},
                    "index_total": None, "notice": ["SECRET"],
                    "mode": ["x"],
                    "results": [
                        {"session_id": "s1", "turn": "x",
                         "role": ["SECRET"], "snippet": {"s": 1},
                         "created_at": "garbage"},
                        "not-a-row",
                        {"session_id": ["SECRET"], "created_at": 5},
                    ],
                }
            return {"total": "1", "results": "notalist"}

    monkeypatch.setattr(chat, "get_conversation_store", lambda: _Store())
    out = chat._search_in_scope(_Ctx(), "q", 20, 0)
    assert "SECRET" not in repr(out)
    assert out["ready"] is False  # "false" never reads ready
    assert out["degraded"] is False
    assert out["total"] == 0 and out["indexed"] == 0
    assert out["notice"] == "" and out["mode"] == "merged"
    assert len(out["results"]) == 1
    row = out["results"][0]
    assert row["session_id"] == "s1" and row["account"] == "alice"
    assert row["created_at"] == 0 and row["snippet"] == ""


def test_fulltext_hit_without_scope_never_passes(tmp_path, monkeypatch):
    from src.common import fulltext_search as ft

    index = ft.ScopedFullTextIndex(tmp_path, "space-a")
    (index.directory).mkdir(parents=True, exist_ok=True)
    (index.directory / "meta.json").write_text("{}")

    class _Doc:
        def __init__(self, scope, doc_id):
            self._scope, self._doc = scope, doc_id

        def get_all(self, field):
            if field == "scope_id":
                return self._scope
            return self._doc

    docs = [_Doc([], ["ghost"]), _Doc(["space-b"], ["other"]),
            _Doc(["space-a"], ["mine"]),
            _Doc(["space-a"], [["SECRET"]])]

    class _Searcher:
        def search(self, parsed, limit):
            class _R:
                hits = [(1.0, i) for i in range(len(docs))]
                count = 999
            return _R()

        def doc(self, address):
            return docs[address]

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
    hits, total = index.search("hello", limit=10)
    assert hits == [("mine", 1.0)]
    assert total == 996  # 999 raw count minus 3 filtered ghosts
    assert "SECRET" not in repr(hits)


def test_file_search_roots_garbage_limit_never_crashes(tmp_path):
    from src.gateway.files import _run_search_roots

    (tmp_path / "hello.txt").write_text("hello")
    for garbage in ("garbage", None, True, -5, 10 ** 9):
        hits, truncated = _run_search_roots(
            "hello", [(str(tmp_path), "", "self")], garbage, None)
        assert isinstance(hits, list) and len(hits) <= 200
        assert truncated in (True, False)
