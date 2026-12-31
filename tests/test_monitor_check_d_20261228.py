"""monitor-check-d: shadow/evil/garbage-default residual."""
import enum
import math

from src.common import monitor_value as m


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")


class EvilInt(int):
    def __float__(self):
        raise RuntimeError("hook")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("hook")


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("hook")

    def items(self):
        raise RuntimeError("hook")

    def values(self):
        raise RuntimeError("hook")


class Status(enum.Enum):
    OK = "ok"
    BAD = "bad"


def test_evil_containers_and_numbers_never_run_hooks():
    assert m.clean_text_or_none(EvilStr("x")) is None
    assert m.samples(EvilList([1])) == []
    assert m.samples([EvilInt(1), 2]) == [2.0]
    assert m.nonneg_samples([EvilInt(1)]) is None
    assert m.surge_count_or_none(EvilInt(1)) is None
    assert m.patrol_goals(EvilList([{}])) == []
    assert m.patrol_goals(EvilDict(a={})) == []
    assert m.clean_patrol_state(EvilDict(bots={})) == {"bots": {}}
    assert m.enum_or(EvilStr("ok"), Status, Status.BAD) is Status.BAD


def test_shadow_identity_one_spelling():
    assert m.health_name("ｄｂ") == "db"
    assert m.patrol_id("ｂ1") == "b1"
    assert m.patrol_id("аlice") == ""
    assert m.patrol_id("!!!") == ""
    assert m.patrol_id("global_legacy") == ""
    assert m.patrol_id("sk-" + "a" * 30) == ""
    assert m.patrol_id("café") == "café"
    assert m.patrol_verdict("ｏｋ", ("ok",)) == "ok"
    assert m.enum_or("ｏｋ", Status, Status.BAD) is Status.OK
    state = m.clean_patrol_state({"bots": {
        "b1": {"snapshot": "one"}, "ｂ1": {"snapshot": "two"}}})
    assert state == {"bots": {"b1": {"snapshot": "one"}}}


def test_garbage_defaults_never_ride():
    assert m.threshold_or("x", float("inf")) == 0.0
    assert m.threshold_or("x", -1) == 0.0
    assert m.health_timeout("x", float("nan")) == 5.0
    assert m.health_timeout("x", -1) == 5.0
    assert m.history_size("x", -5) == 100
    assert m.limit_or("x", 10 ** 9) == m.MAX_HISTORY
    assert m.finite_or("x", float("inf")) == 0.0
    assert m.text(None, {"a": 1}) == ""
    assert m.text(None, "fallback") == "fallback"
    assert m.patrol_stall_seconds(10 ** 9, float("nan")) == m.MAX_STALL_SECONDS


def test_negative_zero_normalized():
    for value in (m.finite_or(-0.0), m.ratio_or_none(-0.0),
                  m.nonneg_finite(-0.0), m.samples([-0.0])[0],
                  m.patrol_epoch_or_none(-0.0)):
        assert value == 0.0 and math.copysign(1.0, value) == 1.0


def test_secret_text_never_rides():
    secret = "sk-" + "a" * 30
    assert m.clean_text_or_none(secret) is None
    assert m.health_message("failed " + secret) == ""
    state = m.clean_patrol_state({"bots": {"b1": {"snapshot": secret}}})
    assert state == {"bots": {"b1": {}}}
    tried = m.judged_tried_reports(
        [{"item_id": "b1", "tried": [secret, "restart"]}])
    assert tried == [{"item_id": "b1", "tried": ["restart"]}]
