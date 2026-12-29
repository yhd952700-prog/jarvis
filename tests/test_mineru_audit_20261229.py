"""MinerU audit guard: parse tier + page window judgement sole authority.

Design learned from opendatalab/MinerU (custom Apache-2.0-based licence
with thresholds/attribution; design only, no code copied): four parse
tiers matched to input kind, scanned input never on text-layer tier,
GPU tiers never silently run without GPU, long documents read in
bounded page windows with an exact continuation cursor.
"""
from src.common.ingest_value import (
    judged_page_window, judged_parse_tier, parse_tier_may_run)


def test_exact_tiers_for_matching_inputs():
    assert judged_parse_tier("flash", "pdf", False, False) == "flash"
    assert judged_parse_tier("flash", "office", False, False) == "flash"
    assert judged_parse_tier("basic", "pdf", True, False) == "basic"
    assert judged_parse_tier("basic", "image", True, False) == "basic"
    assert judged_parse_tier("standard", "pdf", True, True) == "standard"
    assert judged_parse_tier("advanced", "image", True, True) == "advanced"
    assert parse_tier_may_run("basic", "pdf", True, False) is True


def test_mismatched_tier_refused_never_downgraded():
    # office/web only flash; higher tier refused, not silently flash
    assert judged_parse_tier("basic", "office", False, True) is None
    assert judged_parse_tier("standard", "web", False, True) is None
    # scanned / image never on text-layer-only flash
    assert judged_parse_tier("flash", "pdf", True, True) is None
    assert judged_parse_tier("flash", "image", True, True) is None
    assert judged_parse_tier("flash", "image", False, True) is None
    # GPU tiers without exact GPU availability refused
    assert judged_parse_tier("standard", "pdf", False, False) is None
    assert judged_parse_tier("advanced", "pdf", False, None) is None
    assert parse_tier_may_run("standard", "pdf", False, False) is False


def test_garbage_never_defaults():
    for tier in ("FLASH", "Flash", " flash", "auto", "", None, 1, True,
                 "ｆｌａｓｈ", ["flash"]):
        assert judged_parse_tier(tier, "pdf", False, True) is None
    for kind in ("PDF", "docx", "", None, 1, "ｐｄｆ"):
        assert judged_parse_tier("flash", kind, False, True) is None
    for flag in ("false", 0, 1, None, "yes"):
        assert judged_parse_tier("flash", "pdf", flag, True) is None
        assert judged_parse_tier("standard", "pdf", False, flag) is None


def test_page_window_exact_continuation():
    assert judged_page_window(1, 10, 25) == (1, 10, 11)
    assert judged_page_window(11, 10, 25) == (11, 20, 21)
    assert judged_page_window(21, 10, 25) == (21, 25, None)
    assert judged_page_window(1, 100, 100) == (1, 100, None)
    # garbage / out-of-range / unbounded never defaults to all pages
    for args in ((0, 10, 25), (26, 10, 25), (1, 0, 25), (1, 101, 500),
                 (1, 10, 0), (True, 10, 25), (1, "10", 25),
                 (1.0, 10, 25), (None, 10, 25), (1, 10, None),
                 (-1, 10, 25)):
        assert judged_page_window(*args) is None
