# caveman audit guard 2026-12-29 (Apache-2.0 design, no code copied)
from src.common.context_value import judged_compression, compression_may_use

ORIG = "Do not delete ~/workspace/a.py; limit is 42.5% and run `pytest -q` never twice."

def test_faithful_shorter_with_original_ok():
    comp = "Never delete ~/workspace/a.py; limit 42.5%; run `pytest -q` not twice."
    # 'Do' dropped fine; negations not/never present, tokens exact
    assert judged_compression(ORIG, comp, True) is not None
    assert compression_may_use(ORIG, comp, True) is True

def test_dropped_negation_or_number_refused():
    assert compression_may_use(ORIG, "Delete ~/workspace/a.py; limit 42.5%; `pytest -q`", True) is False
    assert compression_may_use(ORIG, "Never delete ~/workspace/a.py; limit 43%; `pytest -q` not twice", True) is False
    assert compression_may_use(ORIG, "Never delete a.py; limit 42.5%; `pytest -q` not twice", True) is False
    assert compression_may_use(ORIG, "Never delete ~/workspace/a.py; limit 42.5%; pytest not twice", True) is False

def test_original_must_be_retrievable_exact_true():
    comp = "Never delete ~/workspace/a.py; limit 42.5%; run `pytest -q` not twice."
    for bad in (False, "true", 1, None):
        assert compression_may_use(ORIG, comp, bad) is False

def test_garbage_and_no_benefit_refused():
    assert judged_compression(None, "x", True) is None
    assert judged_compression(ORIG, None, True) is None
    assert compression_may_use(ORIG, ORIG, True) is False  # not shorter
    assert compression_may_use("短", "更长更长更长", True) is False
