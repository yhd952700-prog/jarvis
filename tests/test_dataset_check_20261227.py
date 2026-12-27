"""dataset-check guards: dataset residual shapes fail-closed (20261227)."""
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


def test_text_controls_surrogates_stamp_and_nil_id_refused():
    for kw in ({"input": "\ud800x"}, {"input": "a\x7fb"},
               {"label": "a\x85b"}, {"created_at": "not-a-date"},
               {"created_at": "2026-13-40T99:99:99"},
               {"sample_id": "00000000-0000-0000-0000-000000000000"}):
        with pytest.raises(ValueError):
            DatasetSample(**kw)
    ok = DatasetSample(input="x", created_at="2026-12-27T09:00:00+00:00")
    assert ok.created_at.startswith("2026-12-27")
    assert DatasetSample(input="x", created_at="2026-12-27").input == "x"


def test_evil_feedback_repository_and_table_fail_closed_no_echo():
    class Evil:
        @property
        def input_context(self):
            raise RuntimeError("SECRET boom")

    class EvilMap(dict):
        def get(self, k, d=None):
            raise RuntimeError("SECRET map")

    for bad in (Evil(), EvilMap()):
        with pytest.raises(ValueError) as e:
            DatasetService().from_feedback(bad)
        assert "SECRET" not in str(e.value)

    class Repo:
        @property
        def all(self):
            raise RuntimeError("SECRET repo")

    with pytest.raises(ValueError) as e:
        DatasetBuilder().build_all_from_repository(Repo())
    assert "SECRET" not in str(e.value)

    class EvilDict(dict):
        def items(self):
            raise RuntimeError("SECRET items")

    svc = DatasetService()
    svc.add_sample(DatasetSample(input="a"))
    svc._samples = EvilDict(svc._samples)
    # Evil subclass behaviour dropped, stock row kept, no crash.
    assert [r.input for r in svc.all_samples()] == ["a"]


def test_builder_tampered_service_and_partial_batch_neutral():
    b = DatasetBuilder()
    b._dataset_service = "garbage"
    with pytest.raises(ValueError):
        b.build_from_feedback([fb()])
    b._dataset_service = None
    with pytest.raises(ValueError):
        b.build_from_feedback([fb()])

    class Flaky:
        def __init__(self):
            self.added = []

        def add_sample(self, sample):
            if self.added:
                raise RuntimeError("SECRET boom")
            self.added.append(sample)

    flaky = Flaky()
    with pytest.raises(ValueError) as e:
        DatasetBuilder(flaky).build_from_feedback([fb(), fb()])
    assert "SECRET" not in str(e.value)


def test_tampered_rows_normalized_or_skipped_missing_field():
    svc = DatasetService()
    s = DatasetSample(input="x", quality_score=0.5)
    svc.add_sample(s)
    # sample-check: stored row is a copy; tamper the stored
    # row itself to keep proving read normalisation.
    stored = next(iter(svc._samples.values()))
    stored.sample_id = stored.sample_id.upper()
    stored.quality_score = 1
    rows = svc.all_samples()
    assert len(rows) == 1
    assert rows[0].sample_id == rows[0].sample_id.lower()
    assert rows[0].quality_score == 1.0
    assert isinstance(rows[0].quality_score, float)

    svc2 = DatasetService()
    s2 = DatasetSample(input="x")
    svc2.add_sample(s2)
    del next(iter(svc2._samples.values())).input
    assert svc2.all_samples() == []
    s3 = DatasetSample(input="y")
    del s3.input
    with pytest.raises(ValueError):
        DatasetService().add_sample(s3)


def test_legit_paths_still_work():
    svc = DatasetService()
    b = DatasetBuilder(svc)
    rows = b.build_from_feedback(
        [fb(created_at="2026-12-27T09:00:00Z"), fb()])
    assert len(rows) == 2
    assert len(svc.all_samples()) == 2
    assert svc.from_feedback(fb()).label == "pos"
