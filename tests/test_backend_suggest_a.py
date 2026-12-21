import json
import sqlite3

import pytest

from src.common.backend_suggest_a import (
    ContentAddressedStore,
    backup_drill_status,
    generate_ts_client,
    weighted_reciprocal_rank_fusion,
)


def test_contract_client_deterministic_and_fail_closed():
    spec = {"openapi": "3.1.0", "paths": {
        "/v1/health": {"get": {"operationId": "getHealth"}},
        "/v1/tasks/{id}": {"post": {}},
    }}
    out = generate_ts_client(spec)
    assert "getHealth" in out and "API_OPERATION_COUNT = 2" in out
    assert out == generate_ts_client(spec)
    with pytest.raises(Exception):
        generate_ts_client({"openapi": "2.0", "paths": {}})


def test_backup_drill_status_counts_only(tmp_path):
    (tmp_path / "backups").mkdir()
    (tmp_path / "backups" / "a.zip").write_bytes(b"x")
    conn = sqlite3.connect(tmp_path / "x.db")
    conn.execute("CREATE TABLE t (a INTEGER)")
    conn.commit(); conn.close()
    (tmp_path / "backup-drill-evidence.json").write_text(
        json.dumps({"checks": {"a": {"ok": True}}}), encoding="utf-8")
    st = backup_drill_status(tmp_path)
    assert st == {"backup_files": 1, "databases": 1,
                  "integrity_ok": 1, "last_drill_ok": True}


def test_hybrid_fusion_authority():
    fused = dict(weighted_reciprocal_rank_fusion(
        ["a", "b"], [("b", 1.0), ("c", 0.5)]))
    assert fused["b"] > fused["a"] > fused["c"]
    with pytest.raises(ValueError):
        weighted_reciprocal_rank_fusion([], [("a", 2.0)])


def test_content_store_dedupe_versions_gc(tmp_path):
    store = ContentAddressedStore(tmp_path / "cs")
    first = store.put("doc", b"hello")
    second = store.put("doc", b"hello")
    third = store.put("doc", b"world")
    assert first["deduplicated"] is False
    assert second["deduplicated"] is True and second["version"] == 2
    assert store.get("doc", 0) == b"hello"
    assert store.get("doc") == b"world"
    assert store.status()["blobs"] == 2
    orphan = store.blobs / "ff" / ("f" * 64)
    orphan.parent.mkdir(parents=True, exist_ok=True)
    orphan.write_bytes(b"orphan")
    assert store.gc() == 1
