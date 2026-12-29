"""retention-check-f guards: PII text, shadow-duplicate extra
keys, fullwidth cutoff, variant archive segment, secret hash."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.retention_value import (  # noqa: E402
    archive_segment_or_none,
    cutoff_text_or_none,
    extra_copy_or_none,
    hash_text_or_none,
    text_or_none,
    warnings_or_none,
)


def test_pii_labelled_text_refused():
    for bad in ("身份证：110101199001011234", "手机号 13800138000",
                "银行卡：6222021234567890", "取件码：123456",
                "email: a@example.com", "护照号 E12345678"):
        assert text_or_none(bad) is None, bad
        assert warnings_or_none([bad]) is None, bad
        assert extra_copy_or_none({"note": bad}) is None, bad
    for good in ("held for litigation 2026", "password manager",
                 "token count is 3", "cafe reason", "中文理由"):
        assert text_or_none(good) == good, good


def test_extra_shadow_duplicate_keys_refused():
    assert extra_copy_or_none(
        {"author": "a", "author。": "b"}) is None
    assert extra_copy_or_none(
        {"author": "a", "=61uthor": "b"}) is None
    assert extra_copy_or_none(
        {"outer": {"author": "a", "Ａuthor": "b"}}) is None
    assert extra_copy_or_none(
        {"author": "a", "title": "b"}) == {"author": "a",
                                            "title": "b"}


def test_fullwidth_cutoff_folds_canonical():
    assert cutoff_text_or_none("２０２６-01-01") == "2026-01-01"
    assert cutoff_text_or_none(
        "２０２６-01-01 ０１:０２:０３") == "2026-01-01 01:02:03"
    assert cutoff_text_or_none("2026-01-01") == "2026-01-01"
    assert cutoff_text_or_none("2026‐01‐01") is None
    assert cutoff_text_or_none("2026-02-30") is None


def test_archive_segment_variant_refused():
    for bad in ("2026•01", "2026。01", "2026。", "2026=2d01",
                "аrchive", "ᴀrchive"):
        assert archive_segment_or_none(bad) is None, bad
    for good in ("2026-01", "archive_2026.txt", "café", "中文"):
        assert archive_segment_or_none(good) == good, good


def test_hash_secret_and_variant_refused():
    for bad in ("sk-abcdefghijklmnopqrst", "аbc123", "abc•123",
                "=61bc123"):
        assert hash_text_or_none(bad) is None, bad
    assert hash_text_or_none("abc123def456") == "abc123def456"
    assert hash_text_or_none("ABC123") == "ABC123"
