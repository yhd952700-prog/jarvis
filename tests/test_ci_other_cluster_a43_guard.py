"""ci-other-cluster-a43 guard: labelled+secret answer never trains;
summary unwrap error parts carry their label (CI 52942131630)."""
import pytest

import src.dual_engine.daily_summary as ds
import src.dual_engine.graph_summary_judgement as gs
from src.common.distill_value import training_example_or_none

BASE = dict(example_id="ex-1", category="summary",
            question="How to summarise a report clearly?",
            answer="Read it, note key points, write a short summary.",
            classification="internal", created_at=1700000000)


def test_labelled_secret_answer_refused():
    for bad in ("pin code 1234", "bank_account-123456789",
                "my pin is 1234"):
        row = dict(BASE, answer=f"Use {bad} to finish.")
        assert training_example_or_none(row) is None, bad
    prose = dict(BASE, answer="Bank account explained, pin count is 3.")
    assert training_example_or_none(prose) is not None


def test_summary_unwrap_error_parts_labelled():
    with pytest.raises(ds.DailySummaryContractError):
        ds.unwrap_response({"ok": False, "error": {
            "name": "x", "message": "y"}})
    with pytest.raises(gs.GraphSummaryContractError):
        gs.unwrap_response({"ok": False, "error": {
            "name": "x", "message": "y"}})
    assert ds.unwrap_response({"ok": True, "result": 1}) == 1
    assert gs.unwrap_response({"ok": True, "result": 2}) == 2
