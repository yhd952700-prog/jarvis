"""spend-check-b: key spend verdict backfill + key status shape.

Probe-proven: a tampered limit verdict crashed evaluate_key
outside its fail-closed try (both routing callers allow on
exception), a below-cap / NaN verdict blocked and persisted
limit_exceeded, transition="false" persisted, a revoked
verdict blocked an active key, container config/model ids
stringified and read unrestricted, and key_status_payload
rode container secret fields raw while api_key_set="false"
read present and verified="false" read valid.
"""
from __future__ import annotations

import math

SECRET = "SECRET-SPEND-B"


class _Store:
    def __init__(self, limits):
        self._limits = limits
        self.writes = []

    def get(self, config_id):
        return self._limits

    def set_status(self, config_id, status, *, reason="", actor=""):
        self.writes.append((config_id, status, reason))


def _limits(**over):
    base = {
        "config_id": "cfg-1", "allowed_models": ["m"],
        "period_days": 30, "spend_cap": 0.5, "status": "active",
        "status_reason": "", "updated_at": "", "updated_by": "",
    }
    base.update(over)
    return base


class _Client:
    def __init__(self, verdicts):
        self._verdicts = list(verdicts)

    def call(self, *args):
        return self._verdicts.pop(0)


def _run(monkeypatch, verdicts, *, spend=None, limits=None,
         cid="cfg-1", model="m"):
    import src.ai.key_limits as kl
    import src.dual_engine.key_limit as contract

    client = _Client(verdicts)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    monkeypatch.setattr(
        kl, "key_spend",
        lambda c, days=None: {"cost": 1.0} if spend is None else spend)
    store = _Store(_limits() if limits is None else limits)
    return kl.evaluate_key(cid, model, store=store), store


UNAVAILABLE = "KEY_LIMIT_EVALUATION_UNAVAILABLE"


def test_tampered_limit_verdict_never_crashes_or_persists(monkeypatch):
    for verdict in (
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": "x", "spend_cap": 0.5, "period_days": 30,
         "transition": True},
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": 0.1, "spend_cap": 0.5, "period_days": 30,
         "transition": True},
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": math.nan, "spend_cap": 0.5, "period_days": 30,
         "transition": "false"},
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": 1.0, "spend_cap": 0.5, "period_days": 30,
         "transition": "false"},
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": 1.0, "spend_cap": 99.0, "period_days": 30,
         "transition": True},
    ):
        block, store = _run(
            monkeypatch, [{"status": "need_spend"}, verdict])
        assert block["code"] == UNAVAILABLE, verdict
        assert store.writes == []


def test_verdict_must_match_staged_facts(monkeypatch):
    # Revoked verdict on an active key; allow on a revoked key;
    # allow in phase one despite a cap (core must need_spend);
    # extra secret key riding an allow.
    block, _ = _run(monkeypatch, [
        {"status": "block", "code": "KEY_REVOKED"}])
    assert block["code"] == UNAVAILABLE
    block, _ = _run(monkeypatch, [{"status": "allow"}],
                    limits=_limits(status="revoked"))
    assert block["code"] == UNAVAILABLE
    block, _ = _run(monkeypatch, [{"status": "allow"}])
    assert block["code"] == UNAVAILABLE
    block, _ = _run(monkeypatch, [
        {"status": "allow", "api_key": SECRET}],
        limits=_limits(spend_cap=None))
    assert block["code"] == UNAVAILABLE
    block, _ = _run(monkeypatch, ["garbage"])
    assert block["code"] == UNAVAILABLE


def test_garbage_ids_never_read_unrestricted(monkeypatch):
    for cid, model in (({"api_key": SECRET}, "m"),
                       ("cfg-1", {"api_key": SECRET}),
                       ("x" * 5000, "m")):
        block, _ = _run(monkeypatch, [{"status": "allow"}],
                        cid=cid, model=model)
        assert block is not None and block["code"] == UNAVAILABLE
        assert SECRET not in block["detail"]


def test_garbage_spend_cost_fails_closed(monkeypatch):
    for spend in ({"cost": {"api_key": SECRET}}, {"cost": True},
                  {"cost": -5.0}, {"cost": math.inf}, "garbage"):
        block, store = _run(
            monkeypatch, [{"status": "need_spend"}], spend=spend)
        assert block["code"] == UNAVAILABLE, spend
        assert store.writes == []


def test_legit_verdicts_still_work(monkeypatch):
    block, _ = _run(monkeypatch, [{"status": "allow"}],
                    limits=_limits(spend_cap=None))
    assert block is None
    block, _ = _run(monkeypatch, [
        {"status": "need_spend"}, {"status": "allow"}],
        spend={"cost": 0.1})
    assert block is None
    block, store = _run(monkeypatch, [
        {"status": "need_spend"},
        {"status": "block", "code": "KEY_SPEND_LIMIT_EXCEEDED",
         "cost": 1.0, "spend_cap": 0.5, "period_days": 30,
         "transition": True}])
    assert block["code"] == "KEY_SPEND_LIMIT_EXCEEDED"
    assert store.writes and store.writes[0][1] == "limit_exceeded"
    block, _ = _run(monkeypatch, [
        {"status": "block", "code": "KEY_REVOKED"}],
        limits=_limits(status="revoked"))
    assert block["code"] == "KEY_REVOKED"
    block, _ = _run(monkeypatch, [
        {"status": "block", "code": "KEY_MODEL_OUT_OF_SCOPE"}],
        model="other")
    assert block["code"] == "KEY_MODEL_OUT_OF_SCOPE"


def test_key_status_payload_judges_garbage(monkeypatch):
    import src.ai.key_limits as kl

    monkeypatch.setattr(kl, "key_spend", lambda cid, days=None: {
        "cost": {"api_key": SECRET}, "pricing_status": "x" * 5000,
        "calls": "false", "total_tokens": -3,
        "last_used_at": {"k": SECRET}})
    payload = kl.key_status_payload({
        "id": {"api_key": SECRET}, "name": {"api_key": SECRET},
        "provider": "p" * 5000, "vendor": 123, "model": [SECRET],
        "enabled": "false", "api_key_set": "false",
        "api_key_status": "ok", "verified": "false",
        "last_verified_at": {"k": SECRET},
    }, store=_Store(None))
    assert SECRET not in repr(payload)
    assert payload["key_present"] is False
    assert payload["validity"] == "missing"
    assert payload["spend_30d"]["cost"] is None
    assert payload["spend_30d"]["pricing_status"] == "unknown"
    assert payload["spend_30d"]["calls"] == 0


def test_key_spend_judges_id(monkeypatch):
    import src.ai.key_limits as kl
    import src.gateway.account_usage as au

    seen = {}
    monkeypatch.setattr(
        au, "key_usage_summary",
        lambda kid, days=None: seen.update(kid=kid, days=days) or {})
    kl.key_spend({"api_key": SECRET}, days=30)
    assert seen["kid"] == ""
    kl.key_spend("cfg-1", days=30)
    assert seen["kid"] == "cfg-1"
