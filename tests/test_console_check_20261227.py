"""console-check 2026-12-27 guard: ops console state/router shapes.

Residual surfaces (gateway-e judged console_static only): duplicate
state keys flipped the ops lock, container/evil provider names rode
into the ledger with secrets, stored balance extras (secret keys)
survived updates, self-heal incidents were stored/echoed raw and
unbounded, spaced bot ids bypassed pause/takeover checks, garbage
store paths read as cwd, and router bodies accepted inf amounts.
"""
from __future__ import annotations

import json

import pytest

from src.ai import ops_console as ops
from src.ai.ops_console import OpsStateStore


def _store(tmp_path, data=None, raw=None):
    path = tmp_path / "ops.json"
    if raw is not None:
        path.write_text(raw, encoding="utf-8")
    elif data is not None:
        path.write_text(json.dumps(data), encoding="utf-8")
    return OpsStateStore(path), path


def test_duplicate_keys_never_unlock_and_corrupt_state_fails_closed(tmp_path):
    store, path = _store(
        tmp_path, raw='{"lock":{"locked":true,"locked":false,"hash":"x"}}')
    assert store.lock_record()["locked"] is True
    with pytest.raises(ValueError):
        store.set_paused("bot1", True, "owner")
    # corrupt file is preserved, never silently reset
    assert "locked" in path.read_text(encoding="utf-8")
    store2, _ = _store(tmp_path, raw="{not json")
    assert store2.lock_record()["locked"] is True


def test_provider_shapes_judged_no_secret_riding(tmp_path):
    store, path = _store(tmp_path, data={})
    for bad in ({"api_key": "SECRET123"}, "", "  ", "a\nb", "x" * 5000,
                None, 123):
        with pytest.raises(ValueError) as exc:
            store.set_balance_config(bad, auto_recharge=True)
        assert "SECRET123" not in str(exc.value)
    assert store.balance_config({"api_key": "SECRET123"})["provider"] == ""
    assert "SECRET123" not in path.read_text(encoding="utf-8") \
        if path.exists() else True
    ok = store.set_balance_config(" openai ", auto_recharge=True)
    assert ok["provider"] == "openai"
    assert store.balance_providers() == ["openai"]


def test_stored_balance_extras_do_not_survive_update(tmp_path):
    store, path = _store(tmp_path, data={"balance": {"openai": {
        "api_key": "SECRET123", "alert_ratio": "garbage",
        "auto_recharge": "false", "spend_cap": 10}}})
    store.set_balance_config("openai", auto_recharge=True)
    text = path.read_text(encoding="utf-8")
    assert "SECRET123" not in text
    cfg = json.loads(text)["balance"]["openai"]
    assert set(cfg) <= {"alert_ratio", "spend_cap", "auto_recharge"}
    assert cfg.get("alert_ratio") != "garbage"


def test_self_heal_judged_bounded_no_secret(tmp_path):
    store, path = _store(tmp_path, data={})
    good = {"at": "2026-12-27T00:00:00+00:00", "overall": "down",
            "incidents": [{"id": "gateway", "label": "网关",
                           "state": "down", "detail": "探针失败",
                           "action": "restarted",
                           "auto_restarts_in_window": 1}]}
    assert store.record_self_heal(good) == good
    assert store.last_self_heal() == good
    assert store.self_heal_count() == 1
    for bad in ("nope", None, 123, {"incidents": "x"},
                {**good, "api_key": "SECRET123"},
                {**good, "detail": "x" * 100000},
                {**good, "overall": "bogus"},
                {**good, "incidents": [{"id": "a", "state": "down",
                                         "action": "bogus"}]}):
        with pytest.raises(ValueError) as exc:
            store.record_self_heal(bad)
        assert "SECRET123" not in str(exc.value)
    assert "SECRET123" not in path.read_text(encoding="utf-8")
    # tampered stock rows are cleaned on read, not echoed/counted raw
    store2, _ = _store(tmp_path, data={"self_heal_incidents": [
        {"api_key": "SECRET123"}, good] + [good] * 100})
    assert store2.last_self_heal() == good
    assert store2.self_heal_count() <= 50


def test_spaced_bot_id_pause_takeover_consistent(tmp_path):
    store, _ = _store(tmp_path, data={})
    store.set_paused(" bot1 ", True, "owner")
    assert store.is_paused(" bot1 ") is True
    assert store.is_dispatch_blocked(" bot1 ") is True
    store.takeover(" bot2 ", "owner")
    assert store.release(" bot2 ") is True
    assert store.takeover_of("bot2") is None
    with pytest.raises(ValueError):
        store.set_paused("bot\n1", True, "owner")
    store2, _ = _store(tmp_path, data={
        "paused": {"a\nSECRET": {}, "x" * 5000: {}, "ok": {}},
        "takeovers": {"bot1": {"by": "owner", "at": 99999999999}}})
    assert store2.paused_bots() == ["ok"]
    assert store2.takeover_of("bot1")["at"] is None


def test_store_path_and_control_action_judged(tmp_path):
    for bad in ("", ".", 123, {"x": 1}):
        with pytest.raises(ValueError):
            OpsStateStore(bad)
    store, _ = _store(tmp_path, data={})
    with pytest.raises(ValueError) as exc:
        ops.control_bot("bot1", "bogus\nSECRET", store=store, pumps={})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ValueError):
        ops.control_bot("bot1", "pause", amount={"api_key": "SECRET123"},
                        store=store, pumps={})


def test_router_bodies_finite_and_balance_error_neutral(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from pydantic import ValidationError

    from src.gateway.ai_management import GoalViewer
    from src.gateway.ops_console import BalanceIn, ControlIn, build_router

    with pytest.raises(ValidationError):
        ControlIn(action="pause", amount=float("inf"))
    with pytest.raises(ValidationError):
        BalanceIn(spend_cap=float("inf"))
    with pytest.raises(ValidationError):
        BalanceIn(auto_recharge=1)
    store, _ = _store(tmp_path, data={})
    viewer = GoalViewer(principal="root", subtree=("root",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(
        viewer_dependency=lambda: viewer, store=store))
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.put("/v1/ops/balance-alerts/" + "x" * 5000,
                      json={"auto_recharge": True})
    assert resp.status_code == 400
    assert "x" * 100 not in resp.text
