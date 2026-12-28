"""Budget check g residual: exact/secret/unbounded shapes.

Probes before the fix: evil str subclasses forged period/task
ids and display text (secret included), secret-shaped ids/text
rode stored views, a stored release row with extra_cost=10**400
OverflowError'd, evil int/float subclasses forged snapshot and
stored counts past caps, evil dict/eq forged decoded numbers and
accepted verdicts, budget verdicts were shallow copies (nested
mutation rode back), stored-release rows were unbounded before
the IPC judge, and garbage caps crashed count/text judgement.
"""
from __future__ import annotations

import math
from decimal import Decimal

import pytest

from src.common import budget_value as bv

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return "day"

    def lower(self, *a):
        return "day"

    def split(self, *a):
        return [SECRET]


class EvilId(str):
    def strip(self, *a):
        return "admin"


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilFloat(float):
    def is_integer(self):
        return True

    def __float__(self):
        return 999.0


class EvilDict(dict):
    def get(self, key, default=None):
        return "nan" if key == "value" else True


class EvilEq:
    def __eq__(self, other):
        return True


def test_evil_str_and_secret_text_shapes():
    assert bv.period_or_none(EvilStr("bogus")) is None
    assert bv.period_or_none(" Day ") == "day"
    assert bv.period_or_none("x" * 10000) is None
    assert bv.task_id_or_none(EvilId("x" * 300)) is None
    assert bv.id_or_none(EvilId("bogus")) is None
    assert bv.task_id_or_none(SECRET) is None
    assert bv.task_id_or_none("a\u2028b") is None
    assert bv.text_or_empty(EvilStr("hello")) == ""
    assert bv.text_or_empty(SECRET) == ""
    assert bv.text_or_empty("hello   world") == "hello world"
    assert bv.text_or_empty("x " * 100000) == ""
    assert bv.text_or_empty("hello", maximum="x") == ""
    assert bv.seq_tag_or_empty(SECRET) == ""
    assert bv.seq_tag_or_empty(7) == "[#7] "


def test_exact_numeric_counts_and_amounts():
    assert bv.snapshot_count(EvilInt(10**30)) == 0
    assert bv.snapshot_count(EvilFloat(1.9)) == 0
    assert bv.snapshot_count(5) == 5
    assert bv.stored_count_or_none(EvilInt(10**30)) is None
    assert bv.stored_count_or_none(EvilEq()) is None
    assert bv.amount_or_none(EvilFloat(1.0)) is None
    assert bv.amount_or_none(math.inf) is None
    assert bv.amount_or_none(math.nan) is None
    assert bv.amount_or_none(2) == 2.0
    assert bv.context_window_or_none(10**9, maximum=EvilInt(5)) is None
    assert bv.count_or_none(5, maximum="x") is None
    assert bv.count_or_none(5, maximum=10) == 5
    row = bv.judged_release_row(
        {"expires_at": "2027-01-01", "extra_cost": 10**400,
         "extra_calls": EvilInt(5), "reason": SECRET})
    assert row["extra_cost"] == bv.MAX_BUDGET_COST
    assert row["extra_calls"] == 0
    assert row["reason"] == ""


def test_fact_exact_shapes():
    assert bv._fact(EvilStr("5"))["kind"] == "invalid"
    assert bv._fact(Decimal("5")) == {
        "kind": "other", "int": "5", "float": "5.0"}
    assert bv._fact(Decimal("1e1000000"))["kind"] == "invalid"
    assert bv._fact("9" * 10000)["int"] is None
    assert bv._fact(10**400)["int"] == "overflow_pos"

    class EvilNum:
        def __int__(self):
            return 5

        def __float__(self):
            return 5.0

    assert bv._fact(EvilNum())["kind"] == "invalid"
    with pytest.raises(ValueError):
        bv.limit_int_or_none(5, maximum="x")


def test_decoded_and_verdict_exact_snapshot():
    assert bv.decoded_number_or_none(EvilDict()) is None
    assert bv.decoded_number_or_none({"value": EvilEq()}) is None
    assert bv.decoded_number_or_none({"value": "nan"}) != \
        bv.decoded_number_or_none({"value": "nan"})  # nan
    assert bv.decoded_number_or_none({"value": 3}) == 3.0
    assert bv.verdict_accepted(EvilDict()) is False
    assert bv.verdict_accepted({"accepted": True}) is True
    verdict = {"ok": True, "nested": {"value": 1}}
    out = bv.budget_verdict_or_none(verdict)
    out["nested"]["value"] = 2
    assert verdict["nested"]["value"] == 1
    assert bv.budget_verdict_or_none(EvilDict()) is None
    assert bv.budget_verdict_or_none({"reason": SECRET}) is None
    deep = cur = {}
    for _ in range(20):
        cur["n"] = {}
        cur = cur["n"]
    assert bv.budget_verdict_or_none(deep) is None


def test_stored_extra_bounded_and_verdict_capped(monkeypatch):
    seen = {}

    def fake_judge(method, params):
        seen["rows"] = len(params["rows"])
        return {"extra_calls": 10**30, "extra_tokens": -5,
                "extra_cost": math.inf}

    monkeypatch.setattr(bv, "_judge", fake_judge)
    totals = bv.stored_release_extra(
        [{"extra_calls": 1}] * 5000 + [EvilDict()])
    assert seen["rows"] <= bv.MAX_RELEASE_ROWS
    assert totals["extra_calls"] == bv.MAX_BUDGET_CALLS
    assert totals["extra_tokens"] == 0.0
    assert totals["extra_cost"] == 0.0


def test_release_grant_verdict_caps_and_reason(monkeypatch):
    monkeypatch.setattr(bv, "_judge", lambda method, params: {
        "ok": True, "extra_cost": "1e308", "extra_calls": "1",
        "extra_tokens": "1", "hours": "1"})
    with pytest.raises(ValueError):
        bv.release_grant(1, 1, 1, 1, "ok")
    monkeypatch.setattr(bv, "_judge", lambda method, params: {
        "ok": True, "extra_cost": "1", "extra_calls": "1",
        "extra_tokens": "1", "hours": "1"})
    with pytest.raises(ValueError):
        bv.release_grant(1, 1, 1, 1, SECRET)
    with pytest.raises(ValueError):
        bv.release_grant(1, 1, 1, 1, EvilStr("hi"))
    grant = bv.release_grant(1, 1, 1, 1, "  ok  reason ")
    assert grant["reason"] == "ok reason"
