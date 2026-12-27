"""data-check guards: datasets shapes fail-closed (20261227)."""
from types import SimpleNamespace as NS

import pytest

from src.datasets.dataset_builder import DatasetBuilder
from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService


def fb(**kw):
    base = dict(input_context="in", ai_output="out",
                human_label="pos", score=0.9, created_at=None)
    base.update(kw)
    return NS(**base)


def test_model_garbage_fields_refused_no_echo():
    for kw in ({"input": {"api_key": "SECRET"}},
               {"label": ["x"]}, {"quality_score": float("nan")},
               {"quality_score": True}, {"quality_score": 999},
               {"quality_score": "0.9"}, {"created_at": "x" * 5000},
               {"input": "x" * 50000}, {"sample_id": "not-uuid"},
               {"sample_id": {"k": "SECRET"}}):
        with pytest.raises(ValueError) as e:
            DatasetSample(**kw)
        assert "SECRET" not in str(e.value)


def test_service_duplicate_and_tampered():
    svc = DatasetService()
    a = DatasetSample(input="a")
    svc.add_sample(a)
    with pytest.raises(ValueError):
        svc.add_sample(DatasetSample(sample_id=a.sample_id, input="b"))
    assert [s.input for s in svc.all_samples()] == ["a"]
    # tampered after construction
    bad = DatasetSample(input="ok")
    bad.input = {"api_key": "SECRET"}
    with pytest.raises(ValueError) as e:
        svc.add_sample(bad)
    assert "SECRET" not in str(e.value)
    svc._samples = "abc"
    assert svc.all_samples() == []
    svc.add_sample(DatasetSample(input="c"))
    assert [s.input for s in svc.all_samples()] == ["c"]
    svc._samples[123] = "junk"
    assert [s.input for s in svc.all_samples()] == ["c"]


def test_builder_bare_string_and_garbage_feedback():
    b = DatasetBuilder()
    for bad in ("abc", None, 123, {"a": 1}):
        with pytest.raises(ValueError):
            b.build_from_feedback(bad)
    for bad in ([NS()], [fb(input_context={"secret": 1})],
                [fb(score="0.9")], [fb(score=float("inf"))],
                ["x"], [None]):
        with pytest.raises(ValueError):
            b.build_from_feedback(bad)


def test_builder_atomic_no_partial():
    svc = DatasetService()
    b = DatasetBuilder(svc)
    with pytest.raises(ValueError):
        b.build_from_feedback([fb(), fb(score=999)])
    assert svc.all_samples() == []


def test_repository_garbage():
    b = DatasetBuilder()
    for repo in (None, NS(), NS(all="x"), NS(all=lambda: "abc"),
                 NS(all=lambda: None)):
        with pytest.raises(ValueError):
            b.build_all_from_repository(repo)
    ok = b.build_all_from_repository(NS(all=lambda: [fb()]))
    assert len(ok) == 1 and ok[0].label == "pos"


def test_service_from_feedback_and_legit():
    svc = DatasetService()
    s = svc.from_feedback(fb())
    assert s.input == "in" and s.output == "out"
    assert s.quality_score == 0.9
    with pytest.raises(ValueError):
        svc.from_feedback(fb(human_label={"x": "SECRET"}))
    assert len(svc.all_samples()) == 1
