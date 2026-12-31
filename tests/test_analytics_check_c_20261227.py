"""analytics-check-c guard: shadow/invisible/consistency residual."""
import math

from src.common.analytics_value import (
    analytics_error_name, analytics_result_or_none,
    analytics_rows_or_none, analytics_space_ok,
    analytics_space_or_none, analytics_version)
from src.common.usage_value import usage_analytics_view_or_none

SPLIT = "sk-|" + "a" * 24


def row(**kw):
    d = dict(created_at="2026-01-01", model="gpt", actor="alice",
             space_id="s1", tokens_in=1, tokens_out=1, cost=1.0)
    d.update(kw)
    return d


def test_shadow_identity_one_spelling():
    rows = analytics_rows_or_none([
        row(model="ｇｐｔ"), row(model="gpt\u00a0x"),
        row(model="gpt  x"), row(actor="ａｌｉｃｅ"),
        row(space_id="ｓ１")])
    assert rows[0][1] == "gpt"
    assert rows[1][1] == rows[2][1] == "gpt x"
    assert rows[3][2] == "alice" and rows[4][3] == "s1"
    assert analytics_space_or_none("ｓ１") == "s1"
    # Fullwidth global is the legacy bucket, not a fake Space.
    assert analytics_space_or_none("ｇｌｏｂａｌ") == ""
    assert not analytics_space_ok("ｇｌｏｂａｌ")
    # Pure non-Latin / café / star keep.
    rows = analytics_rows_or_none([row(model="café ★"),
                                   row(actor="Москва")])
    assert rows[0][1] == "café ★" and rows[1][2] == "Москва"


def test_homoglyph_filler_punct_reserved_split_secret():
    bad = ["\u0430lice", "gpt\u2800", "gpt\u3164", "gpt\ufffc",
           "gpt\ufdd0", "gpt\ufffe", "gpt\u034f", "!!!",
           "role:admin", "principal:x", "human:alice",
           "global_legacy", "__unassigned__", SPLIT,
           "s.k.-" + "a" * 24, "sk_-" + "a" * 24]
    for value in bad:
        assert analytics_rows_or_none([row(model=value)])[0][1] == "", value
        assert analytics_rows_or_none([row(actor=value)])[0][2] == "", value
    assert analytics_rows_or_none(
        [row(space_id="global_legacy")])[0][3] == ""
    assert not analytics_space_ok("role:admin")


def test_created_ascii_real_not_future():
    for value in ("2099-01-01", "2026-01-01T99:99:99",
                  "２０２６-01-01", "2026-01-01Tbanana",
                  "2026-02-30"):
        assert analytics_rows_or_none(
            [row(created_at=value)])[0][0] == "", value
    assert analytics_rows_or_none(
        [row(created_at="2026-01-01T01:02:03+00:00")])[0][0]
    # Result daily: shadow date / future date refuse whole.
    assert analytics_result_or_none(
        (1, 2, 1.0, 0, 2.0),
        [("２０２６-01-01", "gpt", 1, 1, 1, 2, 1.0, 0)]) is None
    assert analytics_result_or_none(
        (1, 2, 1.0, 0, 2.0),
        [("2099-01-01", "gpt", 1, 1, 1, 2, 1.0, 0)]) is None


def test_shadow_keys_and_evil_keys():
    class Evil(str):
        def __eq__(self, other):
            raise AssertionError("evil eq ran")
        __hash__ = str.__hash__
    r = {k: v for k, v in row().items() if k != "model"}
    r[Evil("model")] = "gpt"
    assert analytics_rows_or_none([r])[0][1] == "gpt"
    shadow = {k: v for k, v in row().items() if k != "model"}
    shadow["ｍｏｄｅｌ"] = "gpt"
    assert analytics_rows_or_none([shadow])[0][1] == "gpt"
    conflict = row()
    conflict["ｍｏｄｅｌ"] = "other"
    # Conflicting shadow field: row garbage, skipped.
    assert analytics_rows_or_none([conflict]) == []


def test_result_shadow_dup_and_negzero():
    daily = [("2026-01-01", "gpt", 1, 1, 1, 2, 1.0, 0),
             ("2026-01-01", "ｇｐｔ", 1, 1, 1, 2, 1.0, 0)]
    assert analytics_result_or_none((2, 4, 2.0, 0, 2.0), daily) is None
    out = analytics_result_or_none(
        (1, 2, -0.0, 0, -0.0),
        [("2026-01-01", "gpt", 1, 1, 1, 2, -0.0, 0)])
    assert out["cost_known_part"] == 0.0
    assert math.copysign(1, out["cost_known_part"]) > 0
    assert math.copysign(1, out["p95_total_tokens"]) > 0
    assert math.copysign(
        1, out["daily_by_model"][0]["cost_known_part"]) > 0
    assert analytics_rows_or_none([row(cost=-0.0)])[0][6] == 0.0
    assert math.copysign(
        1, analytics_rows_or_none([row(cost=-0.0)])[0][6]) > 0


def test_version_and_error_name_shadow():
    assert analytics_version("１.０") == "1.0"
    for value in ("!!!", "1.0\u2800", SPLIT):
        assert analytics_version(value) == "", value
    name = analytics_error_name(
        type("Ｅｒｒｏｒ", (Exception,), {})())
    assert name == "Error"


def _view(**kw):
    d = dict(engine="duckdb", available=True, calls=1,
             total_tokens=2, cost_known_part=1.0,
             cost_complete=True, p95_total_tokens=2.0,
             daily_by_model=[dict(
                 date="2026-01-01", model="gpt", calls=1,
                 tokens_in=1, tokens_out=1, total_tokens=2,
                 cost_known_part=1.0, cost_complete=True)],
             version="1.0")
    d.update(kw)
    return d


def test_view_shadow_split_secret_conflict():
    view = _view()
    view["daily_by_model"][0]["model"] = "ｇｐｔ"
    out = usage_analytics_view_or_none(view)
    assert out["daily_by_model"][0]["model"] == "gpt"
    assert usage_analytics_view_or_none(
        _view(version=SPLIT)).get("version") != SPLIT
    conflict = _view()
    conflict["ｃａｌｌｓ"] = 999
    assert usage_analytics_view_or_none(conflict) is None
    daily_conflict = _view()
    daily_conflict["daily_by_model"][0]["ｍｏｄｅｌ"] = "evil"
    assert usage_analytics_view_or_none(daily_conflict) is None
    shadow_only = _view()
    shadow_only["ｃａｌｌｓ"] = shadow_only.pop("calls")
    assert usage_analytics_view_or_none(shadow_only)["calls"] == 1
    neg = usage_analytics_view_or_none(_view(
        cost_known_part=-0.0, p95_total_tokens=-0.0,
        daily_by_model=[dict(
            date="2026-01-01", model="gpt", calls=1,
            tokens_in=1, tokens_out=1, total_tokens=2,
            cost_known_part=-0.0, cost_complete=True)]))
    assert math.copysign(1, neg["cost_known_part"]) > 0
    assert math.copysign(1, neg["p95_total_tokens"]) > 0
