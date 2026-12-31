"""Model-check-j guards: residual injection/encoded shapes.

Probe-proven 2026-12-28 (temp dir only): injection-separator
identities beside the bare id, entity/percent/QP archived and
disabled resurrecting ACTIVE, 10001 garbage rows hiding real
tags/benchmarks/capabilities, extended owner/provider riding
reserved/injection text the base registry refuses, estimate_cost
crashing on a giant int, tampered metadata secret leaking via
dataclass repr, squashed-shadow tag/benchmark duplicates.
"""
from src.common import model_value as m
from src.model_gateway.model_registry import GatewayRegisteredModel as G
from src.model_gateway.model_registry_extended import (
    Capability, GatewayModelStatus, GatewayModelTier,
    ModelRegistryExtended, ModelVersion,
    RegisteredModelExtended as R)

BASE = dict(model_id="m1", model_name="M", provider="p")
TOK = "abcdefgh12345678"


def test_injection_separator_identities_refused():
    for bad in ("alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob"):
        assert m.model_id_or_none(bad) is None, bad
        assert m.model_owner_or_none(bad) is None, bad
        assert m.model_provider_or_none(bad) is None, bad
    assert m.model_version_or_default("1.0;evil") == "1.0.0"
    assert m.model_version_or_default("null") == "1.0.0"


def test_encoded_vocabulary_reads_true_word():
    for spelling in ("dis&#97;bled", "%64isabled", "=64isabled",
                     "\\u0064isabled"):
        assert m.model_status_or_none(spelling) == "disabled", spelling
        assert m.model_status_or_active(spelling) == "disabled", spelling
    for spelling in ("arch&#105;ved", "%61rchived", "=61rchived"):
        row = R(**BASE, status=spelling)
        assert row.status is GatewayModelStatus.ARCHIVED, spelling
        assert row.is_active is False
    assert R(**BASE, tier="prem&#105;um").tier is \
        GatewayModelTier.PREMIUM
    assert R(**BASE, capabilities=["vis&#105;on"]).capabilities == \
        {Capability.VISION}
    assert m.model_enum_or_none("vis&#105;on", ["vision"]) == "vision"
    assert m.model_status_or_active("banana") == "active"


def test_garbage_prefix_wide_scan_and_shadow_duplicates():
    assert m.model_tags_or_empty([None] * 10001 + ["vision"]) == \
        ["vision"]
    bench = {f"bad{i}": "x" for i in range(10001)}
    bench["mmlu"] = 5
    assert m.model_benchmarks_or_empty(bench) == {"mmlu": 5.0}
    row = R(**BASE, capabilities=[None] * 10001 + ["vision"],
            versions=[None] * 10001 + [ModelVersion(version="2.0.0")])
    assert row.capabilities == {Capability.VISION}
    assert [v.version for v in row.versions] == ["2.0.0"]
    assert m.model_tags_or_empty(
        ["vision", "vis-ion", "VISION",
         "text generation", "text-generation"]) == \
        ["vision", "text generation"]
    assert m.model_benchmarks_or_empty(
        {"mmlu": 1, "m-m-l-u": 3, "MMLU": 4}) == {"mmlu": 1.0}


def test_extended_owner_provider_judged_like_base():
    assert R(**BASE, owner="null").owner == ""
    assert R(**BASE, owner="role:alice").owner == ""
    assert R(**BASE, owner="alice;bob").owner == ""
    assert R(**BASE, owner="team-a").owner == "team-a"
    for bad_provider in ("alice;bob", "null"):
        try:
            R(model_id="m1", model_name="M", provider=bad_provider)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_provider)
        try:
            G(model_id="m1", model_name="M", provider=bad_provider)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_provider)
    row = R.from_dict(dict(BASE, owner="null", provider="p"))
    assert row.owner == ""


def test_estimate_cost_giant_and_repr_secret():
    row = R(**BASE, cost_per_1k_input=1.0,
            cost_per_1k_output=1.0)
    assert row.estimate_cost(10 ** 400, 0) == 0.0
    assert row.estimate_cost(1e308, 0) == 0.0
    assert row.estimate_cost(1000, 1000) >= 0
    row.metadata = {"note": "sk-" + TOK}
    assert "sk-" not in repr(row)
    assert "m1" in repr(row)


def test_legitimate_shapes_keep():
    for good in ("openai/gpt-4", "llama3:8b", "café",
                 "alice@example.com", "gpt-4o-mini"):
        assert m.model_id_or_none(good) == good, good
    assert m.model_provider_or_none("Azure OpenAI") == "Azure OpenAI"
    assert m.model_provider_or_none("AT&T") == "AT&T"
    assert m.model_version_or_default("1.0.0-beta+build") == \
        "1.0.0-beta+build"
    assert m.model_tags_or_empty(["a;b", "vision"]) == ["a;b", "vision"]
    assert R(**BASE, status="archived", owner="team-a").owner == "team-a"
    reg = ModelRegistryExtended()
    reg.register(R(**BASE, capabilities=["vision"]))
    assert len(reg.query(capabilities=["vision"])) == 1
