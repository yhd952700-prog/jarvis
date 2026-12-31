"""Audit-monetise wiring65: currency-convert (CurrencyConverter) entry.

CurrencyConverter (Apache-2.0) single exit src.common.currency_convert
was library-layer only (patrol106 installed it, Hughes cannot click
it). Priority useful batch from the 155 countdown (given 3 /
restricted 19 / pending 133): paste an amount, options from/to/date
convert at the ECB historical rate -- quoting FX Hughes uses daily.
The date is required: embedded ECB data ends 2026-11-23 and a no-date
call would silently masquerade the latest embedded rate as current.
Empty/garbage amount, missing or bad currency codes, missing/bad/
out-of-bounds date and extra options fail closed 400; a missing
library is an honest 503 upstream, never a fake result.
"""
import random

import pytest

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_currency_convert_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "currency-convert" in tools
    tool = tools["currency-convert"]
    assert tool["library"] == "CurrencyConverter"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 80
    assert tool["frontend_entry"]["example_text"]


def test_currency_convert_runs_blind_and_fails_closed():
    pytest.importorskip("currency_converter")
    from src.common.currency_convert import convert_currency

    ok = run_tool("currency-convert", TextToolRunRequest(
        text="100", options={"from": "USD", "to": "CNY",
                             "date": "2026-11-20"}))
    assert ok["result"]["converted"] == convert_currency(
        100, "USD", "CNY", "2026-11-20")
    assert ok["result"]["from"] == "USD"
    assert ok["result"]["to"] == "CNY"
    assert ok["result"]["date"] == "2026-11-20"

    rng = random.Random(65)
    pairs = [("USD", "CNY"), ("EUR", "USD"), ("GBP", "JPY"),
             ("CNY", "HKD"), ("AUD", "EUR")]
    for _ in range(50):
        src, dst = pairs[rng.randrange(len(pairs))]
        amount = round(rng.uniform(0, 100000), 2)
        day = f"20{rng.randint(10, 25)}-{rng.randint(1, 12):02d}-15"
        expected = convert_currency(amount, src, dst, day)
        if expected is None:
            # Weekend/holiday: no ECB rate that day, entry must 400
            # rather than invent a rate -- zero disagreement either way.
            from fastapi import HTTPException
            with pytest.raises(HTTPException) as excinfo:
                run_tool("currency-convert", TextToolRunRequest(
                    text=str(amount), options={"from": src, "to": dst,
                                               "date": day}))
            assert excinfo.value.status_code == 400
            continue
        got = run_tool("currency-convert", TextToolRunRequest(
            text=str(amount), options={"from": src, "to": dst,
                                       "date": day}))
        assert got["result"]["converted"] == expected

    from fastapi import HTTPException
    good = {"from": "USD", "to": "CNY", "date": "2026-11-20"}
    for bad_text, bad_options in [
        ("", good),
        ("abc", good),
        ("-5", good),
        ("nan", good),
        ("inf", good),
        ("100", {}),
        ("100", {"from": "USD", "to": "CNY"}),
        ("100", {"from": "US", "to": "CNY", "date": "2026-11-20"}),
        ("100", {"from": "USD", "to": "XXX", "date": "2026-11-20"}),
        ("100", {"from": "USD", "to": "CNY", "date": "not-a-date"}),
        ("100", {"from": "USD", "to": "CNY", "date": "1990-01-01"}),
        ("100", {"from": "USD", "to": "CNY", "date": 20261120}),
        ("100", {**good, "extra": True}),
    ]:
        with pytest.raises(HTTPException) as excinfo:
            run_tool("currency-convert", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert excinfo.value.status_code == 400
