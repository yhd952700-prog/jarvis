import pytest
from src.ai.memory.working_memory import WorkingMemory
from src.common.capacity_value import capacity_or_none

def test_capacity_judgement():
    assert capacity_or_none(7) == 7
    for bad in [True, "7", 0, -1, 10**9, {"api_key": "SECRET"}, float("nan"), 7.5, None]:
        assert capacity_or_none(bad) is None

def test_constructor_refuses_garbage_no_echo():
    for kwargs in [{"capacity": {"api_key": "SECRET"}}, {"capacity": True},
                   {"capacity": -1}, {"decay_interval_ms": "x"},
                   {"min_activation": float("inf")}, {"min_activation": 2}]:
        with pytest.raises(ValueError) as e:
            WorkingMemory(**kwargs)
        assert "SECRET" not in str(e.value)

def test_valid_constructor():
    wm = WorkingMemory(capacity=50, decay_interval_ms=1, min_activation=0.1)
    assert wm.capacity == 50
