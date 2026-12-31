"""api-check-b 2026-12-28: interface-usage residual shapes fail-closed."""
import sqlite3
import time
from types import SimpleNamespace

import pytest

from src.common import api_usage_value as v
from src.observability.api_usage import ApiUsageStore, classify_template

TOK = "A" * 24


def test_template_secret_shadow_encoded_never_evidence():
    for bad in (
        f"/v1/auth/sk-{TOK}",
        f"/v1/auth/s.k-{TOK}",
        "/v1/auth/\ue000",
        "/v1/auth/\u202e",
        "/v1/auth/\u0301x",
        "/v1/auth/%2e%2e/%2e%2e",
        "/v1/auth/CON",
        "/v1/auth/x:ads",
        "/v1/auth/x::$DATA",
        "/v1//auth",
        "/v1/ａｕｔｈ",
        "/v1/auth/../auth",
    ):
        assert v.template_or_none(bad) is None, bad
        assert classify_template(bad) is None, bad
    assert v.template_or_none("/v1/a2a/{notice_id}") == "/v1/a2a/{notice_id}"
    assert v.template_or_none("/v1/auth/café") == "/v1/auth/café"
    assert v.template_or_none("/v1/auth/中文") == "/v1/auth/中文"
    assert v.template_or_none("/v1/auth/console") == "/v1/auth/console"
    # case/fullwidth shadow ops are one op, first spelling kept
    assert v.ops_or_empty(
        [("GET", "/v1/Auth"), ("GET", "/v1/auth"), ("get", "/v1/auth")]
    ) == [("GET", "/v1/Auth")]


def test_epoch_future_and_shadow_digits_rejected():
    now = time.time()
    assert v.finite_epoch(now) is not None
    assert v.finite_epoch(repr(now)) is not None  # meta stored as repr text
    assert v.finite_epoch(now + 10 * 365 * 86400) is None
    assert v.finite_epoch("１７００００００００") is None
    assert v.finite_epoch("1e308") is None
    assert v.finite_epoch(10**400) is None
    assert v.finite_epoch(-0.0) is None


def test_evil_subclasses_never_crash_pure_judgement():
    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError("boom")

        def upper(self):
            raise RuntimeError("boom")

    class EvilInt(int):
        def __le__(self, o):
            raise RuntimeError("boom")

        def __ge__(self, o):
            raise RuntimeError("boom")

    class EvilTuple(tuple):
        def __getitem__(self, i):
            raise RuntimeError("boom")

    assert v.method_or_none(EvilStr("GET")) is None
    assert v.count_or_none(EvilInt(3)) is None
    assert v.count_or_none(10**30) is None
    assert v.queue_maxsize_or_default(EvilInt(3)) == v.DEFAULT_QUEUE_MAXSIZE
    assert v.status_class(EvilInt(200)) == "other"
    assert v.ops_or_empty([EvilTuple(("GET", "/v1/auth"))]) == []
    assert v.timeout_or_zero(-0.0) == 0.0
    assert str(v.timeout_or_zero(-0.0)) == "0.0"


def test_ops_routes_methods_iteration_bounded():
    consumed = [0]

    def gen_ops():
        for i in range(300000):
            consumed[0] += 1
            yield ("GET", f"/v1/auth/{i}")

    v.ops_or_empty(gen_ops())
    assert consumed[0] <= 100000
    consumed[0] = 0

    def gen_routes():
        for i in range(300000):
            consumed[0] += 1
            yield object()

    v.routes_or_empty(gen_routes())
    assert consumed[0] <= 100000
    consumed[0] = 0

    def gen_methods():
        for i in range(100000):
            consumed[0] += 1
            yield "GET"

    assert v.methods_or_empty(gen_methods()) == ["GET"]
    assert consumed[0] <= 256


def test_db_path_secret_shadow_rejected(tmp_path):
    with pytest.raises(ValueError):
        ApiUsageStore(f"/tmp/sk-{TOK}.db")
    with pytest.raises(ValueError):
        ApiUsageStore("/tmp/\ue000.db")
    store = ApiUsageStore(str(tmp_path / "café.db"))
    assert store.record(
        "GET", SimpleNamespace(path="/v1/spaces/x") and
        {"route": SimpleNamespace(path="/v1/spaces/x")}, 200) is True


def test_stored_future_row_fail_closed(tmp_path):
    assert classify_template("/v1/a2a/x") is None  # proof43 candidate prefixes withdrawn
    db = str(tmp_path / "u.db")
    store = ApiUsageStore(db)
    scope = {"route": SimpleNamespace(path="/v1/spaces/x")}
    assert store.record("GET", scope, 200) is True
    future = time.time() + 10 * 365 * 86400
    conn = sqlite3.connect(db)
    conn.execute(
        "UPDATE api_usage_counts SET first_seen=?, last_seen=?",
        (future, future))
    conn.commit()
    conn.close()
    snap = store.snapshot(candidate_ops=[("GET", "/v1/a2a/z")])
    assert snap["observation_ledger_error"] is not None
    assert snap["candidate196"]["zero_call_ops"] == []
