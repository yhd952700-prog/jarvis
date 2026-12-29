"""Guard: swarm consensus judgement (ruflo audit 2026-12-29, MIT design)."""
from src.common.swarm_value import judged_consensus


def test_majority_wins():
    votes = [{"voter": "a", "choice": "yes"}, {"voter": "b", "choice": "yes"},
             {"voter": "c", "choice": "no"}]
    assert judged_consensus(votes) == "yes"


def test_duplicate_voter_counts_once():
    votes = [{"voter": "a", "choice": "yes"}, {"voter": "a", "choice": "yes"},
             {"voter": "b", "choice": "no"}, {"voter": "c", "choice": "no"}]
    assert judged_consensus(votes) == "no"


def test_tie_or_garbage_no_decision():
    assert judged_consensus([{"voter": "a", "choice": "yes"},
                             {"voter": "b", "choice": "no"}]) is None
    assert judged_consensus("yes") is None
    assert judged_consensus([{"voter": 1, "choice": "yes"},
                             {"voter": "b", "choice": ""}]) is None


def test_quorum_floor():
    votes = [{"voter": "a", "choice": "yes"}, {"voter": "b", "choice": "yes"}]
    assert judged_consensus(votes, quorum=3) is None
    assert judged_consensus(votes, quorum="2") is None
