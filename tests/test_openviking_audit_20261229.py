"""OpenViking audit guard: tiered context load verdict."""
from src.common.context_value import (
    context_load_may,
    judged_context_load,
)


def test_abstract_and_overview_within_caps_load():
    assert judged_context_load("abstract", 256, 1000, False) == {
        "tier": "abstract", "chars": 256, "budget": 1000}
    assert context_load_may("overview", 4000, 4000, False) is True
    assert context_load_may("abstract", 1, 1, False) is True


def test_detail_never_loads_by_default():
    assert judged_context_load("detail", 5000, 10000, False) is None
    assert context_load_may("detail", 5000, 10000, "yes") is False
    assert context_load_may("detail", 5000, 10000, 1) is False
    assert context_load_may("detail", 5000, 10000, True) is True


def test_over_cap_or_over_budget_refuses_never_truncates():
    assert judged_context_load("abstract", 257, 100000, False) is None
    assert judged_context_load("overview", 4001, 100000, False) is None
    assert judged_context_load("overview", 3000, 2999, False) is None
    assert judged_context_load("detail", 10001, 10000, True) is None


def test_garbage_refuses_never_loads():
    for args in [
        (None, 10, 100, False),
        ("Abstract", 10, 100, False),
        ("l0", 10, 100, False),
        ("abstract", 0, 100, False),
        ("abstract", -1, 100, False),
        ("abstract", True, 100, False),
        ("abstract", 10.0, 100, False),
        ("abstract", 10, 0, False),
        ("abstract", 10, True, False),
        ("abstract", 10, 100.0, False),
        ("abstract", 10, 1000001, False),
        ("detail", 10, 100, None),
    ]:
        assert judged_context_load(*args) is None
        assert context_load_may(*args) is False
