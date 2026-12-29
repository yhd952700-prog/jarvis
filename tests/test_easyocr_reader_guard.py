"""EasyOCR audit guard (queue 118, Apache-2.0 design learned).

EasyOCR Reader takes a language list (English compatible with
every language, shared-script languages usually compatible,
not all combinations allowed), auto-downloads detection and
recognition weights to ~/.EasyOCR/model on first use
(download_enabled / model_storage_directory configurable),
and runs GPU or CPU. Jarvis multilingual OCR may run only
with named compatible languages, no unapproved weight
download, an owner-approved model directory, a named device
that really exists (no silent GPU claim), and no paragraph
merge when per-line confidence is required. Garbage reads
None and never runs.
"""
from src.common.ocr_value import (
    judged_multilingual_reader,
    multilingual_reader_may_run,
)

GOOD = dict(
    languages=("ch_sim", "en"),
    download_enabled=False,
    owner_approved_download=False,
    model_dir_owner_approved=True,
    device="cpu",
    gpu_present=False,
    paragraph_merge=False,
    confidence_required=True,
)


def test_compatible_reader_runs():
    assert judged_multilingual_reader(**GOOD) == "run"
    assert multilingual_reader_may_run(**GOOD) is True
    # shared-script latin pair and english-with-anything run
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("fr", "de", "en")}) == "run"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("ja",)}) == "run"
    assert judged_multilingual_reader(**{
        **GOOD, "device": "gpu", "gpu_present": True}) == "run"


def test_incompatible_and_unknown_languages_refused():
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("ch_sim", "ja"),
    }) == "refuse_incompatible_language_scripts"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("ch_sim", "ch_tra"),
    }) == "refuse_incompatible_language_scripts"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("xx",),
    }) == "refuse_unknown_language_code"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": (),
    }) == "refuse_language_count"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("en", "fr", "de", "es", "it"),
    }) == "refuse_language_count"
    assert judged_multilingual_reader(**{
        **GOOD, "languages": ("en", "en"),
    }) == "refuse_duplicate_language"


def test_download_and_model_dir_need_owner():
    assert judged_multilingual_reader(**{
        **GOOD, "download_enabled": True,
    }) == "refuse_unapproved_model_download"
    assert judged_multilingual_reader(**{
        **GOOD, "download_enabled": True,
        "owner_approved_download": True}) == "run"
    assert judged_multilingual_reader(**{
        **GOOD, "model_dir_owner_approved": False,
    }) == "refuse_unapproved_model_directory"


def test_device_and_paragraph_claims_named():
    assert judged_multilingual_reader(**{
        **GOOD, "device": "gpu",
    }) == "refuse_gpu_claim_without_gpu"
    assert judged_multilingual_reader(**{
        **GOOD, "device": "tpu",
    }) == "refuse_unknown_device"
    assert judged_multilingual_reader(**{
        **GOOD, "paragraph_merge": True,
    }) == "refuse_paragraph_merge_drops_confidence"
    assert judged_multilingual_reader(**{
        **GOOD, "paragraph_merge": True,
        "confidence_required": False}) == "run"


def test_garbage_reads_none_never_runs():
    for bad in (
        {**GOOD, "languages": "ch_sim"},
        {**GOOD, "languages": (118,)},
        {**GOOD, "download_enabled": 1},
        {**GOOD, "model_dir_owner_approved": "yes"},
        {**GOOD, "device": None},
        {**GOOD, "gpu_present": 0},
        {**GOOD, "paragraph_merge": "yes"},
        {**GOOD, "confidence_required": 1},
    ):
        assert judged_multilingual_reader(**bad) is None
        assert multilingual_reader_may_run(**bad) is False
