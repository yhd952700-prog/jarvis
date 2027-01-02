"""Session search index deep-pagination p95 margin guard.

database-724eb762db06: run 53290491133 index deep-pagination
p95 856.6ms + single-char degrade 789.7ms against the 2000ms
gate. Root cause was per-request scan-face work, not the
gate: idx_conv_owner is (owner_principal, turn, seq), so
owner-equality + ORDER BY seq DESC walked the owner
turn-major with scattered content fetches, and the
COUNT(*) OVER() window materialised + temp-B-tree-sorted
the whole hit set before LIMIT could bite.

Hardening, semantics unchanged:
- idx_conv_owner_seq (owner_principal, seq) serves the
  ordered search page directly (same pattern as
  idx_conv_principal_seq for history mount).
- Scan face counts by partition: page first (early exit),
  exact total = offset + limit + hits below the page's
  last seq; short page proves exhaustion; empty past-tail
  page falls back to the full count. Page scan + tail
  count partition the owner's rows, each instr() once,
  one read transaction = one snapshot. FTS5 face keeps
  the window form (its page cannot early-exit).

200k-row local component: deep page 423 -> 87ms,
single-char 219 -> 111ms, single-char deep 300 -> 146ms.
This guard pins brute-force equivalence (dense/sparse/
rare, shallow/deep/exact-tail/past-tail, merged window,
legacy all-account, selective owner), the index + query
plans, and no leaked read transaction.
"""
from __future__ import annotations

import re


def _seeded_store(tmp_path):
    from src.ai.conversation_store import ConversationStore

    store = ConversationStore(str(tmp_path / "c.db"))
    rows = []
    for owner, sessions in (("owner", 60), ("alice", 10)):
        for s in range(sessions):
            for turn in range(1, 11):
                for role in ("user", "assistant"):
                    # 客 sparse (1/8 of sessions), 复盘 dense.
                    topic = "客户续约" if s % 8 == 1 else "供应链"
                    rows.append((
                        f"jarvis-{owner}-session-{s:04d}", turn, role,
                        f"季度复盘 {topic} 标记{owner}-{s}-{turn}-{role}",
                        1700000000.0 + len(rows), owner))
    store._conn.executemany(
        "INSERT INTO conversation_turns "
        "(principal_id, turn, role, content, created_at, "
        "owner_principal) VALUES (?, ?, ?, ?, ?, ?)", rows)
    store._conn.commit()
    store.build_search_index()
    return store


def _brute(store, owner, query, limit, offset):
    raw = store._conn.execute(
        "SELECT seq, content, owner_principal "
        "FROM conversation_turns ORDER BY seq DESC").fetchall()
    hits = [content for _seq, content, row_owner in raw
            if (owner is None or row_owner == owner)
            and query in content]
    page = hits[offset:offset + limit]
    markers = [re.search(r"标记(\S+)", text).group(1)
               for text in page]
    return len(hits), markers


def _markers(result):
    return [re.search(r"标记(\S+)", row["snippet"]).group(1)
            for row in result["results"]]


def test_scan_partition_matches_brute_force(tmp_path):
    store = _seeded_store(tmp_path)
    cases = [
        # (owner, query, limit, offset, extra kwargs)
        ("owner", "客", 20, 0, {}),          # single-char shallow
        ("owner", "客", 20, 100, {}),        # single-char deep
        ("owner", "客", 20, 140, {}),        # exact tail (160 hits)
        ("owner", "客", 20, 160, {}),        # past tail, empty page
        ("owner", "客", 20, 500, {}),        # far past tail
        ("owner", "复盘", 20, 1100, {}),     # index deep -> scan
        ("owner", "复盘", 20, 1180, {}),     # deep exact tail
        ("owner", "复盘", 20, 1200, {}),     # deep past tail
        ("owner", "客", 500, 0, {"_limit_cap": 500}),  # merged window
        ("alice", "客", 20, 0, {}),          # selective owner
        ("alice", "复盘", 20, 190, {}),
        (None, "客", 20, 100, {}),           # legacy all-account
        (None, "复盘", 20, 1300, {}),
    ]
    for owner, query, limit, offset, extra in cases:
        result = store.search(
            owner, query, limit=limit, offset=offset,
            known_principals=["owner", "alice"], **extra)
        total, markers = _brute(store, owner, query, limit, offset)
        assert result["total"] == total, (owner, query, offset, result)
        assert result["count"] == len(markers), (owner, query, offset)
        assert _markers(result) == markers, (owner, query, offset)
        assert result["has_more"] is (offset + len(markers) < total)
        # Partition read transaction must not leak.
        assert store._conn.in_transaction is False


def test_owner_seq_index_and_plans(tmp_path):
    store = _seeded_store(tmp_path)
    indexes = {
        row[1]: row[2] for row in store._conn.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE type = 'index' AND tbl_name = 'conversation_turns'")}
    assert "idx_conv_owner_seq" in indexes, indexes
    assert "(owner_principal, seq)" in indexes["idx_conv_owner_seq"]
    page_plan = " ".join(
        str(row[-1]) for row in store._conn.execute(
            "EXPLAIN QUERY PLAN SELECT t.seq, t.content "
            "FROM conversation_turns t "
            "WHERE t.owner_principal = ? "
            "AND instr(t.content, ?) > 0 "
            "ORDER BY t.seq DESC LIMIT ? OFFSET ?",
            ("owner", "客", 20, 100)))
    assert "idx_conv_owner_seq" in page_plan, page_plan
    assert "TEMP B-TREE" not in page_plan, page_plan
    tail_plan = " ".join(
        str(row[-1]) for row in store._conn.execute(
            "EXPLAIN QUERY PLAN SELECT COUNT(*) "
            "FROM conversation_turns t "
            "WHERE t.owner_principal = ? "
            "AND instr(t.content, ?) > 0 AND t.seq < ?",
            ("owner", "客", 1000)))
    assert "idx_conv_owner_seq" in tail_plan, tail_plan


def test_fts_face_keeps_window_scan_face_partitions():
    from pathlib import Path

    store_src = (
        Path(__file__).resolve().parents[1]
        / "src" / "ai" / "conversation_store.py"
    ).read_text(encoding="utf-8")
    # FTS5 face: window count stays (page cannot early-exit
    # past the MATCH posting scan; partition would rescan).
    assert "COUNT(*) OVER()" in store_src
    assert "partition=not use_fts" in store_src
    assert "database-724eb762db06" in store_src
