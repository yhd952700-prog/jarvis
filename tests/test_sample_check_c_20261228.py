"""sample-check-c guards: sample residual shapes (20261228).

Leet/synonym/QP secret labels rode training text while the
distill/payload faces refused them, variant/QP label spellings
split one class beside the canonical label, and invisible
format glyphs (interlinear/tag/Cf/Zl/Zp) rode sample text
while bidi controls already refused.
"""
import pytest

from src.common.data_value import feedback_fields_or_none
from src.datasets.dataset_model import DatasetSample

TOK = "a" * 24


def test_leet_synonym_qp_secrets_refused_in_sample_text():
    secrets = [
        "p@ssword: " + TOK, "s3cret=" + TOK, "t0ken: " + TOK,
        "api-k3y: " + TOK, "reset_code=" + TOK,
        "magic_link=" + TOK, "invite_code " + TOK,
        "=" + "73k-" + TOK, "=" + "67hp_" + TOK,
    ]
    for secret in secrets:
        for field in ("input", "context", "output"):
            with pytest.raises(ValueError):
                DatasetSample(**{field: secret})
    with pytest.raises(ValueError):
        DatasetSample(label="reset_code=" + TOK)
    # Prose without an assignment keeps.
    assert DatasetSample(input="password manager tips").input
    assert DatasetSample(input="token count is 3").input
    assert DatasetSample(input="café 中文 hello").input


def test_qp_secret_beyond_scan_bound_refused_in_long_text():
    # secret_shaped QP-decodes only up to 8192 chars; sample
    # text allows 20000, so a QP secret past that bound rode.
    with pytest.raises(ValueError):
        DatasetSample(input="x " * 5000 + "=" + "73k-" + TOK)
    assert DatasetSample(input="word " * 4000).input


def test_label_variant_qp_second_identity_refused():
    for bad in ("alice\u3002bob", "alice\u2010bob",
                "agent\u2236alice", "alice\u2044bob",
                "alice\u2022bob", "alice=20bob",
                "alice\u00b7bob", "alice\u2013bob",
                "well\u2010known"):
        with pytest.raises(ValueError):
            DatasetSample(label=bad)
    assert DatasetSample(label="café").label == "café"
    assert DatasetSample(label="multi word").label == "multi word"
    assert DatasetSample(label="mary-ann").label == "mary-ann"
    assert DatasetSample(label="v1.2").label == "v1.2"
    assert DatasetSample(label="中文标签").label == "中文标签"


def test_invisible_format_glyphs_refused_in_sample_text():
    for bad in ("\ufff9hello\ufffa", "hello\u2064world",
                "hello\u180eworld", "hello\U000e0041world",
                "hello\u2028world", "hello\u2029world",
                "hello\u034fworld"):
        with pytest.raises(ValueError):
            DatasetSample(input=bad)
    with pytest.raises(ValueError):
        DatasetSample(label="ali\u2064ce")
    # ZWJ emoji, variation selector and Persian ZWNJ keep.
    assert DatasetSample(
        input="family \U0001f468\u200d\U0001f469").input
    assert DatasetSample(input="heart \u2764\ufe0f").input
    assert DatasetSample(
        input="\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645").input


def test_feedback_conversion_same_judgement():
    base = {"input_context": "hi", "ai_output": "yo",
            "human_label": "pos", "score": 0.5}
    assert feedback_fields_or_none(base) is not None
    assert feedback_fields_or_none(
        {**base, "input_context": "p@ssword: " + TOK}) is None
    assert feedback_fields_or_none(
        {**base, "human_label": "alice\u3002bob"}) is None
    assert feedback_fields_or_none(
        {**base, "ai_output": "yo\ufff9x"}) is None
