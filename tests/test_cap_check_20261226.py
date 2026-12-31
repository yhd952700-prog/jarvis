"""Cap-check 2026-12-26: spend caps fail closed, never unlimited.

Stored/legacy bad cap rows used to crash ``KeyLimitStore.get``
(both routing callers allow on exception -> fail-open), corrupt
``allowed_models`` JSON silently read as unrestricted scope, a
bool cap stored as 1.0, and a bare-string allowed list split
into single characters. Ops-console stored bad caps echoed raw;
team dynamic cap crashed on bad provider output.
登记: docs/CAP-CHECK-20261226.md
"""
import json
import sqlite3

import pytest


def _store(tmp_path):
    from src.ai.key_limits import KeyLimitStore

    return KeyLimitStore(str(tmp_path / "key_limits.db"))


def _insert_raw(tmp_path, cid, allowed, period, cap, status):
    conn = sqlite3.connect(str(tmp_path / "key_limits.db"))
    conn.execute(
        "INSERT OR REPLACE INTO key_limits VALUES (?,?,?,?,?,'','','')",
        (cid, allowed, period, cap, status))
    conn.commit()
    conn.close()


def test_key_cap_write_rejects_bool_and_bad_allowed_shape(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(ValueError):
        store.set_limits("c1", spend_cap=True)
    with pytest.raises(ValueError):
        store.set_limits("c1", spend_cap="1_0")
    with pytest.raises(ValueError):
        store.set_limits("c1", allowed_models="gpt-4")
    with pytest.raises(ValueError):
        store.set_limits("c1", allowed_models=[{"x": 1}])
    with pytest.raises(ValueError):
        store.set_limits("c1", allowed_models=["ok", 123])
    # Existing contract kept: numeric string cap converts.
    row = store.set_limits("c1", spend_cap="5.50",
                           allowed_models=[" gpt-4 ", "gpt-4"])
    assert row["spend_cap"] == 5.5
    assert row["allowed_models"] == ["gpt-4"]
    assert row["invalid"] is False


@pytest.mark.parametrize("cid,allowed,period,cap,status", [
    ("bad-json", "{oops", 30, 10, "active"),
    ("allowed-dict", '{"a": 1}', 30, 10, "active"),
    ("allowed-nonstr", "[123, null]", 30, 10, "active"),
    ("bad-cap", None, 30, "garbage", "active"),
    ("neg-cap", None, 30, -5, "active"),
    ("inf-cap", None, 30, float("inf"), "active"),
    ("bad-period", None, "garbage", 10, "active"),
    ("zero-period", None, 0, 10, "active"),
    ("huge-period", None, 9999, 10, "active"),
    ("bad-status", None, 30, 10, "garbage"),
])
def test_stored_bad_cap_row_blocks_not_crashes_or_unlimited(
        tmp_path, cid, allowed, period, cap, status):
    from src.ai.key_limits import CODE_EVALUATION_UNAVAILABLE, evaluate_key

    store = _store(tmp_path)
    store.set_limits("seed", spend_cap=1.0)  # create schema
    _insert_raw(tmp_path, cid, allowed, period, cap, status)
    row = store.get(cid)
    assert row["invalid"] is True
    assert row["invalid_fields"]
    block = evaluate_key(cid, "any-model", store=store)
    assert block is not None
    assert block["code"] == CODE_EVALUATION_UNAVAILABLE


def test_repairing_invalid_row_requires_explicit_scope_and_cap(tmp_path):
    store = _store(tmp_path)
    store.set_limits("seed", spend_cap=1.0)
    _insert_raw(tmp_path, "bad", "{oops", 30, "garbage", "active")
    with pytest.raises(ValueError):
        store.set_limits("bad", spend_cap=10.0)
    row = store.set_limits("bad", allowed_models=["m1"], spend_cap=10.0)
    assert row["invalid"] is False
    assert row["allowed_models"] == ["m1"]
    assert row["spend_cap"] == 10.0
    # Revoking a corrupt row still works (never blocked by repair rule).
    _insert_raw(tmp_path, "bad2", "{oops", 30, "garbage", "active")
    assert store.set_status("bad2", "revoked")["status"] == "revoked"


def test_ops_stored_bad_spend_cap_not_echoed_or_preserved(tmp_path):
    from src.ai.ops_console import OpsStateStore

    path = tmp_path / "ops.json"
    for bad in (float("nan"), float("inf"), -1.0, True, "garbage"):
        path.write_text(json.dumps(
            {"balance": {"p": {"alert_ratio": 0.5, "spend_cap": bad}}}))
        store = OpsStateStore(path=str(path))
        cfg = store.balance_config("p")
        assert cfg["spend_cap"] is None
        assert cfg["spend_cap_invalid"] is True
        # Updating another field must not preserve the poisoned cap.
        cfg = store.set_balance_config("p", alert_ratio=0.6)
        assert cfg["spend_cap"] is None
        assert store.balance_config("p")["spend_cap_invalid"] is False
    cfg = store.set_balance_config("p", spend_cap=12.0)
    assert cfg["spend_cap"] == 12.0
    assert cfg["spend_cap_invalid"] is False


def test_team_dynamic_cap_bad_provider_output_fails_closed():
    from src.ai.team_service import TeamService

    svc = TeamService.__new__(TeamService)
    svc._cap_cache = (0.0, 1, "init")
    for bad in ("garbage", float("inf"), float("nan"), True, None, 2.9):
        svc._cap_cache = (0.0, 1, "init")
        svc._budget_cap_provider = lambda bad=bad: (bad, "ok")
        cap, state = svc._dynamic_cap()
        assert cap == 1, bad
        assert state == "unavailable", bad
    svc._cap_cache = (0.0, 1, "init")

    def boom():
        raise RuntimeError("provider down")

    svc._budget_cap_provider = boom
    assert svc._dynamic_cap() == (1, "unavailable")
    svc._cap_cache = (0.0, 1, "init")
    svc._budget_cap_provider = lambda: (99, "ok")
    assert svc._dynamic_cap()[0] == 3  # ceiling clamp kept
