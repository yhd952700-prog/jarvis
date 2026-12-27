import math
import pytest

# 登记 docs/PRICE-SWEEP-20261226.md


def test_model_price_authority():
    from src.common.price_value import model_price_per_1m_or_none as f
    assert f({"input_per_1m": 1.0, "output_per_1m": 2.0}) == 3.0
    # per-1k normalized to per-1m, duplicate dimension not summed
    assert f({"input_per_1m": 1.0, "input_per_1k": 0.001}) == 1.0
    assert f({"input_per_1k": 0.001, "output_per_1k": 0.002}) == 3.0
    assert f({"per_1k": 0.002}) == 2.0
    for bad in ({"input_per_1m": True}, {"input_per_1m": math.nan},
                {"input_per_1m": math.inf}, {"input_per_1m": -1},
                {"input_per_1m": 1, "output_per_1m": math.nan},
                {"input_per_1m": "1"}, "junk", [1], None, {}):
        assert f(bad) is None, bad


def test_token_price_authority():
    from src.common.price_value import token_price_or_none as f
    assert f(0.002) == 0.002 and f(0) == 0.0
    for bad in (True, math.nan, math.inf, -0.1, "0.1", None, []):
        assert f(bad) is None


def test_cost_manager_free_providers_not_fabricated():
    from src.cost.cost_manager import CostManager, Provider, UsageRecord
    m = CostManager()
    m.track(UsageRecord(Provider.MOCK, "m", 100000, 100000))
    m.track(UsageRecord(Provider.SELF_HOST, "m", 100000, 0))
    assert m.total_cost == 0.0
    assert m.usage_by_model()["mock/m"]["cost_usd"] == 0.0
    assert m.usage_by_model()["self_host/m"]["cost_usd"] == 0.0
    m2 = CostManager()
    m2.track(UsageRecord(Provider.OPENAI, "gpt-4", 1000, 500))
    assert m2.total_cost == pytest.approx(0.06)  # gpt-4 per-model table


def test_distill_bad_price_unknown():
    from src.ai.distill_finetune import estimate_training_cost_usd

    class Ch:
        def __init__(self, p):
            self.p = p

        def price_per_1k_tokens(self):
            return self.p
    snap = {"jsonl": "hello world " * 100}
    for bad in (math.nan, math.inf, -1.0, True):
        assert estimate_training_cost_usd(Ch(bad), snap) is None
    assert estimate_training_cost_usd(Ch(0.01), snap) is not None


def test_external_catalog_canonical_and_underscore_rejected(tmp_path):
    from src.ai.external_requests import (
        ExternalRequestError, configure_profile, get_profile)
    p = tmp_path / "s.json"
    configure_profile(space_id="s1", name="n", path=p, catalog=[
        {"sku": "a", "unit_cost": " 1.50 ", "list_price": 5.0}])
    item = get_profile("s1", path=p)["catalog"][0]
    assert item["unit_cost"] == "1.50" and item["list_price"] == "5.0"
    with pytest.raises(ExternalRequestError):
        configure_profile(space_id="s2", name="n", path=p, catalog=[
            {"sku": "a", "list_price": "1_0"}])
