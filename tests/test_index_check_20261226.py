"""Index-check 2026-12-26 guards: artifact index + full-text index shapes."""
from __future__ import annotations

import json
import os
import sqlite3

import pytest

from src.artifacts.index import ArtifactIndex, rewrite_workspace_paths
from src.common.fulltext_search import ScopedFullTextIndex, fingerprint_of
from src.common.index_value import meta_extra_or_empty, validated_index_docs


def _index(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "a.txt").write_text("hello world", encoding="utf-8")
    return ArtifactIndex(str(tmp_path / "i.db")), str(ws)


def test_record_write_shapes_refused(tmp_path):
    idx, ws = _index(tmp_path)
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", execution_id=["x"])
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", journal_seq="abc")
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", journal_seq=True)
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", journal_seq=10**30)
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", task_name="x\n" * 5000)
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", source=["s"])
    rec = idx.record(workspace=ws, path="a.txt", execution_id="e1",
                     journal_seq=7, task_name="write a", source="kernel")
    assert rec.journal_seq == 7 and rec.source == "kernel"


def test_legacy_bad_rows_do_not_poison_reads_or_writes(tmp_path):
    idx, ws = _index(tmp_path)
    idx.record(workspace=ws, path="a.txt", execution_id="e1")
    conn = sqlite3.connect(str(tmp_path / "i.db"))
    conn.execute(
        "INSERT INTO artifact_writes VALUES ('bad1',?,?,?,'notint','zz',"
        "'big',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'garbage','direct','now')",
        (ws, "a.txt", os.path.join(ws, "a.txt")))
    conn.execute(
        "INSERT INTO artifact_writes VALUES ('bad2',?,?,?,99,NULL,NULL,"
        "NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'direct','now')",
        (ws, "../escape.txt", "/etc/passwd"))
    conn.commit()
    conn.close()
    history = idx.history_for_file("a.txt", workspace=ws)
    assert [r.execution_id for r in history] == ["e1"]
    # next write still works, version continues from valid rows
    rec = idx.record(workspace=ws, path="a.txt", execution_id="e2")
    assert rec.version == 2
    # verify never reads outside the workspace
    verification = idx.verify("bad2")
    assert verification.status == "unverifiable"
    assert verification.exists is False
    assert verification.actual_sha256 is None


def test_rewrite_never_escapes_workspace(tmp_path):
    idx, ws = _index(tmp_path)
    idx.record(workspace=ws, path="a.txt", execution_id="e1")
    conn = sqlite3.connect(str(tmp_path / "i.db"))
    conn.execute(
        "INSERT INTO artifact_writes VALUES ('bad2',?,?,?,99,NULL,NULL,"
        "NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'direct','now')",
        (ws, "../escape.txt", "/etc/passwd"))
    conn.commit()
    conn.close()
    rewritten = rewrite_workspace_paths(
        root=ws, db_path=str(tmp_path / "i.db"))
    assert rewritten == 1
    conn = sqlite3.connect(str(tmp_path / "i.db"))
    row = conn.execute(
        "SELECT abs_path FROM artifact_writes WHERE artifact_id='bad2'"
    ).fetchone()
    conn.close()
    assert row[0] == "/etc/passwd"  # untouched, not rewritten outside


def test_read_query_shapes_and_goal_file(tmp_path):
    idx, ws = _index(tmp_path)
    idx.record(workspace=ws, path="a.txt", execution_id="e1")
    assert idx.artifacts_for_execution(["e1"]) == []
    assert idx.artifacts_for_task(["t"]) == []
    with pytest.raises(KeyError):
        idx.verify(["x"])
    goal = tmp_path / "g.json"
    goal.write_text(json.dumps({
        "g1": {"artifacts": ["a.txt"], "correlation_id": ["x"]},
        "g2": {"artifacts": ["a.txt"]},
        "g3": {"artifacts": "a.txt"},
    }), encoding="utf-8")
    result = idx.index_goal_file(str(goal), workspace_root=ws)
    assert result["indexed"] == 1
    assert result["skipped"] == 1


def test_fulltext_scope_fingerprint_meta_shapes(tmp_path):
    with pytest.raises(ValueError):
        ScopedFullTextIndex(tmp_path / "ft", ["alice"])
    with pytest.raises(ValueError):
        ScopedFullTextIndex(tmp_path / "ft", None)
    legacy = ScopedFullTextIndex(tmp_path / "ft", "")
    assert legacy.directory != ScopedFullTextIndex(
        tmp_path / "ft", "alice").directory
    assert fingerprint_of(["a|b", "c"]) != fingerprint_of(["a", "b|c"])
    with pytest.raises(ValueError):
        fingerprint_of("abc")
    with pytest.raises(ValueError):
        fingerprint_of([["x"]])
    cleaned = meta_extra_or_empty({
        "fingerprint": "spoof", "scope_id": "other", "schema": 99,
        "documents": 999, "watermark_seq": 5, "bad key": 1,
        "nested": {"x": 1},
    })
    assert cleaned == {"watermark_seq": 5}
    assert meta_extra_or_empty(
        {"documents": 3}, allow_documents=True) == {"documents": 3}


def test_fulltext_doc_shapes_judged_before_engine(tmp_path):
    docs = validated_index_docs([
        {"doc_id": "d1", "body": "hello"},
        {"doc_id": "d1", "body": "hello again"},
        {"doc_id": "d2", "group_id": "g", "title": None, "body": "x"},
    ])
    assert [d["doc_id"] for d in docs] == ["d1", "d2"]
    assert docs[0]["group_id"] == "d1"
    with pytest.raises(ValueError):
        validated_index_docs("abc")
    with pytest.raises(ValueError):
        validated_index_docs([{"doc_id": ["x"], "body": "hello"}])
    with pytest.raises(ValueError):
        validated_index_docs([{"doc_id": "d", "body": ["hello"]}])
    index = ScopedFullTextIndex(tmp_path / "ft", "space1")
    with pytest.raises(ValueError):
        index.rebuild([{"doc_id": ["x"], "body": "hi"}], "fp")
    with pytest.raises(ValueError):
        index.search("hello", limit="abc")
    with pytest.raises(ValueError):
        index.upsert_group(["g"], [], "fp")
