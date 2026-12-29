"""Docling audit guard: document conversion admission sole authority.

Design learned from docling-project/docling (MIT codebase, model
licences separate; design only, no code copied): many formats into one
structured document with layout/reading-order/table recovery and
lossless JSON export. Jarvis admission: exact format/source/export,
URL source is outbound and needs owner approval, OCR-required input
never runs without OCR, model use needs its own licence checked
(code MIT does not cover weights), citation/provenance work never
takes a lossy export.
"""
from src.common.document_value import (
    document_conversion_may_run, judged_document_conversion)

OK = dict(input_format="pdf", source_kind="local_file",
          owner_approved=False, needs_ocr=False, ocr_engine="none",
          uses_model=True, model_licence_checked=True,
          export_format="json", citation_required=True)


def conv(**kw):
    args = dict(OK)
    args.update(kw)
    return judged_document_conversion(**args)


def test_exact_admission():
    assert conv() == "convert"
    assert conv(input_format="docx", export_format="markdown",
                citation_required=False) == "convert"
    assert conv(needs_ocr=True, ocr_engine="auto") == "convert"
    assert conv(source_kind="url", owner_approved=True) == "convert"
    assert conv(uses_model=False, model_licence_checked=False) == "convert"
    assert document_conversion_may_run(**OK) is True


def test_refusals_never_silent():
    # fetching a URL is outbound: unapproved never converts
    assert conv(source_kind="url") == "refuse_url_unapproved"
    assert conv(source_kind="url", owner_approved="yes") is None
    # scanned input without OCR would yield empty/garbage text
    assert conv(needs_ocr=True) == "refuse_ocr_required"
    # code MIT does not cover model weights
    assert conv(model_licence_checked=False) == "refuse_model_licence"
    # citation work needs lossless provenance, markdown drops it
    assert conv(export_format="markdown") == "refuse_lossy_export"
    assert conv(export_format="html") == "refuse_lossy_export"
    assert document_conversion_may_run(
        **{**OK, "source_kind": "url"}) is False


def test_garbage_never_defaults():
    for kw in (dict(input_format="PDF"), dict(input_format="exe"),
               dict(input_format=None), dict(source_kind="ftp"),
               dict(ocr_engine="magic"), dict(export_format="txt"),
               dict(needs_ocr=1), dict(uses_model="true"),
               dict(citation_required=None), dict(owner_approved=1),
               dict(model_licence_checked="checked")):
        assert conv(**kw) is None
