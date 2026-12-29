"""MarkItDown audit guard: markdown conversion route judgement.

Design learned from microsoft/markitdown (MIT, design only): per-format
converters to Markdown, plugins disabled by default, narrowest
convert_* entry (stream/local before url), image captioning / speech
transcription / Azure routes are web-hosted and must never run
without explicit egress consent.
"""
from src.common.ingest_value import (
    judged_markdown_conversion, markdown_conversion_may_run)


def test_local_formats_run_locally():
    for fmt in ("pdf", "docx", "pptx", "xlsx", "html", "csv", "epub",
                "zip", "ipynb"):
        assert judged_markdown_conversion(
            fmt, "local", False, False, False, False) == "local"
        assert judged_markdown_conversion(
            fmt, "stream", False, False, False, False) == "local"
    assert markdown_conversion_may_run(
        "pdf", "local", False, False, False, False) is True


def test_cloud_and_url_need_egress_consent():
    # Azure / captioning / transcription route: no consent, no cloud
    assert judged_markdown_conversion(
        "pdf", "local", False, False, True, False) == "refuse_no_egress"
    assert judged_markdown_conversion(
        "image", "local", False, False, True, True) == "cloud"
    # url source fetches out: consent required even for local converter
    assert judged_markdown_conversion(
        "html", "url", False, False, False, False) == "refuse_no_egress"
    assert judged_markdown_conversion(
        "html", "url", False, False, False, True) == "local"
    assert markdown_conversion_may_run(
        "pdf", "local", False, False, True, False) is False


def test_plugins_off_by_default_untrusted_refused():
    assert judged_markdown_conversion(
        "pdf", "local", True, False, False, False) == \
        "refuse_untrusted_plugin"
    assert judged_markdown_conversion(
        "pdf", "local", True, True, False, False) == "local"


def test_garbage_never_defaults():
    for fmt in ("PDF", ".pdf", "exe", "", None, 1, True, "ｐｄｆ"):
        assert judged_markdown_conversion(
            fmt, "local", False, False, False, False) is None
    for source in ("LOCAL", "file", "", None, 1):
        assert judged_markdown_conversion(
            "pdf", source, False, False, False, False) is None
    for flag in ("false", 0, 1, None, "yes"):
        assert judged_markdown_conversion(
            "pdf", "local", flag, False, False, False) is None
        assert judged_markdown_conversion(
            "pdf", "local", False, False, flag, False) is None
        assert judged_markdown_conversion(
            "pdf", "local", False, False, False, flag) is None
