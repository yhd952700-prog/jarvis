"""pricing-check 20261227 guards: tampered verdict/table, evil
shapes, distill savings fake-ok must fail closed."""
import math

from src.common import price_value as pv
from src.cost import cost_manager as cm


def test_verdict_tamper_rejected(monkeypatch):
    for raw in ("nan", "inf", "-inf", "-1", "1e999"):
        monkeypatch.setattr(pv, "_judge",
                            lambda m, p, raw=raw: {"value": raw})
        assert pv.token_price_or_none(1.0) is None
    monkeypatch.setattr(pv, "_judge", lambda m, p: {"value": "0.5"})
    assert pv.token_price_or_none(1.0) == 0.5


def test_evil_shapes_no_crash_no_secret():
    class Evil(dict):
        def get(self, k, d=None):
            raise RuntimeError("secret-leak")

    class EvilFloat(float):
        def __float__(self):
            raise RuntimeError("secret2")

    class EvilProvider:
        @property
        def value(self):
            raise RuntimeError("secret3")

    assert pv.model_price_per_1m_or_none(Evil()) is None
    assert pv.token_price_or_none(EvilFloat(1)) is None
    assert pv.provider_flat_price_or_none(EvilProvider()) is None
    assert pv.provider_flat_price_or_none({"api_key": "s"}) is None
    assert pv.provider_flat_price_or_none(" OpenAI ") == 0.002


def test_flat_table_tamper_rejected(monkeypatch):
    monkeypatch.setitem(pv.PROVIDER_FLAT_PRICE_PER_1K, "openai",
                        float("nan"))
    assert pv.provider_flat_price_or_none("openai") is None
    monkeypatch.setitem(pv.PROVIDER_FLAT_PRICE_PER_1K, "openai", -1.0)
    assert pv.provider_flat_price_or_none("openai") is None


def test_unit_prices_tampered_table_unknown():
    saved = cm._DEFAULT_PRICING[cm.Provider.OPENAI]["gpt-4"]
    try:
        for bad in [(-1.0, 0.06), (float("nan"), 0.06),
                    (float("inf"), 0.06), (True, 0.06),
                    ("x", 0.06), ({"api_key": "s"}, 0.06),
                    (0.03,), "ab", [0.03, 0.06], None]:
            cm._DEFAULT_PRICING[cm.Provider.OPENAI]["gpt-4"] = bad
            assert cm.CostManager._unit_prices(
                cm.Provider.OPENAI, "gpt-4") is None
    finally:
        cm._DEFAULT_PRICING[cm.Provider.OPENAI]["gpt-4"] = saved
    assert cm.CostManager._unit_prices(
        cm.Provider.OPENAI, "gpt-4") == (0.03, 0.06)
    assert cm.CostManager._unit_prices(cm.Provider.MOCK, "x") == (0.0, 0.0)


def test_unit_prices_unhashable_no_crash():
    assert cm.CostManager._unit_prices([], "gpt-4") is None
    assert cm.CostManager._unit_prices(cm.Provider.OPENAI, []) is None
    assert cm.CostManager._unit_prices({"x": 1}, "gpt-4") is None


def test_distill_savings_garbage_price_unknown():
    from src.ai.distill_finetune import distill_savings
    row = [{"route_grade": "light", "calls": 2,
            "tokens_in": 1000, "tokens_out": 1000}]
    for sp, tp in [(float("nan"), 0.01), (-1, 0.01), (True, 0.01),
                   ("x", 0.01), ({"api_key": "s"}, 0.01),
                   (0.001, float("inf")), (None, 0.01)]:
        out = distill_savings(row, student_price_per_1k=sp,
                              teacher_price_per_1k=tp)
        assert out["saved_usd"] is None
        assert out["reason"] != "ok"
    ok = distill_savings(row, student_price_per_1k=0.001,
                         teacher_price_per_1k=0.01)
    assert ok["saved_usd"] == 0.018 and ok["reason"] == "ok"


def test_distill_savings_garbage_rows_no_crash():
    from src.ai.distill_finetune import distill_savings
    for bad in ("abc", [None], [{"route_grade": {"x": 1}}],
                [{"route_grade": "light", "calls": "x",
                  "tokens_in": -5, "tokens_out": 0}],
                [{"route_grade": "light", "calls": True,
                  "tokens_in": True, "tokens_out": 0}],
                [{"route_grade": "light", "calls": 1,
                  "tokens_in": {"api_key": "s"}, "tokens_out": 0}],
                [{"route_grade": "light", "calls": 1,
                  "tokens_in": 10 ** 400, "tokens_out": 0}]):
        out = distill_savings(bad, student_price_per_1k=0.001,
                              teacher_price_per_1k=0.01)
        assert out["saved_usd"] is None
        assert not (isinstance(out.get("saved_usd"), float)
                    and math.isnan(out["saved_usd"]))
