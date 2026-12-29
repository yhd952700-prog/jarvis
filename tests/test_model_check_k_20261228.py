"""Model-check-k guards: residual wrapped/leet/overlay shapes.

Probe-proven 2026-12-28 (temp dir only): wrapped/leet disabled
and deprecated resurrecting ACTIVE, leet archived/tier/capability
reading unknown, bare-email identity refused (model-check-j keep
list red on the integration baseline), overlay identity riding
id/owner/provider/label/tags/benchmarks, synonym/leet sensitive
keys riding judged params at depth, leet shadow duplicate params
keys, wrapped tag/benchmark shadow winning over the bare name.
"""
from src.common import model_value as m
from src.model_gateway.model_registry_extended import (
    Capability, GatewayModelStatus, GatewayModelTier,
    RegisteredModelExtended as R)

BASE = dict(model_id="m1", model_name="M", provider="p")


def test_wrapped_leet_status_reads_true_word():
    for spelling in ("[disabled]", "disabled。", "«disabled»",
                     "dis4bled", "d1sabled"):
        assert m.model_status_or_none(spelling) == "disabled", spelling
        assert m.model_status_or_active(spelling) == "disabled", spelling
    for spelling in ("[deprecated]", "d3precated"):
        assert m.model_status_or_active(spelling) == "deprecated", spelling
    assert m.model_status_or_active("banana") == "active"
    assert m.model_status_or_none("banana") is None


def test_leet_enum_reads_true_word():
    for spelling in ("4rchived", "[archived]"):
        row = R(**BASE, status=spelling)
        assert row.status is GatewayModelStatus.ARCHIVED, spelling
        assert row.is_active is False
    assert R(**BASE, tier="pr3mium").tier is GatewayModelTier.PREMIUM
    assert R(**BASE, capabilities=["v1sion"]).capabilities == \
        {Capability.VISION}
    assert m.model_enum_or_none("v1sion", ["vision"]) == "vision"
    assert m.model_enum_or_none("banana", ["vision"]) is None


def test_overlay_identity_refused_bare_email_keeps():
    bad = "a\u0336lice"
    assert m.model_id_or_none(bad) is None
    assert m.model_owner_or_none(bad) is None
    assert m.model_provider_or_none(bad) is None
    assert m.model_label_or_none(bad) is None
    assert R(**BASE, owner=bad).owner == ""
    for good in ("alice@example.com", "alice.bob", "mary-ann",
                 "café", "llama3:8b",
                 "openai/gpt-4", "AT&T"):
        assert m.model_id_or_none(good) == good, good
    assert m.model_owner_or_none("alice@example.com") == \
        "alice@example.com"


def test_params_synonym_leet_sensitive_keys_dropped():
    out = m.judged_model_params({
        "magic_link": "x", "invite_code": "y", "passw0rd": "z",
        "author": "a", "token_count": 3, "country_code": "HK",
        "nested": {"reset_code": "r", "ok": 1},
        "rows": [{"verification_code": "v", "ok": 2}]})
    assert out == {"author": "a", "token_count": 3,
                   "country_code": "HK", "nested": {"ok": 1},
                   "rows": [{"ok": 2}]}


def test_params_leet_shadow_duplicate_refused():
    assert m.judged_model_params({"4uthor": "x", "author": "y"}) is None
    assert m.judged_model_params({"auth0r": "x", "author": "y"}) is None
    assert m.judged_model_params({"author": "y"}) == {"author": "y"}


def test_wrapped_tag_benchmark_shadow_refused():
    assert m.model_tags_or_empty(["[vision]", "vision"]) == ["vision"]
    assert m.model_tags_or_empty(["a\u0336lice", "vision"]) == ["vision"]
    assert m.model_benchmarks_or_empty(
        {"[mmlu]": 1, "mmlu": 2}) == {"mmlu": 2.0}
    assert m.model_tags_or_empty(["a;b", "vision"]) == ["a;b", "vision"]


def test_params_secret_value_fails_closed():
    assert m.judged_model_params(
        {"note": "sk-" + "a" * 40}) is None
    assert m.judged_model_params({"k": "gpt-5"}) == {"k": "gpt-5"}
