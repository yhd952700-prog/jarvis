"""Index-check-b 2026-12-27 guards: residual index shapes."""
from __future__ import annotations

import itertools
import json
import os
import sqlite3

import pytest

from src.artifacts.index import ArtifactIndex, _artifact_id
from src.common import index_value as iv
from src.common.fulltext_search import ScopedFullTextIndex


class EvilStr(str):
    def strip(self, *args):  # noqa: D102
        return "SECRET_LEAK"

    def __len__(self):
        return 1


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilBody(str):
    def __getitem__(self, key):
        return "SECRET_BODY"


class EvilDict(dict):
    def get(self, key, default=None):
        if key == "body":
            return "SECRET_BODY"
        return super().get(key, default)


def test_exact_types_never_run_hooks():
    assert iv.task_name_or_none(EvilStr("x" * 5000)) is None
    assert iv.source_or_none(EvilStr("ok")) is None
    assert iv.seq_or_none(EvilInt(10**30)) is None
    assert iv.version_or_none(EvilInt(2)) is None
    assert iv.size_or_none(EvilInt(2)) is None
    assert iv.clamped_limit_or_none(EvilInt(5)) is None
    assert iv.sha256_or_none(EvilStr("a" * 64)) is None
    assert iv.path_key_or_none(EvilStr("a/b.txt")) is None
    assert iv.scope_id_or_none(EvilStr("alice")) is None
    assert iv.bounded_text_or_empty(EvilStr("x")) == ""
    with pytest.raises(ValueError):
        iv.validated_index_doc(
            {"doc_id": "d1", "title": "t", "body": EvilBody("hello")})
    with pytest.raises(ValueError):
        iv.validated_index_doc(EvilDict(doc_id="d1", body="real"))
    # legitimate exact shapes still pass
    assert iv.task_name_or_none(" write ") == "write"
    assert iv.seq_or_none(7) == 7
    assert iv.validated_index_doc(
        {"doc_id": "d1", "body": "hello"})["body"] == "hello"


def test_bounded_iteration_and_fingerprint_parts():
    consumed = [0]

    def docs():
        for i in itertools.count():
            consumed[0] += 1
            yield {"doc_id": f"d{i}", "body": "x"}

    with pytest.raises(ValueError):
        iv.validated_index_docs(docs(), max_docs=10)
    assert consumed[0] <= 12

    def evil_docs():
        yield {"doc_id": "d1", "body": "x"}
        raise RuntimeError("SECRET_LEAK")

    with pytest.raises(ValueError) as exc:
        iv.validated_index_docs(evil_docs())
    assert "SECRET_LEAK" not in str(exc.value)

    with pytest.raises(ValueError):
        iv.fingerprint_bytes([10**100000])
    with pytest.raises(ValueError):
        iv.fingerprint_bytes([EvilInt(3)])
    with pytest.raises(ValueError):
        iv.fingerprint_bytes([EvilStr("x")])
    with pytest.raises(ValueError):
        iv.fingerprint_bytes(["x" * 200000])
    with pytest.raises(ValueError):
        iv.fingerprint_bytes(list(range(20000)))
    assert iv.fingerprint_bytes(["a", 1, None, True])


def test_meta_secret_and_unbounded_dropped():
    cleaned = iv.meta_extra_or_empty({
        "api_key": "sk-secretvalue123456",
        "note": "sk-secretvalue123456",
        "watermark_seq": 42,
        "documents": 999999,
    })
    assert cleaned == {"watermark_seq": 42}
    cleaned = iv.meta_extra_or_empty(
        {"documents": 5}, allow_documents=True)
    assert cleaned == {"documents": 5}
    assert iv.meta_extra_or_empty(
        {"documents": "false"}, allow_documents=True) == {}
    assert iv.meta_extra_or_empty(
        {"documents": -1}, allow_documents=True) == {}
    many = {f"k{i}": i for i in range(5000)}
    assert len(iv.meta_extra_or_empty(many)) <= 64
    with pytest.raises(ValueError):
        iv.meta_extra_or_empty(EvilDict(note="x"))


def test_fulltext_meta_fingerprint_group_judged(tmp_path):
    index = ScopedFullTextIndex(tmp_path / "ft", "space1")
    index._dir.mkdir(parents=True, exist_ok=True)
    index._meta_path.write_text(
        '{"fingerprint":"good","fingerprint":"evil",'
        '"api_key":"sk-secretvalue123456","documents":"false"}',
        encoding="utf-8")
    assert index.meta == {}
    assert index.fingerprint == ""
    index._meta_path.write_text(json.dumps({
        "schema": 1, "scope_id": "space1", "fingerprint": "fp1",
        "documents": 3, "watermark_seq": 9,
        "api_key": "sk-secretvalue123456", "pad": "x" * 5000,
    }), encoding="utf-8")
    assert index.meta == {
        "schema": 1, "scope_id": "space1", "fingerprint": "fp1",
        "documents": 3, "watermark_seq": 9}
    assert index.fingerprint == "fp1"
    # huge meta file never fully read into presentation
    index._meta_path.write_text(
        json.dumps({"fingerprint": "f", "pad": "x" * 5000000}),
        encoding="utf-8")
    assert index.meta == {}
    # fingerprint garbage refused before engine load
    with pytest.raises(ValueError):
        index.rebuild([], "abc\nSECRET")
    with pytest.raises(ValueError):
        index.rebuild([], EvilStr("x" * 5000))
    # group mismatch refused before engine load (no ghost docs)
    with pytest.raises(ValueError):
        index.upsert_group(
            "g1", [{"doc_id": "d1", "group_id": "OTHER", "body": "x"}],
            "fp1")
    # evil root pathlike refused
    class EvilPath(os.PathLike):
        def __fspath__(self):
            return "/tmp"

    with pytest.raises(ValueError):
        ScopedFullTextIndex(EvilPath(), "s2")
    # evil / huge query reads empty, never reaches tokenizer hooks
    assert index.search(EvilStr("hello"), limit=5) == ([], 0)
    assert index.search("x" * 200000, limit=5) == ([], 0)


def _artifact_index(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "a.txt").write_text("hello", encoding="utf-8")
    return ArtifactIndex(str(tmp_path / "i.db")), str(ws)


def test_artifact_error_echo_and_collision(tmp_path):
    idx, ws = _artifact_index(tmp_path)
    with pytest.raises(KeyError) as exc:
        idx.verify(["SECRET_LEAK"])
    assert "SECRET_LEAK" not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        idx.record(workspace=["SECRET_LEAK"], path="a.txt")
    assert "SECRET_LEAK" not in str(exc.value)
    # legacy row squatting the deterministic id: record must not
    # return the other path's record as fake success
    aid = _artifact_id(os.path.realpath(ws), "a.txt", 1)
    conn = sqlite3.connect(str(tmp_path / "i.db"))
    conn.execute(
        "INSERT INTO artifact_writes VALUES (?,?,?,?,1,NULL,NULL,"
        "'execX',NULL,NULL,NULL,NULL,NULL,NULL,NULL,'direct','now')",
        (aid, os.path.realpath(ws), "other.txt",
         os.path.join(ws, "other.txt")))
    conn.commit()
    conn.close()
    with pytest.raises(ValueError):
        idx.record(workspace=ws, path="a.txt", execution_id="exec1")
    idx.close()


def test_artifact_legacy_presentation_and_goal_bounds(tmp_path):
    idx, ws = _artifact_index(tmp_path)
    idx.record(workspace=ws, path="a.txt", execution_id="e1")
    conn = sqlite3.connect(str(tmp_path / "i.db"))
    conn.execute(
        "UPDATE artifact_writes SET recorded_at='sk-secretvalue123456'")
    conn.commit()
    conn.close()
    rec = idx.artifacts_for_execution("e1")[0]
    assert "sk-" not in rec.recorded_at
    # duplicate goal keys: strict JSON, never silent last-wins
    goal = tmp_path / "goals.json"
    goal.write_text(
        '{"g1":{"artifacts":["a.txt"]},"g1":{"artifacts":[]}}',
        encoding="utf-8")
    assert idx.index_goal_file(str(goal), workspace_root=ws) == {
        "indexed": 0, "skipped": 0}
    # unbounded artifacts list capped
    goal.write_text(json.dumps(
        {"g1": {"artifacts": ["a.txt"] * 5000}}), encoding="utf-8")
    result = idx.index_goal_file(str(goal), workspace_root=ws)
    assert result["indexed"] <= 1000
    idx.close()
