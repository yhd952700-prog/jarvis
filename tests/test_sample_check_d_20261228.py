"""sample-check-d guards: sample residual shapes (20261228).

Synonym/non-ASCII namespace labels posed beside
the bare class, labelled bank/pin text rode training
samples, and feedback ids carried the same second identities
while a bare-email feedback id was refused.
"""
import pytest

from src.common.data_value import feedback_fields_or_none
from src.datasets.dataset_model import DatasetSample


def test_namespace_leet_reserved_label_refused():
    for bad in ("account密alice", "worker😀alice",
                "human密alice", "role😀alice"):
        with pytest.raises(ValueError):
            DatasetSample(label=bad)
    assert DatasetSample(label="alice密bob").label
    assert DatasetSample(label="café").label == "café"
    assert DatasetSample(label="mary-ann").label == "mary-ann"
    assert DatasetSample(label="team").label == "team"


def test_labelled_bank_pin_text_refused():
    for bad in ("bank_account-12345678", "pin code 1234",
                "my pin is 1234", "credit-score-750",
                "信用分 750", "magic.link.abc123",
                "magic/link/abc123"):
        for field in ("input", "context", "output"):
            with pytest.raises(ValueError):
                DatasetSample(**{field: bad})
        with pytest.raises(ValueError):
            DatasetSample(label=bad)
    assert DatasetSample(input="token count is 3").input
    assert DatasetSample(input="bank account explained").input
    assert DatasetSample(input="password manager tips").input


def test_feedback_id_second_identity_refused_bare_email_keeps():
    base = {"input_context": "hi", "ai_output": "yo",
            "human_label": "pos", "score": 0.5}
    for bad in ("account:alice", "person:alice", "worker:alice",
                "4ccount:alice", "human密alice", "worker😀alice",
                "nu11", "gl0bal_legacy", "bank_account-12345678"):
        assert feedback_fields_or_none(
            dict(base, feedback_id=bad)) is None
    for good in ("alice", "read:docs", "llama3:8b",
                 "alice@example.com"):
        assert feedback_fields_or_none(
            dict(base, feedback_id=good)) is not None
