"""bool-check-c guards: shadow/padded spellings + env exact shapes."""
import pytest

from src.common import env_parse as ep
from src.common.bool_value import parse_bool, parse_bool_or_none


def test_shadow_false_never_reads_on():
    for word in ("false\u200b", "f\u200balse", "false\u034f",
                 "false\ufe0f", "\uff46\uff41\uff4c\uff53\uff45",
                 "f\u0430lse", "off\u200b", "disabled\u200b",
                 "0\u200b", "false" + " " * 300, " " * 300 + "false"):
        assert parse_bool_or_none(word) is False, repr(word)
        assert parse_bool(word, True) is False, repr(word)


def test_shadow_true_reads_true_and_garbage_stays_invalid():
    for word in ("true\u200b", "on\u034f", "yes\ufe0f",
                 "\uff54\uff52\uff55\uff45", "1\u200b"):
        assert parse_bool_or_none(word) is True, repr(word)
    assert parse_bool_or_none("banana\u200b") is None
    assert parse_bool_or_none("falsex\u200b") is None
    assert parse_bool("garbage", True) is True


def test_env_flag_shadow_and_padded_false(monkeypatch):
    monkeypatch.setenv("ZZ_BOOL_C", "false\u200b")
    assert ep.env_flag("ZZ_BOOL_C", True) is False
    monkeypatch.setenv("ZZ_BOOL_C", "false" + " " * 70000)
    assert ep.env_flag("ZZ_BOOL_C", True) is False
    monkeypatch.setenv("ZZ_BOOL_C", "true\u200b")
    assert ep.env_flag("ZZ_BOOL_C", False) is True
    assert ep.truthy_in("true\u200b", {"true"}) is True
    assert ep.truthy_in("\uff54\uff52\uff55\uff45", {"true"}) is True
    assert ep.truthy_in("false\u200b", {"true"}) is False


def test_env_exact_bounds_and_suffix(monkeypatch):
    monkeypatch.delenv("ZZ_BOOL_C", raising=False)
    with pytest.raises(ValueError):
        ep.env_interval_seconds("ZZ_BOOL_C", 5.0, 10 ** 400)
    monkeypatch.setenv("ZZ_BOOL_C", "1")
    with pytest.raises(ValueError, match="must be >= 5"):
        ep.env_failfast_int("ZZ_BOOL_C", 1, 5, minimum_suffix="{0}")
    with pytest.raises(ValueError, match="must be >= 5$"):
        ep.env_failfast_int(
            "ZZ_BOOL_C", 1, 5,
            minimum_suffix="{value.__class__.__name__}")
    with pytest.raises(ValueError, match="got 1"):
        ep.env_failfast_int("ZZ_BOOL_C", 1, 5,
                            minimum_suffix="s, got {value}")
    assert ep.env_str("ZZ_BOOL_C_MISSING", "x" * 100000) == ""


def test_hidden_and_first_run_pending_exact():
    from src.ai.fleet_status import _routines_section
    from src.ai.orchestration import _member_facts

    facts, _ids, _pool = _member_facts(
        [{"id": "a", "hidden": "false"}, {"id": "b", "hidden": True}])
    assert facts[0]["hidden"] is False
    assert facts[1]["hidden"] is True

    class Store:
        def list_routines(self, limit=200):
            return [{"id": "r", "enabled": "false",
                     "auto_paused": "false",
                     "first_run_pending": "false"}]
    section = _routines_section(Store())
    assert section["routines"][0]["first_run_pending"] is False
