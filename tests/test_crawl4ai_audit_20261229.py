"""Crawl4AI audit guards: extraction strategy judgement.

Deterministic CSS/XPath/regex extraction runs without a model; LLM
extraction sends page content to a model, so it needs exact owner
opt-in, a bounded schema and an explicitly chosen model (no default
model, never silently escalate from deterministic to LLM).
"""
from src.common.crawl_value import (
    extraction_may_run,
    judged_extraction_strategy,
)


def test_deterministic_strategies_need_bounded_rule():
    assert judged_extraction_strategy("css", ".price") == "css"
    assert judged_extraction_strategy("xpath", "//h1") == "xpath"
    assert judged_extraction_strategy("regex", r"\d+") == "regex"
    assert judged_extraction_strategy("css", "") is None
    assert judged_extraction_strategy("css", "  ") is None
    assert judged_extraction_strategy("css", None) is None
    assert judged_extraction_strategy("css", "x" * 4097) is None
    assert extraction_may_run("css", ".price") is True


def test_llm_needs_exact_opt_in_schema_and_chosen_model():
    schema = {"price": "number"}
    assert judged_extraction_strategy(
        "llm", schema, llm_opt_in=True, model="chosen-model"
    ) == "llm"
    # No opt-in / garbage opt-in: page content never goes to a model.
    assert judged_extraction_strategy(
        "llm", schema, model="chosen-model") is None
    assert judged_extraction_strategy(
        "llm", schema, llm_opt_in="yes", model="chosen-model") is None
    assert judged_extraction_strategy(
        "llm", schema, llm_opt_in=1, model="chosen-model") is None
    # No schema or no explicitly chosen model: no default model.
    assert judged_extraction_strategy(
        "llm", {}, llm_opt_in=True, model="chosen-model") is None
    assert judged_extraction_strategy(
        "llm", schema, llm_opt_in=True) is None
    assert judged_extraction_strategy(
        "llm", schema, llm_opt_in=True, model="") is None


def test_garbage_strategy_never_defaults_to_llm():
    for bad in (None, "", "LLM", "magic", "auto", 1, True, ["css"]):
        assert judged_extraction_strategy(
            bad, ".price", llm_opt_in=True, model="m") is None
        assert extraction_may_run(bad, ".price") is False


def test_schema_bounds_and_shadow_keys_refuse():
    assert judged_extraction_strategy(
        "llm", {f"k{i}": "string" for i in range(65)},
        llm_opt_in=True, model="m") is None
    assert judged_extraction_strategy(
        "llm", {"": "string"}, llm_opt_in=True, model="m") is None
    assert judged_extraction_strategy(
        "llm", {"price": ""}, llm_opt_in=True, model="m") is None
    assert judged_extraction_strategy(
        "llm", {"price": 1}, llm_opt_in=True, model="m") is None
    # Deterministic rule must be text, not a schema dict in disguise.
    assert judged_extraction_strategy("css", {"a": "b"}) is None
