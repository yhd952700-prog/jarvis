"""api-check-c 2026-12-28: interface-usage residual shapes fail-closed."""
import sqlite3
import time
from types import SimpleNamespace

import pytest

from src.common import api_usage_value as v
from src.observability.api_usage import ApiUsageStore, classify_template

TOK = "A" * 24


def test_template_data_segments_never_evidence():
    for bad in (
        "/v1/auth/550e8400-e29b-41d4-a716-446655440000",  # UUID id
        "/v1/auth/alice@example.com",  # email
        "/v1/auth/deadbeefdeadbeefdeadbeefdeadbeef",  # long hex id
        "/v1/auth/123456789012",  # long digit id
        "/v1/auth/users;foo=bar",  # matrix params
    ):
        assert v.template_or_none(bad) is None, bad
        assert classify_template(bad) is None, bad
    assert v.template_or_none("/v1/a2a/{notice_id}") == "/v1/a2a/{notice_id}"
    assert v.template_or_none("/v1/auth/café") == "/v1/auth/café"
    assert v.template_or_none("/v1/auth/console") == "/v1/auth/console"
    assert v.template_or_none("/v1/auth/v2") == "/v1/auth/v2"


def test_method_secret_and_timeout_giant():
    assert v.method_or_none(f"SK-{TOK}") is None
    assert v.method_or_none("GET") == "GET"
    assert v.timeout_or_zero(10**400) == 3600.0
    assert v.timeout_or_zero(-(10**400)) == 0.0
    assert v.timeout_or_zero(2.5) == 2.5


def test_epoch_ancient_and_count_zero_rejected():
    assert v.finite_epoch(1.0) is None
    assert v.finite_epoch("1.0") is None
    assert v.finite_epoch(time.time()) is not None
    assert v.count_or_none(0) is None
    assert v.count_or_none(1) == 1


def test_db_path_filler_and_memory_rejected(tmp_path):
    for bad in ("/tmp/x\u2800y/api.db", "/tmp/x\u17b4y/api.db",
                ":memory:", "file::memory:?cache=shared"):
        with pytest.raises(ValueError):
            ApiUsageStore(bad)
    store = ApiUsageStore(str(tmp_path / "café.db"))
    assert store.db_path.endswith("café.db")


def test_legacy_kind_evil_and_headers_snapshot_bounded(tmp_path):
    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError("boom")

        __hash__ = str.__hash__

    store = ApiUsageStore(str(tmp_path / "u.db"))
    assert store.record_legacy_space_read(EvilStr("list_legacy")) is False
    assert store.record_legacy_space_read("list_legacy") is True

    consumed = [0]

    class Headers:
        def items(self):
            for i in range(300000):
                consumed[0] += 1
                yield (f"x-{i}", "v")

    scope = {"route": SimpleNamespace(path="/v1/spaces")}
    item = store._classify("GET", scope, 200, Headers())
    assert item is not None and len(item[3]) <= 256
    assert consumed[0] <= 256


def test_stored_ancient_start_zero_count_fail_closed(tmp_path):
    assert classify_template("/v1/auth/login") is None  # proof43 candidate prefixes withdrawn
    db = str(tmp_path / "u.db")
    store = ApiUsageStore(db)
    scope = {"route": SimpleNamespace(path="/v1/spaces/x")}
    assert store.record("GET", scope, 200) is True
    conn = sqlite3.connect(db)
    conn.execute(
        "UPDATE api_usage_meta SET value='1.0'"
        " WHERE key='observation_started_at'")
    conn.execute("UPDATE api_usage_counts SET count=0")
    conn.commit()
    conn.close()
    snap = store.snapshot(
        candidate_ops=[("GET", "/v1/a2a/z")],
        legacy_ops=[("GET", "/v1/spaces")])
    assert snap["observation_ledger_error"] is not None
    assert snap["candidate196"]["zero_call_ops"] == []
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
