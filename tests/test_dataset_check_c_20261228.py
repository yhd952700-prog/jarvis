"""dataset-check-c guards: residual shapes fail-closed (20261228)."""
from types import SimpleNamespace as NS
from uuid import UUID

import pytest

from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService

TOK = "sk-" + "A" * 24


def test_entity_injection_label_second_identity_refused():
    for lab in ("alice&ampbob", "alice&copybob", "alice&amp;bob",
                "alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob"):
        with pytest.raises(ValueError):
            DatasetSample(label=lab)
    assert DatasetSample(label="AT&T").label == "at&t"
    assert DatasetSample(label="fish & chips").label == "fish & chips"
    assert DatasetSample(label="café").label == "café"


def test_filler_text_and_label_refused():
    for kw in ({"input": "ㅤㅤ"}, {"input": "⠀abc"},
               {"output": "abc￼"}, {"label": "ㅤpositive"}):
        with pytest.raises(ValueError):
            DatasetSample(**kw)
    assert DatasetSample(input="café 中文").input


def test_feedback_second_payload_refused():
    base = dict(input_context="in", ai_output="out",
                human_label="pos", score=0.9)
    for bad in ({**base, "error": "boom"},
                {**base, "api_key": TOK},
                {**base, "Score": 0.1},
                {**base, "&#115;core": 0.1},
                NS(**base, api_key=TOK)):
        with pytest.raises(ValueError):
            DatasetService().from_feedback(bad)
    # Real Feedback shape (id fields beside the judged five) keeps.
    svc = DatasetService()
    fb = NS(feedback_id="x", task_id=None, workflow_id=None,
            agent_id=None, **base)
    assert svc.from_feedback(fb).label == "pos"


def test_garbage_prefix_table_hides_no_real_row():
    svc = DatasetService()
    real = DatasetSample(input="real")
    svc.add_sample(real)
    items = [(f"garbage{i}", real) for i in range(100000)]
    items.append((UUID(real.sample_id), real))
    svc._samples = dict(items)
    assert [r.input for r in svc.all_samples()] == ["real"]
