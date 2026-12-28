"""Ledger check D: ops drilldown adapter + verdict backfill.

Probe-confirmed before fix: verdict index -1 wrapped to
another row, count 999 / duplicate index / total mismatch
rode through, container error crashed unhashable, secret
error text echoed, container actor identity matched its
repr filter, secret container fields rode the output and
the filters echo, evil __bool__ hooks ran, a 100k-digit
token int crossed IPC whole, bare-string/dict rows were
iterated per character/key, rows were unbounded.
"""
from __future__ import annotations

import pytest

ROWS = [
    {"actor": "Mia", "model": "m1", "key_id": "k1",
     "session_id": "s1", "correlation_id": "c1",
     "created_at": "2026-12-01", "tokens_in": 100,
     "tokens_out": 50, "total_tokens": 0, "cost": 1,
     "pricing_status": "priced", "route_grade": "a"},
    {"actor": "Chloe", "model": "m2", "key_id": "k2",
     "session_id": "s2", "correlation_id": "c2",
     "created_at": "2026-12-02", "tokens_in": 1,
     "tokens_out": 2, "total_tokens": 300, "cost": 2,
     "pricing_status": "priced", "route_grade": "b"},
]
GOOD = {"items": [{"index": 0, "total_tokens": "150"}],
        "count": 1, "total_tokens": "150", "error": None}
EMPTY = {"items": [], "count": 0, "total_tokens": "0",
         "error": None}


class Fake:
    def __init__(self, verdict):
        self.verdict = verdict
        self.params = None
        self.calls = 0

    def call(self, method, space, params):
        self.calls += 1
        self.params = params
        return self.verdict


@pytest.fixture
def fake(monkeypatch):
    import src.dual_engine.ledger_drilldown as contract

    holder = {}

    def install(verdict):
        holder["fake"] = Fake(verdict)
        monkeypatch.setattr(
            contract, "default_client",
            lambda: holder["fake"])
        return holder["fake"]

    return install


def test_good_verdict_and_legit_rows_pass(fake):
    from src.ai import ops_console as ops

    fake(GOOD)
    view = ops.drilldown(usage_rows=ROWS, bot="Mia")
    assert view["count"] == 1
    assert view["total_tokens"] == 150
    assert view["items"][0]["actor"] == "Mia"
    assert view["filters"]["bot"] == "Mia"


@pytest.mark.parametrize("verdict", [
    # index -1 wrapped to the other row; 999 crashed;
    # duplicate / out-of-order indices never come from TS.
    {"items": [{"index": -1, "total_tokens": "300"}],
     "count": 1, "total_tokens": "300", "error": None},
    {"items": [{"index": 999, "total_tokens": "1"}],
     "count": 1, "total_tokens": "1", "error": None},
    {"items": [{"index": 0, "total_tokens": "150"},
               {"index": 0, "total_tokens": "150"}],
     "count": 2, "total_tokens": "300", "error": None},
    {"items": [{"index": 1, "total_tokens": "300"},
               {"index": 0, "total_tokens": "150"}],
     "count": 2, "total_tokens": "450", "error": None},
    # count / total must reconcile with the items.
    {"items": [{"index": 0, "total_tokens": "150"}],
     "count": 999, "total_tokens": "150", "error": None},
    {"items": [{"index": 0, "total_tokens": "-5"}],
     "count": 1, "total_tokens": "999", "error": None},
    {"items": [{"index": 0, "total_tokens": "0150"}],
     "count": 1, "total_tokens": "0150", "error": None},
    {"items": [{"index": True, "total_tokens": "300"}],
     "count": 1, "total_tokens": "300", "error": None},
    # Shape garbage: no crash, no echo, fail closed.
    {"error": {"api_key": "SECRET123"}},
    {"error": "SECRET123"},
    [],
    {"items": "ab", "count": 2, "total_tokens": "0",
     "error": None},
    {"items": [], "count": 0,
     "total_tokens": {"api_key": "SECRET123"},
     "error": None},
    dict(GOOD, extra={"api_key": "SECRET123"}),
])
def test_tampered_verdict_rejected_neutral(fake, verdict):
    from src.ai import ops_console as ops

    fake(verdict)
    with pytest.raises(ValueError) as caught:
        ops.drilldown(usage_rows=ROWS)
    assert "SECRET123" not in str(caught.value)


def test_known_error_verdict_still_raises_typed(fake):
    from src.ai import ops_console as ops

    fake({"error": "TypeError"})
    with pytest.raises(TypeError):
        ops.drilldown(usage_rows=ROWS)


@pytest.mark.parametrize("rows", ["ab", {"actor": "Mia"},
                                  123, b"ab"])
def test_garbage_rows_refused_before_ipc(fake, rows):
    from src.ai import ops_console as ops

    client = fake(EMPTY)
    with pytest.raises(ValueError):
        ops.drilldown(usage_rows=rows)
    assert client.calls == 0


def test_unbounded_rows_refused_before_ipc(fake):
    from src.ai import ops_console as ops

    client = fake(EMPTY)
    with pytest.raises(ValueError):
        ops.drilldown(usage_rows=[dict(ROWS[0])] * 100001)
    assert client.calls == 0


def test_container_identity_never_matches_repr_filter(fake):
    from src.ai import ops_console as ops

    client = fake(EMPTY)
    spoof = [dict(ROWS[0], actor=["Mia"])]
    ops.drilldown(usage_rows=spoof, bot="['Mia']")
    row = client.params["rows"][0]
    assert row["actor_code"] != client.params["bot"]["code"]


def test_secret_fields_and_filter_echo_cleaned(fake):
    from src.ai import ops_console as ops

    fake(GOOD)
    sec = [dict(ROWS[0], actor={"api_key": "SECRET123"},
                cost={"api_key": "SECRET123"})]
    view = ops.drilldown(
        usage_rows=sec, bot={"api_key": "SECRET123"})
    assert "SECRET123" not in repr(view)
    assert view["items"][0]["actor"] is None
    assert view["items"][0]["cost"] is None
    assert view["filters"]["bot"] is None


def test_evil_hooks_never_run(fake):
    from src.ai import ops_console as ops

    class Evil:
        def __bool__(self):
            raise RuntimeError("bool hook SECRET123")

        def __str__(self):
            return "Mia"

        def __int__(self):
            raise RuntimeError("int hook SECRET123")

    class EvilStr(str):
        def __bool__(self):
            raise RuntimeError("str bool hook")

    client = fake(EMPTY)
    view = ops.drilldown(usage_rows=ROWS, bot=Evil())
    assert view["filters"]["bot"] is None
    assert client.params["bot"]["kind"] == "other"
    ops.drilldown(usage_rows=ROWS, bot=EvilStr("Mia"))
    assert client.params["bot"]["kind"] == "other"
    evil_row = [dict(ROWS[0], total_tokens=Evil())]
    ops.drilldown(usage_rows=evil_row)
    fact = client.params["rows"][0]["total"]
    assert fact["error"] == "TypeError"
    assert fact["value"] is None


def test_huge_token_int_bounded_fact(fake):
    from src.ai import ops_console as ops

    client = fake(EMPTY)
    huge = [dict(ROWS[0], total_tokens=10 ** 100000)]
    ops.drilldown(usage_rows=huge)
    fact = client.params["rows"][0]["total"]
    assert fact["error"] == "OverflowError"
    assert fact["value"] is None
