"""PaddleOCR audit guard (queue 115, Apache-2.0 design learned).

PaddleOCR runs detection then recognition, PP-Structure adds
layout/table/formula stages, language packs are explicit, and
models auto-download on first use. Jarvis OCR may run only
with a pinned local model, no unapproved weight download, a
named language, a declared confidence floor, bounded pages,
and no structured-output claim without the structure stage.
Garbage reads None and never runs.
"""
from src.common.ocr_value import (
    judged_ocr_pipeline,
    ocr_pipeline_may_run,
)

GOOD = dict(
    model_pinned_local=True,
    auto_download=False,
    owner_approved_download=False,
    language="ch",
    confidence_floor=0.5,
    pages=12,
    claims_structure=True,
    structure_stage=True,
)


def test_pinned_local_pipeline_runs():
    assert judged_ocr_pipeline(**GOOD) == "run"
    assert ocr_pipeline_may_run(**GOOD) is True
    assert judged_ocr_pipeline(**{
        **GOOD, "claims_structure": False,
        "structure_stage": False}) == "run"


def test_unapproved_download_and_unpinned_refused():
    assert judged_ocr_pipeline(**{
        **GOOD, "auto_download": True,
    }) == "refuse_unapproved_model_download"
    assert judged_ocr_pipeline(**{
        **GOOD, "model_pinned_local": False,
    }) == "refuse_unpinned_model"


def test_language_and_confidence_floor_required():
    assert judged_ocr_pipeline(**{
        **GOOD, "language": "",
    }) == "refuse_unnamed_language"
    assert judged_ocr_pipeline(**{
        **GOOD, "language": "*",
    }) == "refuse_unnamed_language"
    assert judged_ocr_pipeline(**{
        **GOOD, "confidence_floor": 0,
    }) == "refuse_confidence_floor"
    assert judged_ocr_pipeline(**{
        **GOOD, "confidence_floor": 1.5,
    }) == "refuse_confidence_floor"


def test_page_bound_and_structure_claim():
    assert judged_ocr_pipeline(**{
        **GOOD, "pages": 501,
    }) == "refuse_page_count"
    assert judged_ocr_pipeline(**{
        **GOOD, "pages": 0,
    }) == "refuse_page_count"
    assert judged_ocr_pipeline(**{
        **GOOD, "structure_stage": False,
    }) == "refuse_structure_claim_without_stage"


def test_garbage_reads_none_never_runs():
    for bad in (
        {**GOOD, "model_pinned_local": "yes"},
        {**GOOD, "auto_download": 1},
        {**GOOD, "language": 115},
        {**GOOD, "confidence_floor": "0.5"},
        {**GOOD, "confidence_floor": True},
        {**GOOD, "pages": "12"},
        {**GOOD, "pages": True},
        {**GOOD, "claims_structure": "yes"},
    ):
        assert judged_ocr_pipeline(**bad) is None
        assert ocr_pipeline_may_run(**bad) is False
