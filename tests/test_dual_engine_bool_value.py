"""Bool value judgement TS sole authority (dual330 A)."""
from __future__ import annotations

import math
from decimal import Decimal

import src.dual_engine.bool_value_judgement as contract
from src.common.bool_value import parse_bool, parse_bool_or_none


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_true_verdicts(monkeypatch):
    _resident(monkeypatch)
    for value in (True, 1, 1.0, "1", "true", " TRUE ",
                  "yes", "on", "enable", "Enabled"):
        assert parse_bool_or_none(value) is True, value
        assert parse_bool(value) is True, value


def test_false_verdicts(monkeypatch):
    _resident(monkeypatch)
    # The trap: "false" must never read as True.
    for value in (False, 0, 0.0, -0.0, "0", "false",
                  " False ", "no", "off", "disable",
                  "DISABLED"):
        assert parse_bool_or_none(value) is False, value
        assert parse_bool(value, True) is False, value


def test_invalid_lands_on_default(monkeypatch):
    _resident(monkeypatch)
    for value in (None, 2, -1, 0.5, math.nan, math.inf,
                  -math.inf, "", "maybe", "truthy", [],
                  {}, Decimal("1"), 10**400):
        assert parse_bool_or_none(value) is None, value
        assert parse_bool(value) is False, value
        assert parse_bool(value, True) is True, value


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    # Never a fabricated verdict without the core:
    # safety sites (default False) stay off,
    # approval sites (default True) stay gated.
    assert parse_bool_or_none("true") is None
    assert parse_bool("true") is False
    assert parse_bool("false", True) is True
