"""dataset-check-d guards: residual shapes fail-closed (20261228)."""
from types import SimpleNamespace as NS

import pytest

from src.common.data_value import feedback_fields_or_none, sample_fields_or_none
from src.datasets.dataset_model import DatasetSample
from src.datasets.dataset_service import DatasetService

TOK = "sk-" + "A" * 24


def test_sample_extra_payload_refused():
    s = DatasetSample(input="hello", output="world", label="ok")
    s.api_key = TOK
    assert sample_fields_or_none(s) is None
    with pytest.raises(ValueError):
        DatasetService().add_sample(s)
    s2 = DatasetSample(input="hello", output="world", label="ok")
    s2.error = "boom"
    assert sample_fields_or_none(s2) is None
    # Clean sample keeps.
    assert sample_fields_or_none(
        DatasetSample(input="hello", output="world", label="ok"))


def test_sample_property_shadow_stored_secret_refused():
    class Shadow:
        @property
        def input(self):
            return "clean text"

    sh = Shadow()
    sh.__dict__.update(
        sample_id="00000000-0000-0000-0000-000000000002",
        input="p@ssword: hunter2secret", context=None, output="ok",
        label="ok", quality_score=0.5, created_at=None)
    assert sample_fields_or_none(sh) is None


def test_pii_labelled_training_text_refused():
    for text in ("身份证号：110101199001011234", "手机号：13800138000",
                 "银行卡号：6222021234567890123", "取件码：882910",
                 "voter id: V12345678", "email: alice@example.com"):
        with pytest.raises(ValueError):
            DatasetSample(input=text, output="ok", label="ok")
    # Prose about formats / redacted placeholders keep.
    assert DatasetSample(
        input="the phone number format is 11 digits").input
    assert DatasetSample(input="身份证号：[已脱敏]").input


def test_feedback_id_fields_judged():
    base = dict(input_context="in", ai_output="out",
                human_label="pos", score=0.9)
    for bad in ({**base, "feedback_id": TOK},
                {**base, "task_id": {"x": 1}},
                {**base, "agent_id": ["evil"]},
                {**base, "workflow_id": "alice;bob"},
                {**base, "agent_id": "alice&ampbob"},
                NS(**base, feedback_id=TOK)):
        assert feedback_fields_or_none(bad) is None
    # Real id shapes keep (uuid / dotted / None).
    assert feedback_fields_or_none({
        **base, "feedback_id": "fb-1", "task_id": "task.1",
        "workflow_id": None, "agent_id": "alice"}) is not None


def test_label_homoglyph_and_zwj_second_identity_refused():
    for lab in ("аlice", "alice\u200dbob", "alice\u200cbob",
                "οk", "pаss"):
        with pytest.raises(ValueError):
            DatasetSample(label=lab)
    # Pure-script / accented / Chinese labels keep.
    assert DatasetSample(label="café").label == "café"
    assert DatasetSample(label="中文标签").label == "中文标签"
    assert DatasetSample(label="привет").label == "привет"
