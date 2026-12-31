"""Model-check-i guards: residual shadow/garbage-prefix shapes.

Probe-proven 2026-12-28 (temp dir only): edge-punctuation
identities beside the bare id, homoglyph disabled resurrecting
active, extended ARCHIVED/fullwidth status resurrecting active,
100 garbage rows hiding real tags/benchmarks/capabilities,
entity/percent split secrets riding params/text, top-level
shadow params keys silently merging, garbage/future/entity
created_at riding to_dict.
"""
from datetime import datetime, timezone

from src.common import model_value as m
from src.model_gateway.model_registry_extended import (
    Capability, GatewayModelStatus, GatewayModelTier,
    ModelRegistryExtended, ModelVersion,
    RegisteredModelExtended as R)

BASE = dict(model_id="m1", model_name="M", provider="p")
TOK = "abcdefgh12345678"


def test_identity_edge_and_status_homoglyph():
    for bad in (".alice", "-alice", "(alice)", "_alice", "a..b",
                "alice.", "openai/.gpt-4", "openai/gpt-4."):
        assert m.model_id_or_none(bad) is None, bad
        assert m.model_owner_or_none(bad) is None, bad
    # Cyrillic а: a shadow disabled must never resurrect active.
    assert m.model_status_or_none("dis\u0430bled") == "disabled"
    assert m.model_status_or_active("dis\u0430bled") == "disabled"
    assert m.model_status_or_active("banana") == "active"


def test_extended_enum_shadow_spellings():
    for spelling in ("ARCHIVED", "\uff41\uff52\uff43\uff48\uff49"
                     "\uff56\uff45\uff44", "Archived"):
        row = R(**BASE, status=spelling)
        assert row.status is GatewayModelStatus.ARCHIVED, spelling
        assert row.is_active is False
    assert R(**BASE, status="DEPRECATED").status is \
        GatewayModelStatus.DEPRECATED
    assert R(**BASE, tier="PREMIUM").tier is GatewayModelTier.PREMIUM
    assert R(**BASE, tier="\uff50\uff52\uff45\uff4d\uff49\uff55\uff4d").tier \
        is GatewayModelTier.PREMIUM
    caps = R(**BASE, capabilities=[
        "VISION", "\uff56\uff49\uff53\uff49\uff4f\uff4e",
        "text-generation", "text generation"]).capabilities
    assert caps == {Capability.VISION, Capability.TEXT_GENERATION}
    row = R.from_dict(dict(BASE, status="ARCHIVED",
                           capabilities=["VISION"]))
    assert row.status is GatewayModelStatus.ARCHIVED
    assert row.capabilities == {Capability.VISION}


def test_garbage_prefix_and_duplicate_requirements():
    assert m.model_tags_or_empty([None] * 100 + ["vision"]) == ["vision"]
    bench = {f"bad{i}": "x" for i in range(100)}
    bench["mmlu"] = 5
    assert m.model_benchmarks_or_empty(bench) == {"mmlu": 5.0}
    row = R(**BASE, capabilities=[None] * 100 + ["vision"],
            versions=[None] * 100 + [ModelVersion(version="2.0.0")])
    assert row.capabilities == {Capability.VISION}
    assert [v.version for v in row.versions] == ["2.0.0"]
    assert row.has_all_capabilities(["vision", "VISION"]) is True
    assert row.has_all_capabilities([None] * 100 + ["vision"]) is False
    reg = ModelRegistryExtended()
    reg.register(R(**BASE, capabilities=["vision"]))
    assert len(reg.query(capabilities=["vision", "vision"])) == 1
    assert reg.query(capabilities=[None] * 100 + ["vision"]) == []


def test_params_and_text_encoded_split_secret_shadow_keys():
    for value in ("&#115;k-" + TOK, "%73k-" + TOK,
                  "&#x73;k-" + TOK):
        assert m.judged_model_params({"note": value}) is None, value
        assert m.model_text_or_empty(value) == "", value
    assert m.judged_model_params({"a": 1, "\uff41": 2}) is None
    assert m.judged_model_params(
        {"alpha": 1, "\u0430lpha": 2}) is None
    assert m.judged_model_params(
        {"x": {"max_tokens": 1, "maxTokens": 2}}) is None


def test_extended_timestamps_judged():
    for bad in ("not-a-date", "2999-01-01T00:00:00+00:00",
                "&#115;k-" + TOK):
        row = R(**BASE, created_at=bad, updated_at=bad)
        for stamp in (row.created_at, row.updated_at,
                      row.to_dict()["created_at"]):
            assert stamp != bad
            parsed = datetime.fromisoformat(stamp)
            assert parsed.year >= 2000
            assert parsed <= datetime.now(timezone.utc).replace(
                microsecond=999999)
    row = R.from_dict(dict(BASE, created_at="not-a-date"))
    assert row.created_at != "not-a-date"


def test_legitimate_shapes_keep():
    for good in ("openai/gpt-4", "meta-llama/Llama-3", "llama3:8b",
                 "qwen2.5:3b", "café", "alice@example.com",
                 "gpt-4o-mini", "model_v2"):
        assert m.model_id_or_none(good) == good, good
    assert m.judged_model_params(
        {"temperature": 0.5, "note": "docs/guide: intro",
         "url": "https://api.openai.com/v1"}) is not None
    assert m.model_text_or_empty("100% coverage") == "100% coverage"
    assert m.model_text_or_empty("rock & roll") == "rock & roll"
    row = R(**BASE, status="archived", tier="premium",
            capabilities=["vision"],
            created_at="2026-01-01T00:00:00+00:00")
    assert row.status is GatewayModelStatus.ARCHIVED
    assert row.created_at.startswith("2026-01-01T00:00:00")
