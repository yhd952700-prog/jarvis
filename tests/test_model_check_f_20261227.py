"""model-check-f: shadow identity / fail-open status / verdict residual."""
from src.common import model_value as m

SECRET = "sk-" + "a" * 40


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_shadow_spellings_converge_or_refuse():
    # Zs variants are one identity, not shadow models/tags.
    assert m.model_id_or_none("gpt\u00a04") == "gpt 4"
    assert m.model_id_or_none("gpt\u30004") == "gpt 4"
    assert m.model_tags_or_empty(["a\u00a0b", "a b"]) == ["a b"]
    # Noncharacters and base-less marks never ride as identity.
    for bad in ("gpt\ufdd0", "gpt\ufffe", "gpt\uffff", "\u0301",
                "\u200d", "\u200c"):
        assert m.model_id_or_none(bad) is None, repr(bad)
    assert m.model_version_or_default("\ufdd0") == "1.0.0"
    # Legitimate ZWJ emoji / ZWNJ names keep working.
    assert m.model_label_or_none("family \U0001f468\u200d\U0001f469")
    assert m.model_label_or_none("name\u200cpart")


def test_status_garbage_never_resurrects_active():
    assert m.model_status_or_active(None) == "active"  # legacy missing
    assert m.model_status_or_active("disabled") == "disabled"
    assert m.model_status_or_active(" deprecated ") == "deprecated"
    assert m.model_status_or_active("disabled\u200b") == "disabled"
    assert m.model_status_or_active("DISABLED") == "disabled"
    assert m.model_status_or_active("\u00a0deprecated\u00a0") == "deprecated"
    # Legacy garbage keeps the judged active default.
    assert m.model_status_or_active({"k": "secret"}) == "active"


def test_benchmarks_no_shadow_overwrite_no_negative():
    out = m.model_benchmarks_or_empty(
        {"caf\u00e9": 1, "cafe\u0301": 99, "a\u00a0b": 2, "a b": 3,
         "neg": -5, "ok": 0.5})
    assert out == {"caf\u00e9": 1.0, "a b": 2.0, "ok": 0.5}


def test_verdict_evil_eq_residual_fields():
    fact = {"present": True, "error": None, "kind": "finite",
            "value": 1.0, "get_error": False}
    assert m.reference_verdict_or_none(
        {"reference_index": 0, "error": EvilEq()}, [fact]) is None
    plan = {"path": "/v1" + "/models", "is_ollama": False,
            "anthropic_version": False, "auth_header": "Authorization",
            "auth_bearer": True, "base_source": EvilEq()}
    assert m.discovery_plan_or_none(
        plan, provider="openai", key_present=True, base_given=True,
        default_present=False) is None
    # Shadow provider spelling must not bypass ollama/google rules.
    plan["base_source"] = "given"
    assert m.discovery_plan_or_none(
        plan, provider="ollama\u200b", key_present=True,
        base_given=True, default_present=False) is None
    assert m.discovery_timeout_or_none(
        {"kind": EvilEq(), "value": 5}, 5) is None
    facts = [dict(fact, value=2.0), dict(fact, value=1.0)]
    verdict = {"difficulty": "light", "empty": False, "picked_index": 1,
               "picked_is_reference": False, "reference_index": None,
               "reason_kind": "light_cheapest",
               "savings": {"kind": EvilEq(), "value": 1.0,
                           "neg_zero": False},
               "price_known": True, "note_kind": "none", "error": None,
               "error_stage": None}
    assert m.pick_verdict_or_none(
        verdict, difficulty="light", estimated_tokens=1000,
        candidates=facts, reference=facts[0]) is None
    # Difficulty is a closed set, garbage is not silently "hard".
    verdict["savings"] = {"kind": "finite", "value": 0,
                          "neg_zero": False}
    verdict.update(difficulty="banana", picked_index=None,
                   picked_is_reference=True,
                   reason_kind="hard_reference")
    assert m.pick_verdict_or_none(
        verdict, difficulty="banana", estimated_tokens=1000,
        candidates=facts, reference=facts[0]) is None


def test_params_nbsp_inserted_secret_and_datetime_shape():
    assert m.judged_model_params(
        {"k": "sk-\u00a0" + "a" * 40}) is None
    assert m.judged_model_params({"k": "gpt-5"}) == {"k": "gpt-5"}
    # A bare date / ancient stamp is not a registry timestamp.
    assert m.model_datetime_or_none("2020-01-01") is None
    assert m.model_datetime_or_none("0001-01-01T00:00:00") is None
    assert m.model_datetime_or_none(
        "2020-01-01T00:00:00+00:00") is not None
