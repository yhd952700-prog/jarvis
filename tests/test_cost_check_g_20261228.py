import math
from enum import Enum
from src.common import cost_value as cv

class P(Enum):
    OPENAI = "openai"

def test_policy_name_one_identity():
    assert cv.cost_policy_name_or_none("ｂｕｄｇｅｔ") == "budget"
    assert cv.cost_policy_name_or_none("  budget  ") == "budget"
    assert cv.cost_policy_name_or_none("my\u00a0budget") == "my budget"
    assert cv.cost_policy_name_or_none("budgеt") is None
    assert cv.cost_policy_name_or_none("budget\u20d0") is None
    assert cv.cost_policy_name_or_none("!!!") is None
    assert cv.cost_policy_name_or_none("café 团队") == "café 团队"

def test_reserved_placeholder_labels_refuse():
    for v in ("null", "none", "undefined", "n/a", "ＮＵＬＬ", "global_legacy"):
        assert cv.cost_label_or_none(v, 128) is None, v
        assert cv.cost_policy_name_or_none(v) is None, v
        assert cv.cost_provider_or_none(v, P) is None, v
    assert cv.cost_label_or_none("null corp", 128) == "null corp"

def test_period_fullwidth_reads_true():
    assert cv.cost_period_or_none("ｄａｉｌｙ") == "daily"
    assert cv.cost_optimizer_period_or_none("ｙｅａｒｌｙ") == "yearly"
    assert cv.cost_period_or_none("dаily") is None

def test_provider_label_canonical():
    assert cv.cost_provider_label("ｏｐｅｎａｉ") == "openai"
    assert cv.cost_provider_label("  openai  ") == "openai"
    assert cv.cost_provider_label("оpenai") == ""
    assert cv.cost_provider_label("!!!") == ""
    assert cv.cost_provider_label("null") == ""
    assert cv.cost_provider_label(P.OPENAI) == "openai"

def test_text_invisible_filler_and_verdict_shadow_keys():
    assert cv._cost_text_or_none("hello\u20d0", 2000) is None
    assert cv._cost_text_or_none("hello\ufe0f", 2000) is None
    assert cv._cost_text_or_none("hello\u034f", 2000) is None
    assert cv._cost_text_or_none("café 说明", 2000) == "café 说明"
    assert cv.cost_anomaly_verdict_or_none(
        {"tier": "ready", "ｔｉｅｒ": "degraded", "bots": []}) is None
    assert cv.cost_anomaly_verdict_or_none(
        {"tier": "ready", "bots": [], "ｂｏｔｓ": []}) is None
    v = cv.cost_anomaly_verdict_or_none({"tier": "ready", "bots": [
        {"index": 0, "tier": "normal", "ｔｉｅｒ": "anomaly"}]})
    assert v is None or not v["bots"] or v["bots"][0]["tier"] == "insufficient_data"

def test_cli_money_negative_zero_normalised():
    v = cv._cost_cli_money_or_none(-0.0)
    assert v == 0.0 and math.copysign(1.0, v) == 1.0
