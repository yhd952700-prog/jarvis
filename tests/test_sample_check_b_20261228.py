"""sample-check-b guards: sample residual shapes (20261228).

Plain/homoglyph/fullwidth secrets rode training text (only
split-secret was scanned), label edge punctuation split one
class, stamp second spellings stored verbatim, the sample
table grew and scanned unbounded, and survey text samples
redacted email/phone only while secret tokens rode out.
"""
from uuid import uuid4

import pytest

from src.common.data_value import MAX_DATASET_SAMPLES
from src.data_ops.survey_analysis import _redact
from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService

TOK = "a" * 24


def test_plain_and_shadow_secrets_refused_in_sample_text():
    secrets = [
        "ghp_" + TOK, "AKIA" + "A" * 16, "xoxb-" + "1" * 12,
        "Bearer " + TOK, "-----BEGIN PRIVATE KEY-----",
        "ｇｈｐ＿" + TOK, "ＡＫＩＡ" + "Ａ" * 16,
        "s\u043a-" + TOK, "gh\u0440_" + TOK,
        "note: ghp_" + TOK + " end",
    ]
    for secret in secrets:
        for field in ("input", "context", "output", "label"):
            with pytest.raises(ValueError):
                DatasetSample(**{field: secret})
    # Ordinary prose / café / Chinese keep.
    assert DatasetSample(input="café 中文 hello world").input
    assert DatasetSample(label="positive").label == "positive"


def test_label_edge_punctuation_second_identity_refused():
    for bad in (".alice", "alice.", ".alice.", "a..b",
                "!positive", "positive!", "-positive",
                "positive-", "_positive", "positive_"):
        with pytest.raises(ValueError):
            DatasetSample(label=bad)
    assert DatasetSample(label="v1.2").label == "v1.2"
    assert DatasetSample(label="multi word").label == "multi word"
    assert DatasetSample(label="中文标签").label == "中文标签"


def test_stamp_second_spellings_canonicalise():
    canonical = "2026-12-28T10:00:00Z"
    for spelling in ("2026-12-28T10:00:00Z",
                     "2026-12-28T10:00:00z",
                     "2026-12-28T10:00:00+00:00",
                     "2026-12-28T10:00:00-00:00",
                     "2026-12-28 10:00:00",
                     "2026-12-28T10:00",
                     "2026-12-28T10:00:00.000000Z",
                     "2026-12-28T12:00:00+02:00"):
        assert DatasetSample(
            created_at=spelling).created_at == canonical
    assert DatasetSample(
        created_at="2026-12-28").created_at == \
        "2026-12-28T00:00:00Z"
    assert DatasetSample(
        created_at="2026-12-28T10:00:00.500000Z").created_at == \
        "2026-12-28T10:00:00.500000Z"


def test_sample_table_total_cap_and_bounded_scan():
    service = DatasetService()
    filler = DatasetSample(input="x")
    service._samples = {
        uuid4(): filler for _ in range(MAX_DATASET_SAMPLES)}
    with pytest.raises(ValueError):
        service.add_sample(DatasetSample(input="y"))
    # Tampered oversized table: scan is bounded to the cap.
    service._samples = {
        uuid4(): filler
        for _ in range(MAX_DATASET_SAMPLES + 5000)}
    assert len(service.all_samples()) <= MAX_DATASET_SAMPLES


def test_survey_text_sample_secret_redacted():
    out = _redact("mail a@b.co token ghp_" + TOK)
    assert "ghp_" not in out and TOK not in out
    assert "[已脱敏]" in out and "a@b.co" not in out
    assert _redact("hello world") == "hello world"
