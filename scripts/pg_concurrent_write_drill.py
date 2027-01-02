"""PG concurrent-write hash-set drill (database-d3b3ac4fc9fa).

Same drill shape as the SQLite face
``tests/test_h_concurrent_write_consistency.py`` (database-93ee37a67ef8:
6 processes x 50 rows, deterministic payload hashes), run against a
real PostgreSQL service container in GitHub Actions -- the pinned
unlock in docs/database-not-verified-terminal-audit-20270101.md item 4.
The SQLite 300/300 result must never be quoted as PG-proven; this
script is the PG proof and fails closed on any non-PostgreSQL
DATABASE_URL so it cannot silently degrade to another engine.

Evidence: one ``PG_DRILL_EVIDENCE {json}`` line with row count,
per-space counts, FK rejections, race winners and the rowset
sha256. The expected set is computed before any writer runs and the
read-back set must equal it exactly (hash-set equality). Because the
payload formula matches the SQLite drill, the digest must also match
its 682065cd... rowset digest.

Driver: psycopg v3 from the locked pyproject [postgres] extra --
the repo's single PG driver authority, no psycopg2.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import sys

WORKERS = 6
ROWS_PER_WORKER = 50
SPACES = ("space-a", "space-b", "space-c")
BATCH = 10

SCHEMA = """
DROP TABLE IF EXISTS pg_drill_items;
DROP TABLE IF EXISTS pg_drill_spaces;
CREATE TABLE pg_drill_spaces (id TEXT PRIMARY KEY);
CREATE TABLE pg_drill_items (
    id TEXT PRIMARY KEY,
    space_id TEXT NOT NULL REFERENCES pg_drill_spaces(id)
        ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE (space_id, seq)
);
CREATE INDEX idx_pg_drill_items_space_seq
    ON pg_drill_items (space_id, seq);
"""


def payload(space: str, worker: int, seq: int) -> str:
    return hashlib.sha256(f"{space}:{worker}:{seq}".encode()).hexdigest()


def expected_rows() -> set[tuple[str, int, str]]:
    out = set()
    for worker in range(WORKERS):
        space = SPACES[worker % len(SPACES)]
        for seq in range(worker * ROWS_PER_WORKER,
                         (worker + 1) * ROWS_PER_WORKER):
            out.add((space, seq, payload(space, worker, seq)))
    return out


def rowset_digest(rows) -> str:
    return hashlib.sha256(
        json.dumps(sorted(rows)).encode()).hexdigest()


def pg_url(raw: str) -> str:
    """Fail closed: only a PostgreSQL URL may run this drill."""
    if raw.startswith("postgresql+psycopg://"):
        return "postgresql://" + raw[len("postgresql+psycopg://"):]
    if raw.startswith(("postgresql://", "postgres://")):
        return raw
    raise SystemExit(
        "PG drill refuses non-PostgreSQL DATABASE_URL "
        f"(scheme={raw.split(':', 1)[0]!r}); SQLite evidence is not "
        "PG evidence")


def _writer(url: str, worker: int, barrier, queue) -> None:
    import psycopg

    space = SPACES[worker % len(SPACES)]
    result = {"worker": worker, "written": 0, "fk_rejected": 0,
              "race_won": 0, "errors": []}
    try:
        with psycopg.connect(url) as conn:
            barrier.wait(timeout=60)
            seqs = list(range(worker * ROWS_PER_WORKER,
                              (worker + 1) * ROWS_PER_WORKER))
            for start in range(0, len(seqs), BATCH):
                with conn.cursor() as cur:
                    for seq in seqs[start:start + BATCH]:
                        cur.execute(
                            "INSERT INTO pg_drill_items"
                            "(id, space_id, seq, payload)"
                            " VALUES (%s, %s, %s, %s)",
                            (f"{space}-{seq}", space, seq,
                             payload(space, worker, seq)))
                        result["written"] += 1
                conn.commit()
            # FK under load: orphan space must be rejected, no row kept.
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO pg_drill_items"
                        "(id, space_id, seq, payload)"
                        " VALUES (%s, 'ghost-space', %s, 'x')",
                        (f"ghost-{worker}", worker))
                conn.commit()
            except psycopg.errors.ForeignKeyViolation:
                conn.rollback()
                result["fk_rejected"] = 1
            # Same-key race across all workers: exactly one winner.
            # No arbiter index: PG ON CONFLICT (space_id, seq) only
            # arbitrates that index, so the loser's identical PK
            # still raised UniqueViolation (run 53246757693). Bare
            # DO NOTHING covers every unique constraint, matching
            # the SQLite face's one-winner semantics.
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO pg_drill_items"
                    "(id, space_id, seq, payload)"
                    " VALUES ('race-row', %s, -1, 'race')"
                    " ON CONFLICT DO NOTHING",
                    (SPACES[0],))
                result["race_won"] = cur.rowcount
            conn.commit()
    except BaseException as exc:  # noqa: BLE001 - reported, asserted parent
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    queue.put(result)


def main() -> int:
    # Fail closed on the URL before touching the driver, so a wrong
    # engine is refused even where psycopg is not installed.
    url = pg_url(os.environ.get("DATABASE_URL", ""))
    import psycopg
    with psycopg.connect(url) as conn:
        server = conn.execute("SHOW server_version").fetchone()[0]
        conn.execute(SCHEMA)
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO pg_drill_spaces(id) VALUES (%s)",
                            [(s,) for s in SPACES])
        conn.commit()

    ctx = mp.get_context("fork")
    barrier = ctx.Barrier(WORKERS)
    queue = ctx.Queue()
    procs = [ctx.Process(target=_writer, args=(url, w, barrier, queue))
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

    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT space_id, seq, payload FROM pg_drill_items"
            " WHERE seq >= 0").fetchall()
        assert len(rows) == WORKERS * ROWS_PER_WORKER, len(rows)
        assert set(rows) == expected_rows(), "hash-set mismatch"
        per_space = dict(conn.execute(
            "SELECT space_id, COUNT(*) FROM pg_drill_items"
            " WHERE seq >= 0 GROUP BY space_id").fetchall())
        assert per_space == {
            s: WORKERS * ROWS_PER_WORKER // len(SPACES) for s in SPACES}
        assert conn.execute(
            "SELECT COUNT(*) FROM pg_drill_items"
            " WHERE space_id = 'ghost-space'").fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM pg_drill_items WHERE seq = -1"
        ).fetchone()[0] == 1
        # Space isolation: guarded cross-space update touches nothing.
        victim = conn.execute(
            "SELECT id, space_id, payload FROM pg_drill_items"
            " WHERE seq = 0").fetchone()
        cur = conn.execute(
            "UPDATE pg_drill_items SET payload = 'tampered'"
            " WHERE id = %s AND space_id = %s",
            (victim[0], SPACES[1] if victim[1] != SPACES[1] else SPACES[0]))
        conn.commit()
        assert cur.rowcount == 0
        assert conn.execute(
            "SELECT payload FROM pg_drill_items WHERE id = %s",
            (victim[0],)).fetchone()[0] == victim[2]
        digest = rowset_digest(rows)
        # Leave the service schema exactly as found (alembic tables
        # only); drill tables are proof scaffolding, not product data.
        conn.execute("DROP TABLE pg_drill_items")
        conn.execute("DROP TABLE pg_drill_spaces")
        conn.commit()

    print("PG_DRILL_EVIDENCE " + json.dumps({
        "engine": f"postgresql {server}",
        "workers": WORKERS, "rows_per_worker": ROWS_PER_WORKER,
        "rows": len(rows), "per_space": per_space,
        "fk_rejected": sum(r["fk_rejected"] for r in results),
        "race_winners": sum(r["race_won"] for r in results),
        "hash_set_equal": True,
        "rowset_sha256": digest,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
