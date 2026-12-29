from src.common.vector_value import (
    judged_consistency,
    search_may_claim_latest,
)


def test_strong_may_claim_latest():
    assert judged_consistency("strong") == "strong"
    assert search_may_claim_latest("strong") is True


def test_weaker_levels_never_claim_latest():
    assert judged_consistency("eventual") == "eventual"
    assert search_may_claim_latest("eventual") is False
    assert judged_consistency("bounded", bounded_ms=5000) == "bounded"
    assert search_may_claim_latest("bounded", bounded_ms=5000) is False
    assert judged_consistency("session", session_id="s1") == "session"
    assert search_may_claim_latest("session", session_id="s1") is False


def test_bounded_and_session_need_their_evidence():
    assert judged_consistency("bounded") is None
    assert judged_consistency("bounded", bounded_ms=0) is None
    assert judged_consistency("bounded", bounded_ms=True) is None
    assert judged_consistency("session") is None
    assert judged_consistency("session", session_id="") is None


def test_garbage_never_reads_as_consistency():
    for bad in (None, "", "Strong", "STRONG", "latest", 1, True, []):
        assert judged_consistency(bad) is None
        assert search_may_claim_latest(bad) is False
