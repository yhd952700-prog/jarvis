"""exchange-check 2026-12-27: residual exact/secret/bounded
FX shapes. exchange-sweep (same-currency rate, rate band,
max_age) and money-check (exact snapshot/money/source secret,
rate exponent, verdict reconciliation) are not redone.

Residuals pinned: a bidi/control/surrogate or huge-padded
snapshot source counted as provenance; TS facts took a
100k-digit minor and a huge-padded rate, echoed a huge
currency, and let a non-string space claim pass the guard;
the Python contract crashed on unhashable method and
non-mapping response/error/outcome, echoed secret method /
error / exception text, stringified a container space into
the envelope, and let secret extra params ride IPC.
"""
from __future__ import annotations

import os

import pytest

import src.dual_engine.money_time_judgement as contract
from src.common.money_time import Money, convert_money

NOW = "2026-12-23T10:00:00Z"
SNAP = {"from": "USD", "to": "CNY", "rate": "7.20",
        "source": "manual", "as_of_utc": "2026-12-23T09:00:00Z"}
SECRET = "sk-" + "a" * 40


@pytest.fixture(autouse=True)
def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def _convert(snap, to="CNY", **kw):
    kw.setdefault("now_utc", NOW)
    kw.setdefault("max_age_seconds", 86400)
    return convert_money(Money(minor=10000, currency="USD"),
                         to, snap, **kw)


def test_source_must_be_bounded_plain_text():
    for source in ("manual\u202eevil", "manual\nFAKE LOG",
                   "manual\x00x", "manual\ud800",
                   " " * 200000 + "manual", "manual" + " " * 300):
        with pytest.raises(ValueError):
            _convert({**SNAP, "source": source})
    # Ordinary provenance text still converts.
    assert _convert({**SNAP, "source": "ECB daily"}).minor == 72000
    assert _convert({**SNAP, "source": " manual "}).minor == 72000


def _facts(**over):
    facts = {
        "minor": "10000", "from_currency": "USD",
        "to_currency": "CNY", "snapshot_from": "USD",
        "snapshot_to": "CNY", "has_source": True,
        "as_of_state": "ok", "as_of_us": 0,
        "now_state": "ok", "now_us": 0,
        "max_age_seconds": 86400, "rate_parse_ok": True,
        "rate": "7.2",
    }
    facts.update(over)
    return facts


def test_ts_facts_bounded_and_no_echo():
    judge = contract.judge
    with pytest.raises(Exception):
        judge("convert", contract.GLOBAL_SPACE,
              _facts(minor="9" * 100000))
    with pytest.raises(Exception):
        judge("convert", contract.GLOBAL_SPACE,
              _facts(rate=" " * 100000 + "7.2"))
    with pytest.raises(Exception):
        judge("convert", contract.GLOBAL_SPACE,
              _facts(space_id=["other_space"]))
    for currency in (SECRET, "A" * 100000):
        with pytest.raises(Exception) as exc:
            judge("convert", contract.GLOBAL_SPACE,
                  _facts(to_currency=currency,
                         snapshot_to=currency))
        assert SECRET not in str(exc.value)
        assert len(str(exc.value)) < 200
    assert judge("convert", contract.GLOBAL_SPACE,
                 _facts())["minor"] == "72000"


def test_contract_envelope_judged_no_echo():
    with pytest.raises(contract.MoneyTimeContractError):
        contract.build_request(["convert"], "global_legacy", {})
    with pytest.raises(contract.MoneyTimeContractError) as exc:
        contract.build_request(SECRET, "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(Exception):
        contract.build_request("convert", SECRET, {})
    with pytest.raises(Exception):
        contract.build_request("convert", "x" * 100000, {})
    with pytest.raises(contract.MoneyTimeContractError):
        contract.build_request("convert", "global_legacy", "junk")
    req = contract.build_request(
        "convert", "global_legacy",
        {"minor": "10000", "note": SECRET, "api_key": SECRET})
    assert SECRET not in repr(req)
    assert req["params"] == {"minor": "10000"}

    class EvilObj:
        def __str__(self):
            return SECRET

    assert contract.envelope_space_id(EvilObj()) == \
        contract.GLOBAL_SPACE
    assert contract.envelope_space_id("x" * 100000) == \
        contract.GLOBAL_SPACE
    assert contract.envelope_space_id(SECRET) == \
        contract.GLOBAL_SPACE
    assert contract.envelope_space_id("space-1") == "space-1"


def test_contract_unwrap_and_transport_fail_closed():
    class EvilDict(dict):
        def get(self, key, default=None):
            return True if key == "ok" else {"minor": "999"}

    for response in (EvilDict(), ["ok"], None,
                     {"ok": False, "error": SECRET},
                     {"ok": False, "error": {
                         "name": SECRET, "message": SECRET,
                         "reason": "x"}}):
        with pytest.raises(contract.MoneyTimeContractError) as exc:
            contract.unwrap_response(response)
        assert SECRET not in str(exc.value)
    # True TS refusal stays typed.
    with pytest.raises(contract.MoneyTimeRefusalError):
        contract.unwrap_response({"ok": False, "error": {
            "name": "MoneyTimeCoreError", "reason": "bad_rate",
            "message": "bad fx rate", "params": {}}})
    assert contract.unwrap_response(
        {"ok": True, "result": {"minor": "1"}}) == {"minor": "1"}

    captured = {}

    def cap_transport(request):
        captured.update(request)
        return {"ok": True, "result": {"minor": "72000"}}

    contract.MoneyTimeClient(cap_transport).call(
        "convert", "global_legacy", {"note": SECRET})
    assert SECRET not in repr(captured)

    def boom_transport(request):
        raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        contract.MoneyTimeClient(boom_transport).call(
            "convert", "global_legacy", {})
    assert SECRET not in str(exc.value)

    class BadSidecar:
        def call(self, *args, **kwargs):
            return ["x"]

    with pytest.raises(Exception):
        contract.sidecar_transport(BadSidecar())(
            {"space_id": "global_legacy", "method": "convert",
             "params": {}})

    class BoomSidecar:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        contract.sidecar_transport(BoomSidecar())(
            {"space_id": "global_legacy", "method": "convert",
             "params": {}})
    assert SECRET not in str(exc.value)
    # Garbage envelope never touches the sidecar.
    calls = []

    class CountingSidecar:
        def call(self, *args, **kwargs):
            calls.append(args)
            return {"outcome": {}}

    with pytest.raises(Exception):
        contract.sidecar_transport(CountingSidecar())(
            {"space_id": SECRET, "method": "convert",
             "params": {"note": SECRET}})
    assert calls == []


def test_registration_doc_present():
    root = os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))
    assert os.path.exists(os.path.join(
        root, "docs/EXCHANGE-CHECK-20261227.md"))
