"""Single-char degrade scan p95 margin hardening guard.

database-bf299929edce: single-char search p95 836.3ms against
the 2000ms gate (session-scale run 53280147207). Root cause was
per-request degrade-path work, not the gate: the scan predicate
paid lower(content) allocation on all 500k rows, and the
window-count page query carried wide columns (content included)
for every hit through the ORDER BY temp B-tree to keep 20.

Hardening, semantics unchanged:
- _scan_match drops lower() only when the query has no ASCII
  letter (SQLite lower() folds ASCII only, so the fold can
  neither create nor destroy such a query), and pre-folds the
  parameter ASCII-only otherwise (never Python str.lower,
  which would fold Ä->ä against SQLite semantics).
- _run_search windows over seq alone in a CTE, then joins back
  for the page's wide columns (one statement, same snapshot).

This guard pins predicate equivalence against real SQLite over
a corpus including blob/numeric stored rows, and store-level
single-char total/page/deep-page/past-tail behaviour.
"""
from __future__ import annotations

import sqlite3

CONTENTS = [
    "客户续约与季度复盘",
    "Hello WORLD hello",
    "Äpfel und äpfel",
    "ABC123abc",
    "纯中文没有命中字",
    "",
    "客",
    "Kunde 客户 KUNDE",
    12345,
    b"\xe5\xae\xa2ABC\xe5\xae\xa2",
    b"plain blob XYZ",
]
QUERIES = ["客", "户", "hello", "HELLO", "ä", "Ä", "abc", "ABC",
           "234", "xyz", "XYZ", "客A", "a客", "不存在", " "]


def test_scan_match_equivalent_to_legacy_predicate():
    from src.ai.conversation_store import _scan_match

    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE conversation_turns (content)")
    conn.executemany(
        "INSERT INTO conversation_turns VALUES (?)",
        [(c,) for c in CONTENTS])
    for query in QUERIES:
        fragment, param = _scan_match(query)
        new = [r[0] for r in conn.execute(
            "SELECT rowid FROM conversation_turns t "
            f"WHERE {fragment} ORDER BY rowid", (param,))]
        legacy = [r[0] for r in conn.execute(
            "SELECT rowid FROM conversation_turns t "
            "WHERE instr(lower(t.content), lower(?)) > 0 "
            "ORDER BY rowid", (query,))]
        assert new == legacy, (query, fragment, param, new, legacy)


def test_scan_match_shape_pins():
    from src.ai.conversation_store import _scan_match

    # Caseless query: no lower() anywhere.
    fragment, param = _scan_match("客")
    assert fragment == "instr(t.content, ?) > 0" and param == "客"
    # ASCII letters: content still folded, param pre-folded
    # ASCII-only (Ä untouched, matching SQLite lower()).
    fragment, param = _scan_match("ÄBC")
    assert fragment == "instr(lower(t.content), ?) > 0"
    assert param == "Äbc"


def _seeded_store(tmp_path):
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(str(tmp_path / "c.db"))
    for s in range(30):
        for turn in range(1, 6):
            store.append_turn(
                f"jarvis-owner-session-{s:04d}", turn,
                f"客户问题 {s}-{turn}", f"客户回答 {s}-{turn}",
                owner_principal="owner")
    store.build_search_index()
    return store


def test_single_char_scan_total_page_and_tail(tmp_path):
    store = _seeded_store(tmp_path)
    page = store.search("owner", "客", limit=20, offset=0,
                        known_principals=["owner"])
    assert page["mode"] == "scan" and page["degraded"] is True
    assert "变慢" in page["notice"]
    assert page["total"] == 300 and page["count"] == 20
    assert page["has_more"] is True
    deep = store.search("owner", "客", limit=20, offset=280,
                        known_principals=["owner"])
    assert deep["total"] == 300 and deep["count"] == 20
    assert deep["has_more"] is False
    # Past-the-tail empty page still reports the true total
    # (fallback count), never 0.
    past = store.search("owner", "客", limit=20, offset=300,
                        known_principals=["owner"])
    assert past["total"] == 300 and past["count"] == 0
    assert past["results"] == []
    # Page order is seq-descending across the deferred join:
    # first page and deep page must not overlap.
    first_snippets = {r["snippet"] for r in page["results"]}
    deep_snippets = {r["snippet"] for r in deep["results"]}
    assert not (first_snippets & deep_snippets)


def test_two_char_indexed_path_unchanged(tmp_path):
    store = _seeded_store(tmp_path)
    out = store.search("owner", "客户", limit=20, offset=0,
                       known_principals=["owner"])
    assert out["total"] == 300 and out["count"] == 20
    from src.ai.conversation_store import _fts_query

    if store._fts_available and out["indexed"] > 0 \
            and _fts_query("客户") is not None:
        # Indexed face (Actions venv): must not degrade.
        assert out["mode"] in ("tantivy-bigram", "fts5-bigram")
        assert out["degraded"] is False
    else:
        # Tokenizer/index unavailable in this interpreter:
        # honest scan degradation, never a fake indexed claim.
        assert out["mode"] == "scan" and out["degraded"] is True
