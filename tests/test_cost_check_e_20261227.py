"""Cost check e guards: cost_value body exact/secret shapes."""
from enum import Enum

from src.common import cost_value as cv

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "daily"

    def lower(self, *a):
        return "daily"


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilFloat(float):
    def __float__(self):
        return 0.5


class EvilDict(dict):
    def get(self, key, default=None):
        return {"tier": "ready", "bots": []}.get(key, default)


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class Provider(Enum):
    OPENAI = "openai"


def test_period_and_policy_name_exact_bounded():
    assert cv.cost_period_or_none(EvilStr("bogus")) is None
    assert cv.cost_period_or_none(" " * 200000 + "daily") is None
    assert cv.cost_period_or_none(" Daily ") == "daily"
    assert cv.cost_optimizer_period_or_none(EvilStr("bogus")) is None
    assert cv.cost_policy_name_or_none(SECRET) is None
    assert cv.cost_policy_name_or_none("x" * 200000) is None
    assert cv.cost_policy_name_or_none("a\u202eb") is None
    assert cv.cost_policy_name_or_none("budget-1") == "budget-1"


def test_label_secret_and_subclass_refuse():
    assert cv.cost_label_or_none(SECRET, 200) is None
    assert cv.cost_label_or_none(EvilStr("model-x"), 200) is None
    assert cv.cost_label_or_none(" " * 200000 + "m", 200) is None
    assert cv.cost_label_or_none("model-x", 200) == "model-x"
    assert cv.cost_provider_or_none(SECRET, Provider) is None
    assert cv.cost_provider_or_none("openai", Provider) is Provider.OPENAI
    assert cv.cost_anomaly_actor_or_empty(SECRET) == ""


def test_numeric_exact_types():
    assert cv.cost_count_or_none(EvilInt(10**30)) is None
    assert cv.cost_count_or_none(5, minimum=EvilInt(10)) is None
    assert cv.cost_count_or_none(5) == 5
    assert cv._cost_cli_money_or_none(EvilFloat(-5)) is None
    assert cv._cost_cli_money_or_none(1.5) == 1.5
    assert cv.cost_money_or_none(EvilFloat(-5)) is None
    assert cv.cost_threshold_or_none(EvilFloat(99)) is None
    fact = cv._fact(EvilInt(5))
    assert fact["kind"] == "invalid"
    assert cv._fact(10**100000)["int"] == "overflow_pos"


def test_anomaly_verdict_exact_and_bounded():
    assert cv.cost_anomaly_verdict_or_none(
        EvilDict(tier="bogus", bots="junk")) is None
    assert cv.cost_anomaly_verdict_or_none(
        {"tier": EvilEq(), "bots": []}) is None
    huge = {"tier": "ready", "bots": [
        {"index": i, "tier": "normal"} for i in range(20000)]}
    assert cv.cost_anomaly_verdict_or_none(huge) is None
    ok = cv.cost_anomaly_verdict_or_none({"tier": "ready", "bots": [
        {"index": 0, "tier": EvilEq(), "judgement_basis": EvilEq()}]})
    assert ok == {"tier": "ready",
                  "bots": {0: {"tier": "insufficient_data"}}}


def test_text_and_views_secret_exact():
    assert cv._cost_text_or_none(SECRET, 2000) is None
    assert cv._cost_text_or_none("a\u202eb", 100) is None
    assert cv._cost_text_or_none("a\ud800b", 100) is None
    assert cv._cost_text_or_none(EvilStr("x"), 100) is None
    assert cv._cost_text_or_none("plain note", 100) == "plain note"

    class Suggestion:
        title = "t"
        description = "d"
        estimated_savings = 1
        category = "compute"
        priority = EvilEq()
        action_items = ["a"]

    assert cv.cost_suggestion_view_or_none(Suggestion()) is None

    class Forecast:
        period = "daily"
        projected_cost = 1
        historical_avg = 1
        trend = EvilEq()
        confidence = 0.5
        basis_points = 3

    assert cv.cost_forecast_view_or_none(Forecast()) is None
    assert cv._cost_cli_stamp_or_none(EvilStr("junk")) is None
