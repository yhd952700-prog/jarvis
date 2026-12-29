from src.common.outcome_value import judged_outcome_close, outcome_may_close

def test_separate_verifier_done_with_evidence_closes():
    v = judged_outcome_close("bot-a", "bot-b", "report delivered", "evidence-1", "done")
    assert v == "close" and outcome_may_close(v)

def test_self_verify_refused():
    assert judged_outcome_close("bot-a", "bot-a", "done def", "ev-1", "done") == "refuse_self_verify"
    assert not outcome_may_close("refuse_self_verify")

def test_no_dod_or_evidence_refused():
    assert judged_outcome_close("a", "b", "", "ev", "done") == "refuse_no_definition"
    assert judged_outcome_close("a", "b", "def", "", "done") == "refuse_no_evidence"

def test_not_done_holds_and_garbage_none():
    assert judged_outcome_close("a", "b", "def", "ev", "not_done") == "hold_not_done"
    assert judged_outcome_close(True, "b", "def", "ev", "done") is None
    assert judged_outcome_close("a", "b", "def", "ev", "DONE") is None
    assert judged_outcome_close("a b", "b", "def", "ev", "done") is None
