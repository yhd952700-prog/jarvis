from src.common.search_value import (
    judged_typo_expansion,
    typo_expansion_may_run,
)


def test_typo_budget_by_word_length_never_above_two():
    base = dict(typo_tolerance_enabled=True)
    # Short words: one typo would match half the dictionary.
    assert judged_typo_expansion("cat", **base)["max_typos"] == 0
    assert judged_typo_expansion("cats", **base)["max_typos"] == 0
    assert judged_typo_expansion("phone", **base)["max_typos"] == 1
    assert judged_typo_expansion("smartphon", **base)["max_typos"] == 2
    assert judged_typo_expansion(
        "smartphone", **base)["max_typos"] == 2
    # Exact matches always rank above typo-corrected ones.
    assert judged_typo_expansion(
        "smartphone", **base)["exact_first"] is True


def test_disabled_and_numeric_terms_never_expand():
    base = dict(typo_tolerance_enabled=True)
    assert judged_typo_expansion(
        "smartphone", typo_tolerance_enabled=False)["max_typos"] == 0
    assert judged_typo_expansion(
        "smartphone", disabled_terms=["smartphone"],
        **base)["max_typos"] == 0
    # Model numbers / SKUs: a typo is a different product.
    assert judged_typo_expansion(
        "iphone15pro", **base)["max_typos"] == 0
    assert judged_typo_expansion(
        "iphone15pro", numeric_terms_allowed=True,
        **base)["max_typos"] == 2


def test_garbage_never_expands():
    base = dict(typo_tolerance_enabled=True)
    for bad in (None, "", "  ", "two words", 123, True, [],
                "x" * 65, "a\x00bcdef"):
        assert judged_typo_expansion(bad, **base) is None
    assert judged_typo_expansion(
        "smartphone", typo_tolerance_enabled="yes") is None
    assert judged_typo_expansion(
        "smartphone", disabled_terms="smartphone", **base) is None
    assert judged_typo_expansion(
        "smartphone", disabled_terms=[123], **base) is None
    assert judged_typo_expansion(
        "iphone15pro", numeric_terms_allowed=1, **base) is None
    assert typo_expansion_may_run("smartphone", **base) is True
    assert typo_expansion_may_run(None, **base) is False
