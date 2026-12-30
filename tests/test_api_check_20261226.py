"""api-check 2026-12-26: interface-usage observation shapes fail-closed."""
import os
import sqlite3
from types import SimpleNamespace

import pytest

from src.observability.api_usage import (
    ApiUsageStore,
    classify_template,
    registered_ops,
)


def _scope(path):
    return {"route": SimpleNamespace(path=path)}


def test_method_and_template_garbage_never_stored(tmp_path):
    store = ApiUsageStore(str(tmp_path / "u.db"))
    assert store.record(["GET", "SECRET"], _scope("/v1/a2a/x"), 200) is False
    assert store.record("GET", _scope("/v1/a2a/x?token=SECRET"), 200) is False
    assert store.record("GET", _scope("/v1/a2a/" + "A" * 5000), 200) is False
    assert store.record("GET", _scope("/v1/a2a/x\nSECRET"), 200) is False
    assert store.record("GET", ["not-a-scope"], 200) is False
    assert store._dropped == 0  # garbage is not a dropped write
    assert store.record(" get ", _scope("/v1/spaces/{space_id}"), 200) is True
    snap = store.snapshot()
    assert snap["total_calls"] == 1
    assert snap["ops"][0]["method"] == "GET"
    assert "SECRET" not in str(snap)


def test_status_class_only_true_int():
    from src.observability.api_usage import _status_class

    assert _status_class(200) == "2xx"
    assert _status_class(503) == "5xx"
    for garbage in (200.9, "200", True, float("inf"), float("nan"), None, [200]):
        assert _status_class(garbage) == "other"


def test_constructor_and_flush_garbage_bounded(tmp_path):
    with pytest.raises(ValueError):
        ApiUsageStore(["SECRET"])
    store = ApiUsageStore(str(tmp_path / "u.db"), queue_maxsize="x")
    assert store._queue.maxsize == 1024
    store = ApiUsageStore(str(tmp_path / "v.db"), queue_maxsize=10**9)
    assert store._queue.maxsize <= 100000
    assert store.flush(timeout="x") is True
    assert store.flush(timeout=float("nan")) is True


def test_snapshot_registered_ops_garbage_no_crash(tmp_path):
    store = ApiUsageStore(str(tmp_path / "u.db"))
    snap = store.snapshot(
        candidate_ops="GET",
        legacy_ops=[("GET", "/v1/spaces", 1), (["GET"], "/v1/spaces"),
                    ("GET", "/v1/spaces"), "junk", None],
    )
    assert snap["candidate196"]["registered_ops"] == 0
    # 登记表混入垃圾条目 = 证据污染（第二十八批）：零调用清单
    # fail-closed 清空，绝不把坏枚举读成零调用成立。
    assert snap["legacy_zero_call_ops"] == []
    clean = store.snapshot(legacy_ops=[("GET", "/v1/spaces")])
    assert clean["legacy_zero_call_ops"] == [
        {"method": "GET", "template": "/v1/spaces"}]


def test_registered_ops_bare_methods_and_cycle():
    # candidate196 前缀已全撤（proof43 deprecated 归零）：a2a
    # 不再是观察面，登记枚举两组都不收。
    route = SimpleNamespace(path="/v1/a2a/x", methods="GET")
    assert registered_ops([route]) == ([], [])
    route = SimpleNamespace(path="/v1/spaces", methods="GET")
    candidate, legacy = registered_ops([route])
    assert candidate == [] and legacy == [("GET", "/v1/spaces")]
    route2 = SimpleNamespace(path="/v1/spaces", methods=[123, "get", "HEAD", None])
    candidate, legacy = registered_ops([route2, route2])
    assert legacy == [("GET", "/v1/spaces")]
    wrapper = SimpleNamespace(path=None, methods=None)
    wrapper.original_router = SimpleNamespace(routes=[wrapper, route])
    candidate, legacy = registered_ops([wrapper])
    assert candidate == [] and legacy == [("GET", "/v1/spaces")]
    assert registered_ops("junk") == ([], [])
    assert registered_ops(None) == ([], [])


def test_stored_garbage_rows_fail_closed(tmp_path):
    db = str(tmp_path / "u.db")
    store = ApiUsageStore(db)
    assert store.record("GET", _scope("/v1/spaces/x"), 200) is True
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO api_usage_counts VALUES (?,?,?,?,?,?,?,?,?)",
        ("['x']", "/v1/a2a/y", "9xx", "evil", "candidate196", "/v1/a2a",
         2.7, float("inf"), float("inf")))
    conn.execute(
        "UPDATE api_usage_meta SET value='inf'"
        " WHERE key='observation_started_at'")
    conn.commit()
    conn.close()
    snap = store.snapshot(candidate_ops=[("GET", "/v1/a2a/z")])
    assert snap["observation_ledger_error"] is not None
    assert snap["candidate196"]["zero_call_ops"] == []
    assert snap["total_calls"] == 0


def test_classify_template_and_legacy_kind_shapes():
    assert classify_template("/v1/a2a/x?token=SECRET") is None
    assert classify_template("/v1/a2a/" + "A" * 5000) is None
    assert classify_template("/v1/a2a/{id}") is None  # 前缀已撤 proof43
    assert classify_template("/v1/spaces/{id}")["group"] == "legacy"


def test_legacy_kind_garbage_no_crash(tmp_path):
    store = ApiUsageStore(str(tmp_path / "u.db"))
    assert store.record_legacy_space_read(["get_legacy"]) is False
    assert store.record_legacy_space_read("get_legacy") is True
    assert os.path.exists(str(tmp_path / "u.db"))
