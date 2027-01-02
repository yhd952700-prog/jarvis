"""Tantivy cold-build margin guard (database-be18809b773f).

Run 53314108802 disclosed tantivy_build_ms=251122 for the
500k-row cold rebuild -- the largest cold cost left in
session-scale evidence. Root cause: validated_index_doc ran
the full secret-shaped identity judgement twice per document
(doc_id and group_id, the identical seq string for
conversation rows), and background warmup only built FTS5,
so the rebuild landed synchronously on the first search
under the store lock.

Pins: identical doc/group judged once with identical verdict
(secret-shaped ids still refused, distinct groups still
judged separately), persistence reuse is a no-op ensure,
append-after-build takes the incremental watermark path,
rebuild does not hold the store lock, and background warmup
builds the index without a user search. Gate/semantics
unchanged; no timing assertions (runner variance).
"""
from __future__ import annotations

import threading

import pytest

from src.ai.conversation_store import ConversationStore
from src.common import index_value as iv
from src.common.fulltext_search import ScopedFullTextIndex


def test_identical_doc_and_group_judged_once(monkeypatch):
    calls = []
    real = iv.identity_or_none

    def counting(value, *, max_len=iv.MAX_ID):
        calls.append(value)
        return real(value, max_len=max_len)

    monkeypatch.setattr(iv, "identity_or_none", counting)
    doc = iv.validated_index_doc(
        {"doc_id": "500000", "group_id": "500000", "body": "季度复盘"})
    assert doc["doc_id"] == doc["group_id"] == "500000"
    assert calls == ["500000"], calls


def test_distinct_group_still_judged_separately(monkeypatch):
    calls = []
    real = iv.identity_or_none

    def counting(value, *, max_len=iv.MAX_ID):
        calls.append(value)
        return real(value, max_len=max_len)

    monkeypatch.setattr(iv, "identity_or_none", counting)
    doc = iv.validated_index_doc(
        {"doc_id": "d1", "group_id": "g1", "body": "季度复盘"})
    assert (doc["doc_id"], doc["group_id"]) == ("d1", "g1")
    assert calls == ["d1", "g1"], calls


def test_secret_shaped_identical_id_still_refused():
    # Dedup must not weaken the judgement: a secret-shaped
    # doc_id is refused even when group_id repeats it.
    with pytest.raises(ValueError):
        iv.validated_index_doc({
            "doc_id": "4111111111111111",
            "group_id": "4111111111111111",
            "body": "季度复盘",
        })


def _store(tmp_path, rows=30):
    store = ConversationStore(str(tmp_path / "conv.db"))
    for turn in range(1, rows + 1):
        store.append_turn(
            "jarvis-owner-session-0000", turn,
            f"季度复盘问题 {turn}", f"季度复盘回答 {turn}",
            owner_principal="owner")
    store.build_search_index()
    return store


def test_warmup_builds_then_persistence_reuse_is_noop(
        tmp_path, monkeypatch):
    store = _store(tmp_path)
    assert store.warm_tantivy_indexes() is True
    thread = store._tantivy_warm_thread
    assert thread is not None
    thread.join(timeout=60)
    assert not thread.is_alive()

    rebuilds = []
    real_rebuild = ScopedFullTextIndex.rebuild

    def counting_rebuild(self, docs, fingerprint, meta_extra=None):
        rebuilds.append(fingerprint)
        return real_rebuild(self, docs, fingerprint, meta_extra)

    monkeypatch.setattr(
        ScopedFullTextIndex, "rebuild", counting_rebuild)
    body = store.search(
        "owner", "复盘", limit=20, offset=0,
        known_principals=["owner"])
    assert body["mode"] == "tantivy-bigram", body
    assert body["total"] == 60, body
    # Fingerprint already matches the warmed index: the first
    # user search pays no rebuild.
    assert rebuilds == [], rebuilds


def test_append_after_build_takes_incremental_path(
        tmp_path, monkeypatch):
    store = _store(tmp_path)
    first = store.search(
        "owner", "复盘", limit=20, offset=0,
        known_principals=["owner"])
    assert first["mode"] == "tantivy-bigram", first
    assert first["total"] == 60, first

    rebuilds = []
    adds = []
    real_rebuild = ScopedFullTextIndex.rebuild
    real_add = ScopedFullTextIndex.add_documents

    def counting_rebuild(self, docs, fingerprint, meta_extra=None):
        rebuilds.append(fingerprint)
        return real_rebuild(self, docs, fingerprint, meta_extra)

    def counting_add(self, docs, fingerprint, meta_extra=None):
        adds.append(len(docs))
        return real_add(self, docs, fingerprint, meta_extra)

    monkeypatch.setattr(
        ScopedFullTextIndex, "rebuild", counting_rebuild)
    monkeypatch.setattr(
        ScopedFullTextIndex, "add_documents", counting_add)
    store.append_turn(
        "jarvis-owner-session-0000", 31,
        "季度复盘问题 31", "季度复盘回答 31",
        owner_principal="owner")
    body = store.search(
        "owner", "复盘", limit=20, offset=0,
        known_principals=["owner"])
    assert body["mode"] == "tantivy-bigram", body
    assert body["total"] == 62, body
    assert rebuilds == [], rebuilds
    assert adds == [2], adds


def test_rebuild_does_not_hold_store_lock(tmp_path, monkeypatch):
    store = _store(tmp_path)
    lock_free_during_rebuild = []
    real_rebuild = ScopedFullTextIndex.rebuild

    def probing_rebuild(self, docs, fingerprint, meta_extra=None):
        acquired = []

        def probe():
            got = store._lock.acquire(timeout=5)
            acquired.append(got)
            if got:
                store._lock.release()

        thread = threading.Thread(target=probe)
        thread.start()
        thread.join(timeout=10)
        lock_free_during_rebuild.append(acquired == [True])
        return real_rebuild(self, docs, fingerprint, meta_extra)

    monkeypatch.setattr(
        ScopedFullTextIndex, "rebuild", probing_rebuild)
    body = store.search(
        "owner", "复盘", limit=20, offset=0,
        known_principals=["owner"])
    assert body["mode"] == "tantivy-bigram", body
    assert lock_free_during_rebuild == [True]


def test_canonical_decimal_id_gate_equivalence():
    # Second pass (database-8290c5d42630): canonical decimal
    # ids <=10 digits skip the secret authority scan (bare
    # digit secret shapes start at 11 digits); every other
    # spelling keeps the full judgement and its verdict.
    for ok in ("0", "7", "500000", "1234567890", "9876543210"):
        assert iv.identity_or_none(ok, max_len=1024) == ok
    for refused in (
            "13800138000",        # 11-digit CN mobile
            "85298718421",        # 852 + 8 HK
            "4111111111111111",   # 16-digit Luhn card
            "4222222222222",      # 13-digit Luhn card
            "0555016296",         # leading-zero phone shape
            "0000000000",         # leading-zero spelling
    ):
        assert iv.identity_or_none(refused, max_len=1024) is None, refused
    # Whitespace-split secret still compacts and refuses.
    assert iv.identity_or_none(
        "13800 138000", max_len=1024) is None


def test_unsafe_char_memo_equivalence():
    # Memoised per-char verdicts must not drift: control,
    # bidi format and noncharacters still refuse on repeat
    # (memo hit), joiners stay allowed, and a variation
    # selector beside ASCII alnum still refuses (neighbour
    # dependent, never memoised).
    for bad in ("a\x01b", "a\u202eb", "a\ufdd0b", "a\u034fb"):
        assert iv._has_control(bad) is True
        assert iv._has_control(bad) is True
    assert iv._has_control("季度\u200d复盘") is False
    assert iv._has_control("季度\u200d复盘") is False
    assert iv._has_control("a\ufe0f") is True
    assert iv._has_control("\u4e2d\ufe0f") is False
