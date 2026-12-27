"""sample-check guards: dataset sample residual shapes (20261227)."""
from types import SimpleNamespace as NS

import pytest

from src.common.data_value import MAX_DATASET_BATCH
from src.datasets.dataset_builder import DatasetBuilder
from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService


def fb(**kw):
    base = dict(input_context="in", ai_output="out",
                human_label="pos", score=0.9, created_at=None)
    base.update(kw)
    return NS(**base)


def test_builder_custom_service_fake_partial_and_secret_refused():
    class Partial:
        def __init__(self):
            self.added = []

        def add_sample(self, sample):
            if self.added:
                raise ValueError("duplicate SECRET")
            self.added.append(sample)

    partial = Partial()
    with pytest.raises(ValueError) as e:
        DatasetBuilder(partial).build_from_feedback([fb(), fb()])
    assert "SECRET" not in str(e.value)
    assert partial.added == []

    class Fake:
        def add_many(self, samples):
            samples.clear()

    with pytest.raises(ValueError):
        DatasetBuilder(Fake()).build_from_feedback([fb()])

    class SubService(DatasetService):
        def add_many(self, samples):
            pass  # fake success, stores nothing

    with pytest.raises(ValueError):
        DatasetBuilder(SubService()).build_from_feedback([fb()])


def test_add_many_batch_cap_and_exact_sample_type():
    svc = DatasetService()
    with pytest.raises(ValueError):
        svc.add_many([DatasetSample(input=str(i))
                      for i in range(MAX_DATASET_BATCH + 1)])
    assert svc.all_samples() == []

    class SubSample(DatasetSample):
        pass

    with pytest.raises(ValueError):
        svc.add_sample(SubSample(input="x"))
    assert svc.all_samples() == []


def test_stored_and_returned_samples_are_copies():
    svc = DatasetService()
    s = DatasetSample(input="a")
    svc.add_sample(s)
    s.input = {"api_key": "SECRET"}
    rows = svc.all_samples()
    assert [r.input for r in rows] == ["a"]
    rows[0].input = {"api_key": "SECRET"}
    assert [r.input for r in svc.all_samples()] == ["a"]


def test_builder_tampered_service_type_refused_no_partial():
    svc = DatasetService()
    b = DatasetBuilder(svc)
    b._dataset_service = NS(add_many=lambda samples: None)
    with pytest.raises(ValueError):
        b.build_from_feedback([fb()])
    assert svc.all_samples() == []


def test_legit_builder_and_service_still_work():
    svc = DatasetService()
    rows = DatasetBuilder(svc).build_from_feedback([fb(), fb()])
    assert len(rows) == 2
    assert len(svc.all_samples()) == 2
    assert svc.from_feedback(fb()).label == "pos"
