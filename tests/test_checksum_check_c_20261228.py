"""checksum-check-c guards: evil hooks, etag shape, backup digest."""
import base64
import hashlib


class _Evil(str):
    """strip() answers differently per call (TOCTOU ride)."""

    def __init__(self, good):
        super().__init__()
        self.good = good
        self.n = 0

    def strip(self, *a):
        self.n += 1
        return self.good if self.n % 2 else "sk-secretsecretsecretsecret"


def test_digest_evil_subclass_never_rides():
    from src.common.checksum_value import (
        judged_content_md5, judged_etag, judged_md5_hex, judged_sha1_hex)
    from src.common.hash_value import judged_sha256, sha256_matches
    assert judged_md5_hex(_Evil("a" * 32)) is None
    assert judged_sha1_hex(_Evil("b" * 40)) is None
    assert judged_sha256(_Evil("c" * 64)) is None
    assert not sha256_matches("c" * 64, _Evil("c" * 64))
    raw = hashlib.md5(b"x", usedforsecurity=False).digest()
    assert judged_content_md5(_Evil(base64.b64encode(raw).decode())) is None
    assert judged_etag(_Evil('"abc"')) is None
    # shadow-whitespace padding is not the digest spelling
    assert judged_md5_hex("\u00a0" + "a" * 32) is None
    assert judged_sha256("\u2003" + "c" * 64) is None
    assert judged_md5_hex(" " + "A" * 32 + " ") == "a" * 32


def test_etag_shape_and_secret():
    from src.common.checksum_value import judged_etag
    assert judged_etag('"abc"') == '"abc"'
    assert judged_etag('W/"abc"') == 'W/"abc"'
    assert judged_etag('w/"abc"') == 'W/"abc"'
    assert judged_etag("12345") == "12345"
    assert judged_etag('"café"') == '"café"'
    for bad in ("W/", '""', "W/abc", 'a"b', "*", '"a"b"',
                "sk-1234567890abcdefghij", "\ue000abc", "abc\ufffd",
                "\u00a0\"abc\"", "a\u200bb"):
        assert judged_etag(bad) is None, bad


def test_backup_checksum_real_sha256_only():
    from src.common.backup_value import judged_checksum
    assert judged_checksum("") == ""
    assert judged_checksum(None) == ""
    assert judged_checksum("A" * 64) == "a" * 64
    for bad in ("hello", "abc123", "a" * 63, "sha256:" + "a" * 64,
                "a" * 128, _Evil("a" * 64)):
        assert judged_checksum(bad) is None, bad


def test_if_none_match_exact_weak_and_star():
    from src.gateway.console_static import _if_none_match_matches
    assert _if_none_match_matches('"abc"', '"abc"')
    assert _if_none_match_matches('W/"abc"', '"abc"')
    assert _if_none_match_matches('"x", "abc"', '"abc"')
    assert _if_none_match_matches("*", '"abc"')
    assert not _if_none_match_matches('W/ "abc"', '"abc"')
    assert not _if_none_match_matches('"x", *', '"abc"')
    assert _if_none_match_matches('w/"abc"', '"abc"')
