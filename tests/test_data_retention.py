"""R5-24a 四类自动清理测试：配置与实现一致性（过期清零、有效零误删）。

测试只在 tmp_path 里建最小口径的库（与真实 Store 的表/列名一致），
绝不碰仓库 data/；缺文件即跳过、不建空库也在此核对。
"""

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.data_retention import (
    DEFAULT_MAX_DELETE,
    DEFAULT_RETENTION_DAYS,
    prune_all,
    prune_briefs,
    prune_conversations,
    prune_knowledge_enterprise,
    prune_knowledge_vectors,
    prune_workflows,
    retention_settings,
)

NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
OLD_EPOCH = (NOW - timedelta(days=400)).timestamp()
NEW_EPOCH = (NOW - timedelta(days=10)).timestamp()
OLD_TEXT = (NOW - timedelta(days=400)).strftime("%Y-%m-%d %H:%M:%S")
NEW_TEXT = (NOW - timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S")
OLD_DATE = (NOW.date() - timedelta(days=400)).isoformat()
NEW_DATE = (NOW.date() - timedelta(days=10)).isoformat()
DAYS_365 = {
    "enabled": True,
    "conversation_days": 365,
    "knowledge_days": 365,
    "workflow_days": 365,
    "brief_days": 365,
    "max_delete": DEFAULT_MAX_DELETE,
}


def _make_fts(conn, name, columns):
    """FTS5 可用时建虚拟表，否则退化为同名普通表（清理只做行删）。"""
    try:
        conn.execute(f"CREATE VIRTUAL TABLE {name} USING fts5({columns})")
    except sqlite3.OperationalError:
        conn.execute(f"CREATE TABLE {name} (rowid INTEGER PRIMARY KEY, {columns})")


def _conversation_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE conversation_turns (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            principal_id TEXT NOT NULL,
            turn INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at REAL NOT NULL
        );
        CREATE TABLE conversation_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE conversation_summaries (
            principal_id TEXT PRIMARY KEY, summary TEXT NOT NULL DEFAULT '',
            last_seq INTEGER NOT NULL DEFAULT 0, updated_at REAL NOT NULL DEFAULT 0);
        CREATE TABLE conversation_session_titles (
            principal_id TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL DEFAULT 0);
        """
    )
    _make_fts(conn, "conversation_fts", "body")
    # seq 1: 老轮次（过期）；seq 2: 新轮次（保留）；seq 3: 老轮次，主体只剩它。
    conn.execute(
        "INSERT INTO conversation_turns (seq, principal_id, turn, role, content, created_at)"
        " VALUES (1, 'p-old-new', 1, 'user', 'old', ?)",
        (OLD_EPOCH,),
    )
    conn.execute(
        "INSERT INTO conversation_turns (seq, principal_id, turn, role, content, created_at)"
        " VALUES (2, 'p-old-new', 1, 'bot', 'new', ?)",
        (NEW_EPOCH,),
    )
    conn.execute(
        "INSERT INTO conversation_turns (seq, principal_id, turn, role, content, created_at)"
        " VALUES (3, 'p-only-old', 1, 'user', 'only old', ?)",
        (OLD_EPOCH,),
    )
    for seq, body in ((1, "old"), (2, "new"), (3, "only old")):
        conn.execute("INSERT INTO conversation_fts (rowid, body) VALUES (?, ?)", (seq, body))
    conn.execute(
        "INSERT INTO conversation_summaries VALUES ('p-old-new', 's', 2, ?)", (NEW_EPOCH,)
    )
    conn.execute(
        "INSERT INTO conversation_summaries VALUES ('p-only-old', 's', 3, ?)", (OLD_EPOCH,)
    )
    conn.execute(
        "INSERT INTO conversation_session_titles VALUES ('p-old-new', 't', ?)", (NEW_EPOCH,)
    )
    conn.execute(
        "INSERT INTO conversation_session_titles VALUES ('p-only-old', 't', ?)", (OLD_EPOCH,)
    )
    conn.commit()
    conn.close()


def _vectors_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE knowledge_vectors (
            doc_id TEXT PRIMARY KEY, embedding TEXT NOT NULL,
            metadata TEXT NOT NULL DEFAULT '{}', updated_at TEXT NOT NULL);
        CREATE TABLE knowledge_document_hashes (
            content_hash TEXT PRIMARY KEY, document_id TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT '');
        CREATE TABLE knowledge_index_meta (
            key TEXT PRIMARY KEY, value TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT '');
        """
    )
    _make_fts(
        conn,
        "knowledge_fts",
        "chunk_id UNINDEXED, document_id UNINDEXED, tokens",
    )
    # doc-old#1 过期；doc-new#1 保留；doc-gone 只剩哈希行（孤儿）。
    conn.execute(
        "INSERT INTO knowledge_vectors VALUES ('doc-old#1', '[]', '{}', ?)", (OLD_TEXT,)
    )
    conn.execute(
        "INSERT INTO knowledge_vectors VALUES ('doc-new#1', '[]', '{}', ?)", (NEW_TEXT,)
    )
    conn.execute(
        "INSERT INTO knowledge_fts (chunk_id, document_id, tokens) VALUES ('doc-old#1', 'doc-old', 'x')"
    )
    conn.execute(
        "INSERT INTO knowledge_fts (chunk_id, document_id, tokens) VALUES ('doc-new#1', 'doc-new', 'y')"
    )
    conn.execute(
        "INSERT INTO knowledge_document_hashes VALUES ('h1', 'doc-old', ?)", (OLD_TEXT,)
    )
    conn.execute(
        "INSERT INTO knowledge_document_hashes VALUES ('h2', 'doc-new', ?)", (NEW_TEXT,)
    )
    conn.execute(
        "INSERT INTO knowledge_document_hashes VALUES ('h3', 'doc-gone', ?)", (OLD_TEXT,)
    )
    conn.commit()
    conn.close()


def _enterprise_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE kb_documents (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, project_id TEXT NOT NULL DEFAULT '',
            category_id TEXT, doc_key TEXT NOT NULL, title TEXT NOT NULL,
            current_version INTEGER NOT NULL DEFAULT 0,
            source_type TEXT NOT NULL DEFAULT 'upload', source_ref TEXT NOT NULL DEFAULT '',
            origin_filename TEXT NOT NULL DEFAULT '', mime TEXT NOT NULL DEFAULT '',
            visibility TEXT NOT NULL DEFAULT 'team', tags TEXT NOT NULL DEFAULT '[]',
            description TEXT NOT NULL DEFAULT '', expires_at TEXT,
            expiry_notice_days INTEGER NOT NULL DEFAULT 30,
            status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL, deleted_at TEXT,
            UNIQUE(owner, doc_key));
        CREATE TABLE kb_document_versions (
            id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version INTEGER NOT NULL,
            content_hash TEXT NOT NULL, extracted_text TEXT NOT NULL,
            chunk_count INTEGER NOT NULL DEFAULT 0, file_path TEXT NOT NULL DEFAULT '',
            origin_filename TEXT NOT NULL DEFAULT '', mime TEXT NOT NULL DEFAULT '',
            size_bytes INTEGER NOT NULL DEFAULT 0, text_source TEXT NOT NULL DEFAULT 'extracted',
            note TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL, created_at TEXT NOT NULL,
            UNIQUE(document_id, version));
        CREATE TABLE kb_chunks (
            id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL, text TEXT NOT NULL,
            heading_path TEXT NOT NULL DEFAULT '', page INTEGER,
            UNIQUE(document_id, version, chunk_index));
        """
    )
    # d-active: 活跃老文档——绝不删；d-deleted-old: 已软删过期——硬删；
    # d-deleted-new: 已软删但未过期——保留。
    for doc_id, status, deleted_at in (
        ("d-active", "active", None),
        ("d-deleted-old", "deleted", OLD_TEXT),
        ("d-deleted-new", "deleted", NEW_TEXT),
    ):
        conn.execute(
            "INSERT INTO kb_documents (id, owner, doc_key, title, status, created_at, updated_at, deleted_at)"
            " VALUES (?, 'o', ?, ?, ?, ?, ?, ?)",
            (doc_id, doc_id, doc_id, status, OLD_TEXT, NEW_TEXT, deleted_at),
        )
        conn.execute(
            "INSERT INTO kb_document_versions (id, document_id, version, content_hash, extracted_text, created_by, created_at)"
            " VALUES (?, ?, 1, 'h', 't', 'o', ?)",
            (doc_id + "-v1", doc_id, OLD_TEXT),
        )
        conn.execute(
            "INSERT INTO kb_chunks (id, document_id, version, chunk_index, text)"
            " VALUES (?, ?, 1, 0, 't')",
            (doc_id + "-c1", doc_id),
        )
    conn.commit()
    conn.close()


def _workflows_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE workflow_defs (def_id TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '');
        CREATE TABLE workflow_runs (
            run_id TEXT PRIMARY KEY, def_id TEXT NOT NULL, def_version INTEGER NOT NULL DEFAULT 1,
            definition_json TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL, trigger_type TEXT NOT NULL DEFAULT 'manual',
            trigger_payload_json TEXT NOT NULL DEFAULT '{}', inputs_json TEXT NOT NULL DEFAULT '{}',
            variables_json TEXT NOT NULL DEFAULT '{}', owner_account_id TEXT NOT NULL DEFAULT '',
            submitted_by TEXT NOT NULL DEFAULT '', current_node_id TEXT,
            outcome TEXT NOT NULL DEFAULT '', error TEXT, error_code TEXT,
            created_at REAL NOT NULL, started_at REAL, finished_at REAL, updated_at REAL NOT NULL);
        CREATE TABLE workflow_steps (
            step_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, node_id TEXT NOT NULL,
            node_type TEXT NOT NULL, name TEXT NOT NULL DEFAULT '', seq INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 1,
            inputs_json TEXT NOT NULL DEFAULT '{}', outputs_json TEXT NOT NULL DEFAULT '{}',
            error TEXT, error_code TEXT, duration_ms REAL, started_at REAL, finished_at REAL,
            updated_at REAL NOT NULL, UNIQUE(run_id, node_id));
        CREATE TABLE workflow_approvals (
            approval_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, step_id TEXT NOT NULL,
            node_id TEXT NOT NULL, def_id TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
            operation TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
            approvers_json TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'pending',
            submitted_by TEXT NOT NULL DEFAULT '', owner_account_id TEXT NOT NULL DEFAULT '',
            decided_by TEXT NOT NULL DEFAULT '', comment TEXT NOT NULL DEFAULT '',
            created_at REAL NOT NULL, expires_at REAL, decided_at REAL,
            updated_at REAL NOT NULL, kind TEXT NOT NULL DEFAULT 'workflow',
            proposer TEXT NOT NULL DEFAULT '', impact TEXT NOT NULL DEFAULT '',
            consequence TEXT NOT NULL DEFAULT '', targets_json TEXT NOT NULL DEFAULT '[]',
            action_text TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'user_said',
            ref_id TEXT NOT NULL DEFAULT '');
        """
    )
    conn.execute("INSERT INTO workflow_defs VALUES ('d1', 'def')")
    for run_id, created in (("r-old", OLD_EPOCH), ("r-new", NEW_EPOCH)):
        conn.execute(
            "INSERT INTO workflow_runs (run_id, def_id, definition_json, status, created_at, updated_at)"
            " VALUES (?, 'd1', '{}', 'done', ?, ?)",
            (run_id, created, created),
        )
        conn.execute(
            "INSERT INTO workflow_steps (step_id, run_id, node_id, node_type, status, updated_at)"
            " VALUES (?, ?, 'n1', 't', 'done', ?)",
            (run_id + "-s1", run_id, created),
        )
        conn.execute(
            "INSERT INTO workflow_approvals (approval_id, run_id, step_id, node_id, def_id, created_at, updated_at)"
            " VALUES (?, ?, 's1', 'n1', 'd1', ?, ?)",
            (run_id + "-a1", run_id, created, created),
        )
    conn.commit()
    conn.close()


def _briefs_dir(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{OLD_DATE}.md").write_text("old brief", encoding="utf-8")
    (root / f"{NEW_DATE}.md").write_text("new brief", encoding="utf-8")
    (root / "not-a-date.md").write_text("unparseable name stays", encoding="utf-8")
    runs = [
        {"date": OLD_DATE, "status": "ok"},
        {"date": NEW_DATE, "status": "ok"},
        {"status": "no-date-kept"},
        "not json at all",
    ]
    (root / "runs.jsonl").write_text(
        "".join(
            (json.dumps(r, ensure_ascii=False) if not isinstance(r, str) else r) + "\n"
            for r in runs
        ),
        encoding="utf-8",
    )
    return root


def _count(conn, sql, params=()):
    return conn.execute(sql, params).fetchone()[0]


# ------------------------------------------------------------------ #
# 配置
# ------------------------------------------------------------------ #
def test_settings_defaults(monkeypatch):
    for var in (
        "JARVIS_RETENTION_ENABLED",
        "JARVIS_RETENTION_CONVERSATION_DAYS",
        "JARVIS_RETENTION_KNOWLEDGE_DAYS",
        "JARVIS_RETENTION_WORKFLOW_DAYS",
        "JARVIS_RETENTION_BRIEF_DAYS",
        "JARVIS_RETENTION_MAX_DELETE",
    ):
        monkeypatch.delenv(var, raising=False)
    cfg = retention_settings()
    assert cfg["enabled"] is True
    assert cfg["conversation_days"] == cfg["knowledge_days"] == 365
    assert cfg["workflow_days"] == cfg["brief_days"] == 365
    assert cfg["max_delete"] == DEFAULT_MAX_DELETE == 10_000
    assert DEFAULT_RETENTION_DAYS == 365


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("JARVIS_RETENTION_ENABLED", "0")
    monkeypatch.setenv("JARVIS_RETENTION_CONVERSATION_DAYS", "30")
    monkeypatch.setenv("JARVIS_RETENTION_KNOWLEDGE_DAYS", "90")
    monkeypatch.setenv("JARVIS_RETENTION_WORKFLOW_DAYS", "7")
    monkeypatch.setenv("JARVIS_RETENTION_BRIEF_DAYS", "180")
    monkeypatch.setenv("JARVIS_RETENTION_MAX_DELETE", "5")
    cfg = retention_settings()
    assert cfg == {
        "enabled": False,
        "conversation_days": 30,
        "knowledge_days": 90,
        "workflow_days": 7,
        "brief_days": 180,
        "max_delete": 5,
    }


def test_settings_invalid_days_rejected(monkeypatch):
    monkeypatch.setenv("JARVIS_RETENTION_CONVERSATION_DAYS", "0")
    with pytest.raises(ValueError):
        retention_settings()
    monkeypatch.setenv("JARVIS_RETENTION_CONVERSATION_DAYS", "abc")
    with pytest.raises(ValueError):
        retention_settings()


# ------------------------------------------------------------------ #
# 对话
# ------------------------------------------------------------------ #
def test_prune_conversations(tmp_path):
    db = tmp_path / "conversation_store.db"
    _conversation_db(db)
    res = prune_conversations(db, (NOW - timedelta(days=365)).timestamp())
    assert res["turns"] == 2 and res["fts"] == 2
    assert res["summaries"] == 1 and res["titles"] == 1
    conn = sqlite3.connect(str(db))
    assert _count(conn, "SELECT COUNT(*) FROM conversation_turns") == 1
    assert _count(conn, "SELECT COUNT(*) FROM conversation_fts") == 1
    assert _count(conn, "SELECT COUNT(*) FROM conversation_turns WHERE created_at >= ?", ((NOW - timedelta(days=365)).timestamp(),)) == 1
    # p-only-old 的摘要/标题随最后一轮同清；p-old-new 仍有轮次，摘要/标题保留。
    assert _count(conn, "SELECT COUNT(*) FROM conversation_summaries WHERE principal_id='p-only-old'") == 0
    assert _count(conn, "SELECT COUNT(*) FROM conversation_summaries WHERE principal_id='p-old-new'") == 1
    assert _count(conn, "SELECT COUNT(*) FROM conversation_session_titles WHERE principal_id='p-old-new'") == 1
    conn.close()


def test_prune_conversations_missing_file_skips_without_creating(tmp_path):
    db = tmp_path / "conversation_store.db"
    res = prune_conversations(db, NOW.timestamp())
    assert res["skipped"] is True and res["turns"] == 0
    assert not db.exists()


def test_prune_conversations_max_delete_caps(tmp_path):
    db = tmp_path / "conversation_store.db"
    _conversation_db(db)
    res = prune_conversations(db, (NOW - timedelta(days=365)).timestamp(), max_delete=1)
    assert res["turns"] == 1 and res["fts"] == 1
    conn = sqlite3.connect(str(db))
    assert _count(conn, "SELECT COUNT(*) FROM conversation_turns") == 2
    conn.close()


# ------------------------------------------------------------------ #
# 知识
# ------------------------------------------------------------------ #
def test_prune_knowledge_vectors(tmp_path):
    db = tmp_path / "knowledge_vectors.sqlite3"
    _vectors_db(db)
    res = prune_knowledge_vectors(db, (NOW - timedelta(days=365)).strftime("%Y-%m-%d %H:%M:%S"))
    assert res["chunks"] == 1 and res["fts"] == 1
    # 孤儿哈希（doc-gone）与已删文档哈希（doc-old）同清；有效文档哈希保留。
    assert res["hashes"] == 2
    conn = sqlite3.connect(str(db))
    assert _count(conn, "SELECT COUNT(*) FROM knowledge_vectors") == 1
    assert _count(conn, "SELECT COUNT(*) FROM knowledge_fts") == 1
    assert _count(conn, "SELECT COUNT(*) FROM knowledge_document_hashes") == 1
    assert _count(conn, "SELECT COUNT(*) FROM knowledge_document_hashes WHERE document_id='doc-new'") == 1
    conn.close()


def test_prune_knowledge_enterprise_never_deletes_active(tmp_path):
    db = tmp_path / "knowledge_enterprise.sqlite3"
    _enterprise_db(db)
    res = prune_knowledge_enterprise(db, (NOW - timedelta(days=365)).strftime("%Y-%m-%d %H:%M:%S"))
    assert res["documents"] == 1 and res["versions"] == 1 and res["chunks"] == 1
    conn = sqlite3.connect(str(db))
    assert _count(conn, "SELECT COUNT(*) FROM kb_documents") == 2
    # 活跃老文档与未过期软删文档都在。
    assert _count(conn, "SELECT COUNT(*) FROM kb_documents WHERE id='d-active'") == 1
    assert _count(conn, "SELECT COUNT(*) FROM kb_documents WHERE id='d-deleted-new'") == 1
    assert _count(conn, "SELECT COUNT(*) FROM kb_chunks WHERE document_id='d-deleted-old'") == 0
    assert _count(conn, "SELECT COUNT(*) FROM kb_chunks WHERE document_id='d-active'") == 1
    conn.close()


# ------------------------------------------------------------------ #
# 工作流
# ------------------------------------------------------------------ #
def test_prune_workflows(tmp_path):
    db = tmp_path / "jarvis_workflows.db"
    _workflows_db(db)
    res = prune_workflows(db, (NOW - timedelta(days=365)).timestamp())
    assert res == {"skipped": False, "runs": 1, "steps": 1, "approvals": 1}
    conn = sqlite3.connect(str(db))
    assert _count(conn, "SELECT COUNT(*) FROM workflow_runs") == 1
    assert _count(conn, "SELECT COUNT(*) FROM workflow_steps") == 1
    assert _count(conn, "SELECT COUNT(*) FROM workflow_approvals") == 1
    # 定义不动。
    assert _count(conn, "SELECT COUNT(*) FROM workflow_defs") == 1
    conn.close()


# ------------------------------------------------------------------ #
# 简报
# ------------------------------------------------------------------ #
def test_prune_briefs(tmp_path):
    root = _briefs_dir(tmp_path / "morning_briefs")
    cutoff = (NOW.date() - timedelta(days=365)).isoformat()
    res = prune_briefs(root, cutoff)
    assert res == {"skipped": False, "briefs": 1, "runs": 1}
    assert not (root / f"{OLD_DATE}.md").exists()
    assert (root / f"{NEW_DATE}.md").exists()
    assert (root / "not-a-date.md").exists()
    kept = (root / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(kept) == 3
    assert all(OLD_DATE not in line for line in kept)
    assert any("no-date-kept" in line for line in kept)
    assert any(line == "not json at all" for line in kept)


def test_prune_briefs_missing_dir_skips(tmp_path):
    res = prune_briefs(tmp_path / "morning_briefs", "2025-12-01")
    assert res["skipped"] is True and res["briefs"] == 0 and res["runs"] == 0
    assert not (tmp_path / "morning_briefs").exists()


# ------------------------------------------------------------------ #
# 总入口
# ------------------------------------------------------------------ #
def test_prune_all_end_to_end(tmp_path):
    _conversation_db(tmp_path / "conversation_store.db")
    _vectors_db(tmp_path / "knowledge_vectors.sqlite3")
    _enterprise_db(tmp_path / "knowledge_enterprise.sqlite3")
    _workflows_db(tmp_path / "jarvis_workflows.db")
    _briefs_dir(tmp_path / "morning_briefs")
    res = prune_all(tmp_path, settings=dict(DAYS_365), now=NOW)
    assert res["enabled"] is True
    assert res["conversation"]["turns"] == 2
    assert res["knowledge"]["chunks"] == 1
    assert res["knowledge"]["enterprise_documents"] == 1
    assert res["workflow"]["runs"] == 1
    assert res["brief"] == {"skipped": False, "briefs": 1, "runs": 1}
    # 缺失的类跳过且不建文件：删掉企业库再跑一次。
    (tmp_path / "knowledge_enterprise.sqlite3").unlink()
    res2 = prune_all(tmp_path, settings=dict(DAYS_365), now=NOW)
    assert res2["knowledge"]["enterprise_documents"] == 0
    assert not (tmp_path / "knowledge_enterprise.sqlite3").exists()
