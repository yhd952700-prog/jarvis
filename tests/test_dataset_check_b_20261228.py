"""dataset-check-b guards: residual shapes fail-closed (20261228)."""
from types import SimpleNamespace as NS
from uuid import UUID

import pytest

from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService

TOK = "sk-" + "A" * 24


def test_secret_split_secret_and_shadow_text_refused():
    for kw in ({"input": f"key is {TOK}"},
               {"output": "s.k-" + "B" * 24},
               {"context": "ghp/." + "C" * 24},
               {"label": TOK},
               {"input": "a\ue000b"},          # PUA
               {"input": "a\u202eb"},          # bidi override
               {"input": "a\u200bb"},          # zero-width space
               {"input": "\u0301abc"},         # leading mark
               {"label": "pos\ue001"}):
        with pytest.raises(ValueError):
            DatasetSample(**kw)
    ok = DatasetSample(input="café 中文 docs/guide: intro",
                       label="positive")
    assert ok.label == "positive"


def test_quality_exact_giant_and_negzero():
    with pytest.raises(ValueError):
        DatasetSample(quality_score=10**400)
    class EvilFloat(float):
        def __float__(self):
            raise RuntimeError("SECRET float")
    with pytest.raises(ValueError):
        DatasetSample(quality_score=EvilFloat(0.5))
    assert repr(DatasetSample(quality_score=-0.0).quality_score) == "0.0"
    assert DatasetSample(quality_score=1).quality_score == 1.0


def test_stamp_canonical_and_not_future_or_ancient():
    for bad in ("9999-12-31T00:00:00+00:00", "0001-01-01",
                "20261228", "2026-W01-1", " 2026-12-28 ",
                "２０２６-12-28"):
        with pytest.raises(ValueError):
            DatasetSample(created_at=bad)
    assert DatasetSample(
        created_at="2026-12-28T09:00:00Z").created_at
    assert DatasetSample(created_at="2026-12-28").created_at


def test_label_and_id_second_spellings():
    # Padded / fullwidth / case-shadow labels fold to one class.
    assert DatasetSample(label="  Positive  ").label == "positive"
    assert DatasetSample(label="ｐｏｓｉｔｉｖｅ").label == "positive"
    assert DatasetSample(label="").label is None
    assert DatasetSample(input="   ").input is None
    for kw in ({"label": "agent:alice"},
               {"label": "alice::$DATA"},
               {"label": "alice%3aads"},
               {"label": "CON"},
               {"sample_id": "{12345678-1234-5678-1234-567812345678}"},
               {"sample_id": "urn:uuid:12345678-1234-5678-1234-567812345678"},
               {"sample_id": "12345678123456781234567812345678"},
               {"sample_id": " 12345678-1234-5678-1234-567812345678 "}):
        with pytest.raises(ValueError):
            DatasetSample(**kw)
    # Uppercase canonical UUID still normalises (stock rows).
    assert DatasetSample(
        sample_id="12345678-1234-5678-1234-567812345678".upper()
    ).sample_id == "12345678-1234-5678-1234-567812345678"


def test_evil_hooks_batch_and_table_key_fail_closed():
    class EvilStr(str):
        def __len__(self):
            raise RuntimeError("SECRET len")
    with pytest.raises(ValueError):
        DatasetSample(input=EvilStr("x"))

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("SECRET iter")
    with pytest.raises(ValueError):
        DatasetService().add_many(EvilList([DatasetSample(input="x")]))

    svc = DatasetService()
    svc.add_sample(DatasetSample(input="a"))
    row = next(iter(svc._samples.values()))

    class EvilKey:
        def __hash__(self):
            return hash(UUID(int=999))
        def __eq__(self, other):
            raise RuntimeError("SECRET eq")
        def __str__(self):
            raise RuntimeError("SECRET str")
    svc._samples = {EvilKey(): row}
    assert svc.all_samples() == []          # evil key row skipped
    svc.add_sample(DatasetSample(input="b"))  # no crash, no fake dup
    assert [r.input for r in svc.all_samples()] == ["b"]


def test_legit_feedback_still_works():
    svc = DatasetService()
    fb = NS(input_context="in", ai_output="out",
            human_label="Positive", score=0.9,
            created_at="2026-12-28T09:00:00+00:00")
    sample = svc.from_feedback(fb)
    assert sample.label == "positive"
    assert len(svc.all_samples()) == 1
