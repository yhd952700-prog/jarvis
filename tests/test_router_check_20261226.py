"""Router-check guards (20261226). docs/ROUTER-CHECK-20261226.md"""
import pytest

from src.ai import model_router as mr
from src.model_gateway.model_registry_extended import Capability, GatewayModelTier as GwTier, TaskType
from src.model_gateway.router import RoutingRequest


def test_task_type_normalization_and_garbage():
    assert mr.route_task(" Chat ").selected_model.model_id
    assert mr.route_task("VISION").selected_model.model_id
    for bad in (["chat"], 42, {"x": 1}, "banana"):
        with pytest.raises(mr.NoModelAvailableError):
            mr.route_task(bad)
    assert mr._is_chat_task(["chat"]) is False
    assert mr._is_chat_task(" Chat ") is True
    assert mr.get_profile(["x"]) is None
    with pytest.raises(mr.NoModelAvailableError):
        mr.route_task(bogus_kw=1)


def test_prefer_tier_judgement():
    # garbage tier must not silently drop the preference
    with pytest.raises(mr.NoModelAvailableError):
        mr.route_task(prefer_tier="banana")
    # value-string tier normalizes and is honoured
    r = mr.route_task(prefer_tier="LOCAL")
    assert mr.get_profile(r.selected_model.model_id).tier is mr.ModelTier.LOCAL
    r = mr.route_task(prefer_tier=mr.ModelTier.LOCAL)
    assert mr.get_profile(r.selected_model.model_id).tier is mr.ModelTier.LOCAL


def test_profile_construction_judgement():
    caps = mr._caps(supports_streaming=True)
    p = mr.ModelProfile("x:y", "OpenAI", "m", "local", caps, 0.001, 100)
    assert p.tier is mr.ModelTier.LOCAL and p.provider == "openai"
    for kw in ({"cost": float("nan")}, {"cost": -1}, {"cost": "x"},
               {"latency": "fast"}, {"latency": -1}, {"latency": True},
               {"tier": "banana"}, {"model_id": ["x"]}, {"provider": 42},
               {"capabilities": "vision"}):
        args = dict(model_id="x:y", provider="openai", model_name="m",
                    tier=mr.ModelTier.CLOUD, capabilities=caps,
                    cost_per_1k_tokens=0.001, typical_latency_ms=100)
        if "cost" in kw:
            args["cost_per_1k_tokens"] = kw["cost"]
        if "latency" in kw:
            args["typical_latency_ms"] = kw["latency"]
        for k in ("tier", "model_id", "provider", "capabilities"):
            if k in kw:
                args[k] = kw[k]
        with pytest.raises((TypeError, ValueError)):
            mr.ModelProfile(**args)
    # TaskProfile: bare-string capability is one, garbage caps rejected
    tp = mr.TaskProfile("vision", min_context=8000)
    assert tp.required_capabilities == ["vision"]
    for kw in ({"required_capabilities": [42]},
               {"min_context": float("nan")}, {"min_context": "x"},
               {"max_latency_ms": -1}, {"prefer_tier": "banana"}):
        base = {"required_capabilities": []}
        base.update(kw)
        with pytest.raises((TypeError, ValueError)):
            mr.TaskProfile(**base)


class _Store:
    def __init__(self, records):
        self.records = records
        self.seen = None

    def list_models(self, visible_to=None, allow_unowned=False):
        self.seen = (visible_to, allow_unowned)
        return self.records


def test_chat_chain_records_judgement():
    store = _Store([
        {"id": "a", "provider": "openai", "model": "m1",
         "enabled": "false", "is_default": "false",
         "owner_principal": "alice"},
        {"id": "b", "provider": "openai", "model": "m2",
         "enabled": True, "is_default": True,
         "owner_principal": "bob"},
        "garbage-row",
        {"id": ["c"], "provider": "openai", "model": "m3",
         "enabled": True},
        {"id": "b", "provider": "openai", "model": "dup",
         "enabled": True},
        {"id": "d", "provider": "openai", "model": "m4",
         "enabled": True, "owner_principal": ["mallory"]},
    ])
    out = mr._chat_chain_records(store, visible_to=None,
                                 allow_unowned="false", allow_owners=None)
    # enabled="false" excluded, garbage skipped, dup first-wins,
    # unknown-owner row never enters, default (real True) first
    assert [r["id"] for r in out] == ["b"]
    assert store.seen[1] is False  # "false" never opens unowned
    # bare-string allow_owners is ONE owner, not characters
    store2 = _Store([
        {"id": "a", "provider": "openai", "model": "m1",
         "enabled": True, "owner_principal": "alice"},
        {"id": "e", "provider": "openai", "model": "m5",
         "enabled": True, "owner_principal": "a"},
    ])
    out = mr._chat_chain_records(store2, visible_to="alice",
                                 allow_unowned=False, allow_owners="alice")
    assert [r["id"] for r in out] == ["a"]
    assert store2.seen[0] == ["alice"]  # visible_to judged, not chars
    assert mr._chat_chain_labels({"name": ["x"], "model": "m"}) == "m"


def test_routing_request_judgement():
    r = RoutingRequest(task_type="code_generation",
                       required_capabilities="vision",
                       estimated_input_tokens=10,
                       preferred_tier="premium", user_id="u1")
    assert r.task_type is TaskType.CODE_GENERATION
    assert r.required_capabilities == {Capability.VISION}
    assert r.preferred_tier is GwTier.PREMIUM
    r = RoutingRequest(required_capabilities=["vision", Capability.VISION])
    assert r.required_capabilities == {Capability.VISION}
    meta = {"k": 1}
    r = RoutingRequest(metadata=meta)
    meta["k"] = 2
    assert r.metadata == {"k": 1}
    for kw in ({"task_type": "banana"}, {"task_type": ["x"]},
               {"required_capabilities": [42]},
               {"required_capabilities": ["banana"]},
               {"estimated_input_tokens": -5},
               {"estimated_input_tokens": True},
               {"estimated_input_tokens": "100"},
               {"estimated_output_tokens": float("nan")},
               {"context_size": "big"}, {"context_size": -1},
               {"preferred_tier": "banana"},
               {"user_id": ["a"]}, {"project_id": 42},
               {"metadata": "x"}):
        with pytest.raises((TypeError, ValueError)):
            RoutingRequest(**kw)


def test_provider_for_task_flag_and_model_id_judgement(monkeypatch):
    # light_first="false" must not open the light chain; garbage
    # model_id must not silently fall back to default.
    called = []
    monkeypatch.setattr(mr, "resolve_light_first_chain",
                        lambda **kw: called.append(kw) or object())
    monkeypatch.setattr(mr, "_chat_provider_chain",
                        lambda **kw: "chat-chain")
    out = mr.provider_for_task("chat", light_first="false")
    assert out == "chat-chain" and called == []
    with pytest.raises((TypeError, ValueError)):
        mr.provider_for_task("chat", model_id=["x"])
