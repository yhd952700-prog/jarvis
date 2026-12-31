"""Langfuse audit guard: prompt label promotion judgement."""
from src.common.prompt_value import (
    judged_prompt_promotion,
    prompt_label_may_promote,
)


def test_production_promotion_needs_approval():
    assert judged_prompt_promotion(
        "production", 5, 5, True) == "promote"
    assert prompt_label_may_promote(
        "production", 5, 5, True) is True
    # unapproved production push refuses, never silently ships
    assert judged_prompt_promotion(
        "production", 5, 5, False) == "refuse_unapproved"
    assert prompt_label_may_promote(
        "production", 5, 5, False) is False


def test_latest_label_is_system_managed():
    # latest tracks newest version automatically; a manual
    # promotion onto it would fake freshness
    assert judged_prompt_promotion(
        "latest", 5, 5, True) == "refuse_latest_label"
    assert prompt_label_may_promote(
        "latest", 5, 5, True) is False
    # staging may move without production approval
    assert judged_prompt_promotion(
        "staging", 5, 5, False) == "promote"


def test_rollback_is_explicit_not_fresh():
    # older version to production with approval is a rollback,
    # named as such, never dressed as the newest release
    assert judged_prompt_promotion(
        "production", 3, 5, True) == "promote_rollback"
    assert prompt_label_may_promote(
        "production", 3, 5, True) is True
    assert judged_prompt_promotion(
        "production", 3, 5, False) == "refuse_unapproved"


def test_garbage_refuses_never_promotes():
    for args in [
        (None, 5, 5, True),
        ("Production", 5, 5, True),
        ("prod", 5, 5, True),
        ("production ", 5, 5, True),
        ("production", True, 5, True),
        ("production", "5", 5, True),
        ("production", 0, 5, True),
        ("production", -1, 5, True),
        ("production", 6, 5, True),
        ("production", 5, True, True),
        ("production", 5, "5", True),
        ("production", 5, 0, True),
        ("production", 10 ** 9, 10 ** 9, True),
        ("production", 5, 5, "yes"),
        ("production", 5, 5, 1),
        ("production", 5, 5, None),
    ]:
        assert judged_prompt_promotion(*args) is None
        assert prompt_label_may_promote(*args) is False
