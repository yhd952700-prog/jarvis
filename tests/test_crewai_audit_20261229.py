"""CrewAI audit guard (2026-12-29, MIT design learned)."""
from src.common.crew_value import judged_crew_process, judged_guardrail_retry


def test_exact_modes():
    assert judged_crew_process("sequential") == "sequential"
    assert judged_crew_process("hierarchical", manager="ceo") == "hierarchical"


def test_hierarchical_without_manager_refused_not_downgraded():
    assert judged_crew_process("hierarchical") is None
    assert judged_crew_process("hierarchical", manager="") is None
    assert judged_crew_process("hierarchical", manager=123) is None
    assert judged_crew_process("hierarchical", manager=True) is None


def test_garbage_mode_never_defaults_sequential():
    for bad in ("Sequential", "SEQUENTIAL", " sequential", "sequential ",
                "ｓequential", "", None, True, 1, ["sequential"]):
        assert judged_crew_process(bad) is None


def test_guardrail_retry_capped_exact_int():
    assert judged_guardrail_retry(0) is True
    assert judged_guardrail_retry(2) is True
    assert judged_guardrail_retry(3) is False
    assert judged_guardrail_retry(99) is False
    for bad in (True, "1", 1.0, -1, None):
        assert judged_guardrail_retry(bad) is False
