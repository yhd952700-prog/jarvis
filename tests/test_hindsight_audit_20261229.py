"""Hindsight audit guard: observations are evidence-backed beliefs."""
from src.common.memory_value import judged_observation, observation_may_inject


def test_two_distinct_evidence_belief_passes():
    obs = judged_observation("Hughes prefers short replies",
                             ["mem-1", "mem-2"], 0.9)
    assert obs is not None
    assert obs["evidence"] == ["mem-1", "mem-2"]
    assert observation_may_inject(obs) is True


def test_single_or_duplicate_evidence_never_belief():
    assert judged_observation("x", ["mem-1"], 0.9) is None
    assert judged_observation("x", ["mem-1", "mem-1"], 0.9) is None
    assert judged_observation("x", [], 0.9) is None


def test_garbage_never_belief():
    assert judged_observation("", ["a", "b"], 0.9) is None
    assert judged_observation("x", "mem-1", 0.9) is None
    assert judged_observation("x", ["a", 2], 0.9) is None
    assert judged_observation("x", ["a", "b"], "0.9") is None
    assert judged_observation("x", ["a", "b"], True) is None
    assert judged_observation("x", ["a", "b"], float("nan")) is None
    assert judged_observation("x", ["a", "b"], 1.5) is None


def test_inject_rejudges_never_trusts_dict():
    assert observation_may_inject(None) is False
    assert observation_may_inject({"text": "x"}) is False
    fake = {"text": "x", "evidence": ["a"], "confidence": 0.9}
    assert observation_may_inject(fake) is False
