"""Money/time judgement TS sole authority (dual316 A)."""
from __future__ import annotations

import pytest

import src.dual_engine.money_time_judgement as contract
from src.common.money_time import (
    Money,
    convert_money,
    format_in_zone,
    parse_utc,
)


@pytest.fixture(autouse=True)
def _resident_core(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_money_format_and_validation():
    assert Money(minor=12345, currency="USD").format() == "USD 123.45"
    assert Money(minor=500, currency="JPY").format() == "JPY 500"
    assert Money(minor=-5, currency="KWD").format() == "KWD -0.005"
    with pytest.raises(ValueError):
        Money(minor=1.5, currency="USD")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Money(minor=True, currency="USD")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Money(minor=100, currency="XXX")


def test_parse_utc_and_zone():
    dt = parse_utc("2026-12-23T10:00:00Z")
    assert dt.isoformat() == "2026-12-23T10:00:00+00:00"
    assert parse_utc("2026-12-23T18:00:00+08:00") == dt
    assert format_in_zone(dt, "Asia/Shanghai") == \
        "2026-12-23 18:00:00 Asia/Shanghai"
    with pytest.raises(ValueError):
        parse_utc("2026-12-23 10:00:00")
    with pytest.raises(ValueError):
        parse_utc("")
    with pytest.raises(ValueError):
        parse_utc("not-a-date")
    with pytest.raises(ValueError):
        format_in_zone(dt, "Not/AZone")


def test_convert_snapshot_rules():
    m = Money(minor=10000, currency="USD")
    snap = {"from": "USD", "to": "CNY", "rate": "7.20",
            "source": "manual", "as_of_utc": "2026-12-23T09:00:00Z"}
    out = convert_money(m, "CNY", snap,
                        now_utc="2026-12-23T10:00:00Z",
                        max_age_seconds=86400)
    assert out == Money(minor=72000, currency="CNY")
    assert out.format() == "CNY 720.00"
    for bad in ({**snap, "source": ""}, {**snap, "to": "EUR"},
                {**snap, "rate": "0"}, {**snap, "rate": "x"}):
        with pytest.raises(ValueError):
            convert_money(m, "CNY", bad,
                          now_utc="2026-12-23T10:00:00Z",
                          max_age_seconds=86400)
    with pytest.raises(ValueError):
        convert_money(m, "CNY", snap,
                      now_utc="2026-12-25T10:00:00Z",
                      max_age_seconds=86400)
    with pytest.raises(ValueError):
        convert_money(m, "XXX", snap,
                      now_utc="2026-12-23T10:00:00Z",
                      max_age_seconds=86400)


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        Money(minor=100, currency="USD")
    with pytest.raises(RuntimeError):
        parse_utc("2026-12-23T10:00:00Z")
