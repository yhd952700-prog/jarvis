"""H concurrent-write consistency drill (database-93ee37a67ef8).

Multi-process writers through the single connection authority
``src.common.sqlite_connection.connect_sqlite`` (FK on, busy_timeout,
journal DELETE, mmap 0) must lose no rows, FK must reject orphans
under load, and Space isolation must hold: every row lands in its
own space, cross-space guarded updates touch nothing, and a same-key
race has exactly one winner. Evidence is counts + hash equality:
the full (space, seq, payload-hash) set read back must equal the
deterministic expected set computed before any writer ran.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import sqlite3

WORKERS = 6
ROWS_PER_WORKER = 50
SPACES = ("space-a", "space-b", "space-c")
BATCH = 10

SCHEMA = """
CREATE TABLE spaces (id TEXT PRIMARY KEY);
CREATE TABLE items (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES spaces(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE (space_id, seq)
);
CREATE INDEX idx_items_space_seq ON items (space_id, seq);
"""


def _payload(space: str, worker: int, seq: int) -> str:
    return hashlib.sha256(f"{space}:{worker}:{seq}".encode()).hexdigest()


def _expected() -> set[tuple[str, int, str]]:
    out = set()
    for worker in range(WORKERS):
        space = SPACES[worker % len(SPACES)]
        for seq in range(worker * ROWS_PER_WORKER,
                         (worker + 1) * ROWS_PER_WORKER):
            out.add((space, seq, _payload(space, worker, seq)))
    return out


def _writer(db_path: str, worker: int, barrier, queue) -> None:
    from src.common.sqlite_connection import connect_sqlite

    space = SPACES[worker % len(SPACES)]
    result = {"worker": worker, "written": 0, "fk_rejected": 0,
              "race_won": 0, "errors": []}
    try:
        conn = connect_sqlite(db_path)
        try:
            assert conn.execute(
                "PRAGMA foreign_keys").fetchone()[0] == 1
            barrier.wait(timeout=60)
            seqs = list(range(worker * ROWS_PER_WORKER,
                              (worker + 1) * ROWS_PER_WORKER))
            for start in range(0, len(seqs), BATCH):
                conn.execute("BEGIN IMMEDIATE")
                for seq in seqs[start:start + BATCH]:
                    conn.execute(
                        "INSERT INTO items(id, space_id, seq, payload)"
                        " VALUES (?, ?, ?, ?)",
                        (f"{space}-{seq}", space, seq,
                         _payload(space, worker, seq)))
                    result["written"] += 1
                conn.commit()
            # FK under load: orphan space must be rejected, no row kept.
            try:
                conn.execute(
                    "INSERT INTO items(id, space_id, seq, payload)"
                    " VALUES (?, 'ghost-space', ?, 'x')",
                    (f"ghost-{worker}", worker))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.rollback()
                result["fk_rejected"] = 1
            # Same-key race across all workers: exactly one winner.
            cur = conn.execute(
                "INSERT INTO items(id, space_id, seq, payload)"
                " VALUES ('race-row', ?, -1, 'race')"
                " ON CONFLICT(space_id, seq) DO NOTHING",
                (SPACES[0],))
            conn.commit()
            result["race_won"] = cur.rowcount
        finally:
            conn.close()
    except BaseException as exc:  # noqa: BLE001 - reported, asserted parent
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    queue.put(result)


def test_concurrent_writers_lose_no_rows_fk_and_space_hold(tmp_path):
    from src.common.sqlite_connection import connect_sqlite

    db_path = str(tmp_path / "drill.db")
    conn = connect_sqlite(db_path)
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO spaces(id) VALUES (?)",
                     [(s,) for s in SPACES])
    conn.commit()
    conn.close()

    ctx = mp.get_context("fork")
    barrier = ctx.Barrier(WORKERS)
    queue = ctx.Queue()
    procs = [ctx.Process(target=_writer,
                         args=(db_path, w, barrier, queue))
             for w in range(WORKERS)]
    for p in procs:
        p.start()
    results = [queue.get(timeout=120) for _ in range(WORKERS)]
    for p in procs:
        p.join(timeout=60)
        assert p.exitcode == 0, p.exitcode

    assert [r["errors"] for r in results] == [[]] * WORKERS, results
    assert sum(r["written"] for r in results) == WORKERS * ROWS_PER_WORKER
    assert sum(r["fk_rejected"] for r in results) == WORKERS
    assert sum(r["race_won"] for r in results) == 1

    conn = connect_sqlite(db_path)
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        rows = conn.execute(
            "SELECT space_id, seq, payload FROM items WHERE seq >= 0"
        ).fetchall()
        # Row-count + hash equality against the precomputed set.
        assert len(rows) == WORKERS * ROWS_PER_WORKER
        assert set(rows) == _expected()
        per_space = dict(conn.execute(
            "SELECT space_id, COUNT(*) FROM items WHERE seq >= 0"
            " GROUP BY space_id").fetchall())
        assert per_space == {s: WORKERS * ROWS_PER_WORKER // len(SPACES)
                             for s in SPACES}
        assert conn.execute(
            "SELECT COUNT(*) FROM items WHERE space_id = 'ghost-space'"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM items WHERE seq = -1").fetchone()[0] == 1
        # Space isolation: a guarded cross-space update touches nothing
        # and the victim payload hash is unchanged.
        victim = conn.execute(
            "SELECT id, space_id, payload FROM items"
            " WHERE seq = 0").fetchone()
        cur = conn.execute(
            "UPDATE items SET payload = 'tampered'"
            " WHERE id = ? AND space_id = ?",
            (victim[0], SPACES[1] if victim[1] != SPACES[1] else SPACES[0]))
        conn.commit()
        assert cur.rowcount == 0
        assert conn.execute(
            "SELECT payload FROM items WHERE id = ?",
            (victim[0],)).fetchone()[0] == victim[2]
        digest = hashlib.sha256(
            json.dumps(sorted(rows)).encode()).hexdigest()
        print("DRILL_EVIDENCE " + json.dumps({
            "workers": WORKERS, "rows_per_worker": ROWS_PER_WORKER,
            "rows": len(rows), "per_space": per_space,
            "fk_rejected": sum(r["fk_rejected"] for r in results),
            "race_winners": sum(r["race_won"] for r in results),
            "rowset_sha256": digest,
        }, sort_keys=True))
    finally:
        conn.close()
