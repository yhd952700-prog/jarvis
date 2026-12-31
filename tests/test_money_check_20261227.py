"""money-check 2026-12-27: exact/secret/bounded money shapes."""
from decimal import Decimal

import pytest

import src.dual_engine.money_amount_judgement as amount_contract
import src.dual_engine.money_time_judgement as time_contract
from src.common.money_amount import finite_nonnegative, finite_positive
from src.common.money_time import Money, convert_money, format_in_zone, parse_utc


@pytest.fixture(autouse=True)
def _resident(monkeypatch):
    monkeypatch.setattr(amount_contract, "default_client",
                        lambda: amount_contract.resident_test_client())
    monkeypatch.setattr(time_contract, "default_client",
                        lambda: time_contract.resident_test_client())


class EvilFloat(float):
    def __float__(self):
        return 999.0


class EvilObj:
    def __float__(self):
        return 777.0


class EvilStr(str):
    def __float__(self):
        return 555.0


class EvilInt(int):
    def __float__(self):
        return 444.0

    def __str__(self):
        return "99900"


def test_amount_exact_types_and_ascii_strings():
    assert finite_nonnegative(EvilFloat(1.0)) is None
    assert finite_nonnegative(EvilObj()) is None
    assert finite_nonnegative(EvilStr("x")) is None
    assert finite_nonnegative(EvilInt(1)) is None
    assert finite_nonnegative("1_000") is None
    assert finite_nonnegative("١٢٣") is None
    assert finite_nonnegative("9" * 200000) is None
    assert finite_nonnegative(Decimal("9" * 200000)) is None
    # Existing contract preserved.
    assert finite_nonnegative(" 1.5 ") == 1.5
    assert finite_nonnegative(Decimal("2.5")) == 2.5
    assert finite_nonnegative(1e308) == 1e308
    assert finite_positive("0.01") == 0.01


def test_amount_verdict_tamper_fail_closed(monkeypatch):
    class FakeClient:
        def __init__(self, verdict):
            self.v = verdict

        def call(self, method, space, params=None):
            return self.v

    class EvilDict(dict):
        def get(self, k, d=None):
            return "123" if k == "amount" else d

    for verdict in ({"amount": "nan"}, {"amount": "inf"},
                    {"amount": "-5"}, {"amount": "999"},
                    {"amount": "1_0"}, EvilDict(),
                    {"amount": EvilStr("1")}):
        monkeypatch.setattr(amount_contract, "default_client",
                            lambda v=verdict: FakeClient(v))
        assert finite_nonnegative(1) is None
        assert finite_positive(1) is None


def test_money_exact_minor_currency_and_bounded():
    with pytest.raises(ValueError):
        Money(minor=EvilInt(1), currency="USD")
    with pytest.raises(ValueError):
        Money(minor=10**5000, currency="USD")
    with pytest.raises(ValueError):
        Money(minor=100, currency=EvilStr("USD"))
    with pytest.raises(ValueError) as exc:
        Money(minor=100, currency="sk-" + "a" * 40)
    assert "sk-" not in str(exc.value)
    assert Money(minor=12345, currency="USD").format() == "USD 123.45"
    tampered = Money(minor=100, currency="USD")
    object.__setattr__(tampered, "minor", 99900)
    with pytest.raises(ValueError):
        tampered.format()


def test_time_error_echo_bounded_and_exact():
    with pytest.raises(ValueError) as exc:
        parse_utc("9" * 200000)
    assert len(str(exc.value)) < 200
    with pytest.raises(ValueError):
        parse_utc(EvilStr("2026-12-23T10:00:00Z"))
    dt = parse_utc("2026-12-23T10:00:00Z")
    with pytest.raises(ValueError) as exc2:
        format_in_zone(dt, "sk-" + "a" * 40)
    assert "sk-" not in str(exc2.value)
    assert format_in_zone(dt, "Asia/Shanghai") == \
        "2026-12-23 18:00:00 Asia/Shanghai"


def test_convert_exact_snapshot_money_and_rate():
    m = Money(minor=10000, currency="USD")
    snap = {"from": "USD", "to": "CNY", "rate": "7.20",
            "source": "manual", "as_of_utc": "2026-12-23T09:00:00Z"}
    kw = dict(now_utc="2026-12-23T10:00:00Z", max_age_seconds=86400)

    class EvilDict(dict):
        def get(self, k, d=None):
            return snap.get(k, d)

    class EvilMoney:
        minor = 10000
        currency = "USD"

    with pytest.raises(ValueError):
        convert_money(m, "CNY", EvilDict(), **kw)
    with pytest.raises(ValueError):
        convert_money(EvilMoney(), "CNY", snap, **kw)
    with pytest.raises(ValueError):
        convert_money(m, "CNY", {**snap, "rate": Decimal("1e999999")}, **kw)
    with pytest.raises(ValueError):
        convert_money(m, "CNY", {**snap, "source": "sk-" + "a" * 40}, **kw)
    with pytest.raises(ValueError):
        convert_money(m, EvilStr("CNY"), snap, **kw)
    assert convert_money(m, "CNY", snap, **kw) == Money(
        minor=72000, currency="CNY")
