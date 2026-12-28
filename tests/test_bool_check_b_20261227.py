"""bool-check-b guards: residual exact/secret/unbounded bool shapes."""

import pytest

from src.common import env_parse as ep
from src.common.filter_value import (
    enum_filter, normalize_filter_text, parse_bool_filter,
    split_filter_list)


def test_filter_bool_garbage_default_never_truthy():
    assert parse_bool_filter("garbage", "false") is None
    assert parse_bool_filter(None, ["x"]) is None
    assert parse_bool_filter("false", True) is False
    assert parse_bool_filter("garbage", True) is True


def test_filter_text_exact_shapes():
    class EvilInt(int):
        def __str__(self):
            return "secret-shaped"
    with pytest.raises(ValueError):
        normalize_filter_text(EvilInt(3))
    with pytest.raises(ValueError):
        normalize_filter_text(10 ** 5000)
    class EvilStr(str):
        def strip(self):
            return "secret-shaped"
    with pytest.raises(ValueError):
        normalize_filter_text(EvilStr("hello"))
    assert normalize_filter_text(" hi ") == "hi"
    assert normalize_filter_text(42) == "42"


def test_enum_and_split_exact_bounded():
    class EvilList(list):
        def __iter__(self):
            return iter(["pending"])
    with pytest.raises(ValueError):
        enum_filter("pending", EvilList(["done"]))
    class EvilCand(str):
        def casefold(self):
            return "pending"
    with pytest.raises(ValueError):
        enum_filter("pending", [EvilCand("done")])
    assert enum_filter(" Pending ", ["pending", "done"]) == "pending"
    assert split_filter_list(EvilList(["a"])) == []
    class EvilItem(str):
        def strip(self):
            return "secret-shaped"
    assert split_filter_list([EvilItem("a"), "b"]) == ["b"]
    class EvilCap(int):
        def __lt__(self, other):
            return False
    assert split_filter_list(["a", "b"], cap=EvilCap(1)) == ["a", "b"][:50]
    assert split_filter_list(",".join(["x"] * 200000)) == ["x"]


def test_env_parse_exact_defaults_and_bounds(monkeypatch):
    monkeypatch.delenv("ZZ_BOOL_X", raising=False)
    assert ep.env_str("ZZ_BOOL_X", ["secret"]) == ""
    assert ep.env_float("ZZ_BOOL_X", float("nan")) == 0.0
    assert ep.env_float("ZZ_BOOL_X", "false") == 0.0
    assert ep.env_hour("ZZ_BOOL_X", 99) == 0
    assert ep.env_positive_float("ZZ_BOOL_X", -5) == 1.0
    assert ep.env_clamped_float("ZZ_BOOL_X", float("nan"), 1.0) == 1.0
    assert ep.env_flag(["x"]) is False
    class EvilNum(int):
        def __lt__(self, other):
            raise AssertionError("hook")
        def __gt__(self, other):
            raise AssertionError("hook")
    assert ep.env_int("ZZ_BOOL_X", EvilNum(5), minimum=EvilNum(10),
                      clamp_default=True) == 0
    monkeypatch.setenv("ZZ_BOOL_X", "5")
    with pytest.raises(ValueError):
        ep.env_interval_seconds("ZZ_BOOL_X", 10.0, float("nan"))
    with pytest.raises(ValueError):
        ep.env_failfast_int("ZZ_BOOL_X", 1, EvilNum(100))
    monkeypatch.setenv("ZZ_BOOL_X", "9" * 100000)
    assert ep.env_int("ZZ_BOOL_X", 7) == 7


def test_account_settings_bool_not_coerced(monkeypatch):
    from src.gateway import a2a
    state = {"settings": {"acct": {
        "daily_digest_enabled": "false",
        "cost_routing_enabled": "false"}}}
    monkeypatch.setattr(a2a, "load_state", lambda: state)
    got = a2a.get_account_settings("acct")
    assert got["daily_digest_enabled"] is False
    assert got["cost_routing_enabled"] is False
    monkeypatch.setattr(a2a, "save_state", lambda s: None)
    with pytest.raises(ValueError):
        a2a.set_account_settings("acct", cost_routing_enabled="banana")
    out = a2a.set_account_settings("acct", cost_routing_enabled="false")
    assert out["cost_routing_enabled"] is False
