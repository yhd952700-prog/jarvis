"""Patrol takeover106: CurrencyConverter historical FX single-exit guard."""
from datetime import date

from src.common.currency_convert import convert_currency, currency_bounds


def test_convert_historical_explicit_date():
    out = convert_currency(100, "USD", "EUR", on=date(2026, 11, 20))
    assert out is not None and 50 < out < 150
    out2 = convert_currency("100", "usd", "cny", on="2026-11-20")
    assert out2 is not None and 500 < out2 < 900


def test_bounds_reported_not_faked_current():
    b = currency_bounds("USD")
    assert b is not None and b[0].year == 1999 and b[1] >= date(2026, 1, 1)
    assert currency_bounds("XXX") is None


def test_garbage_fail_closed():
    for args in [(None,"USD","EUR"), (100,None,"EUR"), (100,"USD",None),
                 (-5,"USD","EUR"), (True,"USD","EUR"), ("x","USD","EUR"),
                 (100,"USD","XXX"), (100,"US","EUR"), (100,"USD","EUR")]:
        kw = {} if args == (100,"USD","EUR") else {"on": date(2026,11,20)}
        assert convert_currency(*args, **kw) is None
    # stale/out-of-bounds date never silently uses latest rate
    assert convert_currency(100,"USD","EUR",on=date(1990,1,1)) is None
    assert convert_currency(100,"USD","EUR",on="not-a-date") is None
