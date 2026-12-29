"""Scrapling audit guard: adaptive element relocation verdict."""
from src.common.browser_value import (
    judged_element_relocation,
    relocated_element_may_use,
)

CLEAR = [{"selector": "#buy", "similarity": 0.93},
         {"selector": "#cart", "similarity": 0.41}]


def test_clear_winner_relocates():
    assert judged_element_relocation(CLEAR, 0.8, 0.1) == "relocate"
    assert relocated_element_may_use(CLEAR, 0.8, 0.1) is True
    assert judged_element_relocation(
        [{"selector": "#buy", "similarity": 0.8}], 0.8, 0.1) == "relocate"


def test_weak_or_tied_never_guesses():
    weak = [{"selector": "#buy", "similarity": 0.79},
            {"selector": "#cart", "similarity": 0.2}]
    assert judged_element_relocation(weak, 0.8, 0.1) == "lost"
    assert relocated_element_may_use(weak, 0.8, 0.1) is False
    tied = [{"selector": "#buy", "similarity": 0.93},
            {"selector": "#buy2", "similarity": 0.90}]
    assert judged_element_relocation(tied, 0.8, 0.1) == "ambiguous"
    assert relocated_element_may_use(tied, 0.8, 0.1) is False


def test_garbage_refuses_never_relocates():
    for args in [
        (None, 0.8, 0.1),
        ([], 0.8, 0.1),
        (CLEAR, 0, 0.1),
        (CLEAR, 1.01, 0.1),
        (CLEAR, True, 0.1),
        (CLEAR, 0.8, -0.1),
        (CLEAR, 0.8, 1),
        ([{"selector": "#buy", "similarity": True}], 0.8, 0.1),
        ([{"selector": "#buy", "similarity": 1.2}], 0.8, 0.1),
        ([{"selector": "#buy", "similarity": float("nan")}], 0.8, 0.1),
        ([{"selector": "", "similarity": 0.9}], 0.8, 0.1),
        ([{"selector": "#buy", "similarity": 0.9, "extra": 1}], 0.8, 0.1),
        ([{"selector": "#buy"}], 0.8, 0.1),
        ([{"selector": "#buy", "similarity": 0.9},
          {"selector": "#buy", "similarity": 0.5}], 0.8, 0.1),
        ([{"selector": "#buy", "similarity": 0.9}] * 1001, 0.8, 0.1),
    ]:
        assert judged_element_relocation(*args) is None
        assert relocated_element_may_use(*args) is False


def test_margin_boundary_exact():
    edge = [{"selector": "#buy", "similarity": 0.875},
            {"selector": "#cart", "similarity": 0.75}]
    assert judged_element_relocation(edge, 0.8, 0.125) == "relocate"
    assert judged_element_relocation(edge, 0.8, 0.13) == "ambiguous"
