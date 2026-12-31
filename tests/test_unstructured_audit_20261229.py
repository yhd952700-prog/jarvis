"""Unstructured audit guard: partition strategy judgement.

Design learned from Unstructured-IO/unstructured (Apache-2.0,
design only): partition() into typed elements, strategies
auto/fast/hi_res/ocr_only, table structure only from hi_res,
fast reads the text layer only. Their telemetry is ON by default
(import ping + per-partition ping, opt out by env before import);
Jarvis refuses unless telemetry is exact-disabled.
"""
from src.common.ingest_value import (
    judged_partition_strategy, partition_may_run)


def test_auto_resolves_deterministically():
    # text layer, no tables needed: fast
    assert judged_partition_strategy(
        "auto", "pdf", True, False, True) == "fast"
    # tables needed: hi_res is the only table-structure route
    assert judged_partition_strategy(
        "auto", "pdf", True, True, True) == "hi_res"
    # no text layer (scan): ocr_only, never fast-empty
    assert judged_partition_strategy(
        "auto", "pdf", False, False, True) == "ocr_only"
    assert judged_partition_strategy(
        "auto", "image", False, False, True) == "ocr_only"
    assert partition_may_run("auto", "pdf", True, False, True) is True


def test_fast_and_table_mismatch_refused():
    # fast on a scan silently returns empty: refused, not downgraded
    assert judged_partition_strategy(
        "fast", "pdf", False, False, True) == "refuse_no_text_layer"
    assert judged_partition_strategy(
        "fast", "image", False, False, True) == "refuse_no_text_layer"
    # fast/ocr_only recover no table structure
    assert judged_partition_strategy(
        "fast", "pdf", True, True, True) == "refuse_table_needs_hi_res"
    assert judged_partition_strategy(
        "ocr_only", "pdf", False, True, True) == \
        "refuse_table_needs_hi_res"
    assert judged_partition_strategy(
        "hi_res", "pdf", False, True, True) == "hi_res"
    assert partition_may_run("fast", "pdf", False, False, True) is False


def test_telemetry_must_be_exact_disabled():
    # default-on import/partition ping never acceptable
    for strategy in ("auto", "fast", "hi_res", "ocr_only"):
        assert judged_partition_strategy(
            strategy, "pdf", True, False, False) == "refuse_telemetry"
    assert partition_may_run("fast", "pdf", True, False, False) is False


def test_garbage_never_defaults():
    for strategy in ("AUTO", "hi-res", "vlm", "", None, 1, True):
        assert judged_partition_strategy(
            strategy, "pdf", True, False, True) is None
    for kind in ("PDF", "exe", "", None, 1):
        assert judged_partition_strategy(
            "auto", kind, True, False, True) is None
    for flag in ("true", 0, 1, None, "yes"):
        assert judged_partition_strategy(
            "auto", "pdf", flag, False, True) is None
        assert judged_partition_strategy(
            "auto", "pdf", True, flag, True) is None
        assert judged_partition_strategy(
            "auto", "pdf", True, False, flag) is None
