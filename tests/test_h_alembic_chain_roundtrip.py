"""H Alembic chain integrity + downgrade round-trip regression
(database-cda483b464cb).

Two properties, proven on the real chain (001..head), not a fixture copy:

1. Chain integrity: revision ids unique, exactly one head and one base,
   the down_revision links form one linear chain covering every file,
   no branch_labels/depends_on forks, filename prefix == revision id.
   Static AST parse, so this runs even without the [migrations] extra.

2. Downgrade round-trip loses no rows: upgrade head on a throw-away
   SQLite file, seed deterministic rows in tables spanning the chain
   (goals/tasks from 001, memory_entries/conversation_turns/audit_events
   from the 006 runtime baseline, late columns from 007/009/011), then
   downgrade to 006 and upgrade back to head. Row counts and the sha256
   over the pre-007 core columns must be identical at head, at 006 and
   back at head. Columns added after 006 are dropped by downgrade by
   design and return with their server defaults -- that is asserted
   explicitly, never silently counted as preserved.
   A second empty-DB leg downgrades all the way to base and back,
   asserting the table set at head is reproduced exactly.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
VERSIONS = REPO / "alembic" / "versions"
BASELINE_REV = "006"  # runtime-state baseline; 007+ only add columns/indexes
ROWS = 30


def _chain() -> dict[str, dict]:
    chain = {}
    for path in sorted(VERSIONS.glob("[0-9]*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        fields = {}
        for node in tree.body:
            if isinstance(node, ast.AnnAssign) and isinstance(
                    node.target, ast.Name) and node.value is not None:
                fields[node.target.id] = ast.literal_eval(node.value)
        rev = fields["revision"]
        assert path.name.startswith(f"{rev}_"), (
            f"{path.name}: filename prefix != revision {rev!r}")
        assert rev not in chain, f"duplicate revision id {rev!r}"
        assert fields.get("branch_labels") is None, f"{rev}: branch fork"
        assert fields.get("depends_on") is None, f"{rev}: depends_on fork"
        chain[rev] = {"down": fields.get("down_revision"), "file": path.name}
    return chain


def test_chain_is_single_head_linear_and_complete():
    chain = _chain()
    assert len(chain) >= 11
    downs = [v["down"] for v in chain.values() if v["down"] is not None]
    bases = [r for r, v in chain.items() if v["down"] is None]
    heads = [r for r in chain if r not in downs]
    assert len(bases) == 1, f"bases={bases}"
    assert len(heads) == 1, f"heads={heads} (migration fork)"
    assert len(downs) == len(set(downs)), "two revisions share a parent"
    # Walk head -> base: must visit every revision exactly once.
    seen, cur = [], heads[0]
    while cur is not None:
        assert cur in chain, f"dangling down_revision {cur!r}"
        seen.append(cur)
        cur = chain[cur]["down"]
    assert len(seen) == len(chain), f"walked {seen}, chain {sorted(chain)}"
    assert BASELINE_REV in chain


def _alembic_available() -> bool:
    try:
        return importlib.util.find_spec("alembic.command") is not None
    except Exception:
        return False


requires_alembic = pytest.mark.skipif(
    not _alembic_available(),
    reason="alembic 未安装：装 [migrations] extra 后真跑；"
           "repo 根 alembic/ 命名空间包不算已装",
)

# Core (<=006) columns per seeded table: the hash surface that must
# survive downgrade to 006 and back unchanged.
CORE = {
    "goals": ["id", "description", "priority", "status", "metadata",
              "created_at", "updated_at"],
    "tasks": ["id", "goal_id", "description", "task_type", "depends_on",
              "status", "priority", "metadata", "created_at"],
    "memory_entries": ["key_hash", "entry_id", "key", "value", "tier",
                       "scope", "created_at", "correlation_id",
                       "access_count"],
    "conversation_turns": ["seq", "principal_id", "turn", "role",
                           "content", "created_at"],
    "audit_events": ["event_id", "event_type", "principal_id", "scope",
                     "timestamp", "correlation_id", "outcome", "details",
                     "event_hash", "seq"],
}
LATE_COLUMNS = {  # added after 006, dropped by downgrade by design
    "tasks": {"due_date"},
    "memory_entries": {"space_id", "legacy_registered_at"},
    "conversation_turns": {"client_request_id", "owner_principal",
                           "status", "attachments"},
    "audit_events": {"link_hash"},
}


def _config(db_path: Path):
    from alembic.config import Config

    cfg = Config(str(REPO / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO / "alembic"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")
    return cfg


def _payload(tag: str, i: int) -> str:
    return hashlib.sha256(f"{tag}:{i}".encode()).hexdigest()


def _seed(db_path: Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        for g in range(3):
            conn.execute(
                "INSERT INTO goals VALUES (?,?,?,?,?,?,?)",
                (f"goal-{g}", _payload("goal", g), "high", "active", "{}",
                 "2026-12-31 00:00:00", "2026-12-31 00:00:00"))
        for i in range(ROWS):
            conn.execute(
                "INSERT INTO tasks(id,goal_id,description,task_type,"
                "depends_on,status,priority,metadata,created_at,due_date)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (f"task-{i:03d}", f"goal-{i % 3}", _payload("task", i),
                 "drill", "[]", "pending", i, "{}",
                 "2026-12-31 00:00:00", "2027-01-15 00:00:00"))
            conn.execute(
                "INSERT INTO memory_entries(key_hash,entry_id,key,value,"
                "tier,scope,created_at,correlation_id,access_count,"
                "space_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (_payload("memkey", i), f"entry-{i}", f"key-{i}",
                 _payload("mem", i), "long", "global",
                 "2026-12-31T00:00:00", f"corr-{i}", i, "space-a"))
            conn.execute(
                "INSERT INTO conversation_turns(seq,principal_id,turn,"
                "role,content,created_at,client_request_id,"
                "owner_principal,status,attachments)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (i, "hughes", i, "user", _payload("conv", i),
                 1767225600.0 + i, f"req-{i}", "hughes", "completed",
                 "[]"))
            conn.execute(
                "INSERT INTO audit_events(event_id,event_type,"
                "principal_id,scope,timestamp,correlation_id,outcome,"
                "details,event_hash,seq,link_hash)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (f"ev-{i}", "drill", "hughes", "global",
                 1767225600.0 + i, f"corr-{i}", "ok",
                 _payload("audit", i), _payload("evhash", i), i,
                 _payload("link", i)))
        conn.commit()


def _snapshot(db_path: Path) -> dict:
    snap = {}
    with sqlite3.connect(db_path) as conn:
        for table, cols in CORE.items():
            rows = conn.execute(
                f"SELECT {','.join(cols)} FROM {table} "
                f"ORDER BY {cols[0]}").fetchall()
            digest = hashlib.sha256(json.dumps(
                rows, default=str, sort_keys=True).encode()).hexdigest()
            snap[table] = (len(rows), digest)
        snap["_version"] = conn.execute(
            "SELECT version_num FROM alembic_version").fetchone()[0]
        snap["_integrity"] = conn.execute(
            "PRAGMA integrity_check").fetchone()[0]
        snap["_fk_violations"] = len(
            conn.execute("PRAGMA foreign_key_check").fetchall())
    return snap


def _columns(db_path: Path, table: str) -> set[str]:
    with sqlite3.connect(db_path) as conn:
        return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


@requires_alembic
def test_downgrade_roundtrip_loses_no_rows(tmp_path, monkeypatch):
    from alembic import command
    from alembic.script import ScriptDirectory

    db = tmp_path / "roundtrip.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db.as_posix()}")
    cfg = _config(db)
    heads = ScriptDirectory.from_config(cfg).get_heads()
    assert len(heads) == 1, f"alembic heads={heads}"
    head = heads[0]

    command.upgrade(cfg, "head")
    _seed(db)
    at_head = _snapshot(db)
    assert at_head["_version"] == head
    assert at_head["goals"][0] == 3
    for table in ("tasks", "memory_entries", "conversation_turns",
                  "audit_events"):
        assert at_head[table][0] == ROWS, table

    command.downgrade(cfg, BASELINE_REV)
    at_base = _snapshot(db)
    assert at_base["_version"] == BASELINE_REV
    for table in CORE:  # counts + core-column hash identical at 006
        assert at_base[table] == at_head[table], (
            f"{table}: rows/hash changed on downgrade to {BASELINE_REV}")
    for table, late in LATE_COLUMNS.items():
        assert not (late & _columns(db, table)), (
            f"{table}: late columns {late} survived downgrade")

    command.upgrade(cfg, "head")
    back = _snapshot(db)
    assert back == at_head, "round-trip snapshot differs from first head"
    for table, late in LATE_COLUMNS.items():
        assert late <= _columns(db, table), f"{table}: {late} not restored"
    # Late-column values were dropped with the columns; they return as
    # server defaults, asserted so nobody reads this as data preserved.
    with sqlite3.connect(db) as conn:
        assert conn.execute(
            "SELECT count(*) FROM tasks WHERE due_date IS NOT NULL"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT count(DISTINCT space_id) FROM memory_entries"
        ).fetchone()[0] == 1  # all reset to '' default, rows intact
        assert conn.execute(
            "SELECT count(*) FROM memory_entries WHERE space_id=''"
        ).fetchone()[0] == ROWS


@requires_alembic
def test_full_downgrade_to_base_and_back_reproduces_schema(
        tmp_path, monkeypatch):
    from alembic import command

    db = tmp_path / "schema_roundtrip.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db.as_posix()}")
    cfg = _config(db)

    def tables() -> set[str]:
        with sqlite3.connect(db) as conn:
            return {r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}

    command.upgrade(cfg, "head")
    at_head = tables()
    assert len(at_head) >= 70
    command.downgrade(cfg, "base")
    leftover = tables() - {"alembic_version", "sqlite_sequence"}
    assert leftover == set(), f"tables surviving downgrade base: {leftover}"
    command.upgrade(cfg, "head")
    assert tables() == at_head
    with sqlite3.connect(db) as conn:
        assert conn.execute(
            "PRAGMA integrity_check").fetchone()[0] == "ok"
