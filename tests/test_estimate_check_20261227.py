"""estimate-check 20261227 guards: estimate surfaces fail-closed."""
import math
import pytest


def _router():
    from src.model_gateway.router import SmartRouter, RoutingRequest
    from src.model_gateway.model_registry_extended import RegisteredModelExtended
    r = SmartRouter.__new__(SmartRouter)
    m = RegisteredModelExtended(model_id="m1", model_name="M", provider="p")
    req = RoutingRequest(estimated_input_tokens=1000, estimated_output_tokens=1000)
    return r, m, req


def test_router_estimate_ok():
    r, m, req = _router()
    assert r._estimate_cost(m, req) == pytest.approx(0.003)
    assert r._estimate_latency(m, req) == pytest.approx(600.0)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -5, True, {"secret": 1}, "0.01", None])
def test_router_estimate_garbage_price_never_nan_negative_bool(bad):
    r, m, req = _router()
    m.cost_per_1k_input = bad
    cost = r._estimate_cost(m, req)
    assert math.isfinite(cost) and cost >= 0
    assert cost == pytest.approx(0.002)  # garbage input price reads 0, output judged


@pytest.mark.parametrize("bad", ["1000", float("inf"), float("nan"), -10**9, True, {"x": 1}, None])
def test_router_estimate_tampered_tokens_no_crash_finite(bad):
    r, m, req = _router()
    req.estimated_input_tokens = bad
    cost = r._estimate_cost(m, req)
    latency = r._estimate_latency(m, req)
    assert math.isfinite(cost) and cost >= 0
    assert math.isfinite(latency) and latency >= 0


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -100, True, {"x": 1}, "500", None])
def test_router_latency_garbage_base_reads_default(bad):
    r, m, req = _router()
    m.performance.avg_latency_ms = bad
    latency = r._estimate_latency(m, req)
    assert math.isfinite(latency) and latency == pytest.approx(600.0)


def test_router_estimate_garbage_objects_no_crash():
    r, m, req = _router()
    assert math.isfinite(r._estimate_cost(object(), req))
    assert math.isfinite(r._estimate_cost(m, object()))
    assert math.isfinite(r._estimate_latency(object(), object()))


@pytest.mark.parametrize("bad", ["128k", float("inf"), float("nan"), -10**9, True, {"x": 1}, None])
def test_model_router_latency_garbage_context_bounded(bad):
    from src.model_gateway.model_router import ModelRouter
    mr = ModelRouter.__new__(ModelRouter)
    class Caps: max_context_tokens = bad
    class GM: capabilities = Caps()
    value = mr._estimate_latency(GM())
    assert 500 <= value <= 700


def test_model_router_latency_garbage_object():
    from src.model_gateway.model_router import ModelRouter
    mr = ModelRouter.__new__(ModelRouter)
    assert mr._estimate_latency(object()) == 500


class _Ch:
    def __init__(self, price=25.0): self._price = price
    def price_per_1k_tokens(self): return self._price


@pytest.mark.parametrize("snapshot", [None, ["x"], "x", 42, {"jsonl": ["secret"]}, {"jsonl": None}, {"jsonl": 42}])
def test_distill_estimate_garbage_snapshot_unknown(snapshot):
    from src.ai.distill_finetune import estimate_training_cost_usd
    assert estimate_training_cost_usd(_Ch(), snapshot) is None


@pytest.mark.parametrize("epochs", ["3", True, 2.9, 10**18, None, {"x": 1}])
def test_distill_estimate_garbage_epochs_unknown(epochs):
    from src.ai.distill_finetune import estimate_training_cost_usd
    assert estimate_training_cost_usd(_Ch(), {"jsonl": "x" * 4000}, epochs=epochs) is None


def test_distill_estimate_garbage_channel_unknown_no_secret():
    from src.ai.distill_finetune import estimate_training_cost_usd
    assert estimate_training_cost_usd(object(), {"jsonl": "x"}) is None
    class Bad:
        def price_per_1k_tokens(self): raise RuntimeError("secret-key-xyz boom")
    assert estimate_training_cost_usd(Bad(), {"jsonl": "x"}) is None
