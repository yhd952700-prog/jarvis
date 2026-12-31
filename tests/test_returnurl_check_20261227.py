"""returnurl-check 20261227: URL/origin authority exact-shape residual.

Probe-proven defects: evil str subclass len/strip hooks forge origin
identity and bypass the length cap; garbage allowed_schemes crashes
with AttributeError / hooks; giant port digits leak bare ValueError;
double trailing-dot host canonicalizes in host but not normalized;
surrogate/bidi text silently dropped or rides normalized.
"""
import pytest

from src.common.cors_value import cors_origin_or_none
from src.common.origin_value import (
    canonical_origin_or_empty,
    parse_origin_or_none,
    same_origin_as_host,
)
from src.common.url_parse import UrlParseError, parse_absolute_url


class EvilStr(str):
    def __len__(self):
        return 5

    def strip(self, *args):
        return "https://evil.example"

    def lower(self):
        return "https"


def test_evil_subclass_never_forges_identity_or_bypasses_cap():
    long_url = "https://example.com/" + "a" * 20000
    with pytest.raises(UrlParseError):
        parse_absolute_url(EvilStr(long_url))
    with pytest.raises(UrlParseError):
        parse_absolute_url(EvilStr("https://example.com/"))
    assert parse_origin_or_none(EvilStr("https://good.example")) is None
    assert canonical_origin_or_empty(EvilStr("https://good.example")) == ""
    assert cors_origin_or_none(EvilStr("https://good.example")) is None
    assert same_origin_as_host(
        "https://example.com", EvilStr("example.com")) is False
    # legit exact shapes still pass
    assert parse_absolute_url("https://example.com/").host == "example.com"
    assert canonical_origin_or_empty(
        "https://example.com") == "https://example.com:443"


def test_allowed_schemes_garbage_is_judged_not_crashing():
    for bad in ("https", [None], [EvilStr("https")], ["x"] * 1000,
                [123], {"https": 1}, 42):
        with pytest.raises(UrlParseError):
            parse_absolute_url("https://example.com/", allowed_schemes=bad)
    assert parse_absolute_url(
        "https://example.com/",
        allowed_schemes=("http", "HTTPS")).scheme == "https"
    with pytest.raises(UrlParseError):
        parse_absolute_url("ftp://example.com/",
                           allowed_schemes=("http", "https"))


def test_giant_port_digits_raise_url_parse_error():
    for url in ("https://example.com:" + "0" * 5000 + "443/",
                "https://[::1]:" + "9" * 5000 + "/",
                "https://example.com:99999/"):
        with pytest.raises(UrlParseError):
            parse_absolute_url(url)
    assert parse_absolute_url(
        "https://example.com:0443/").explicit_port == 443


def test_double_trailing_dot_host_refused_single_kept():
    for url in ("https://example.com../", "https://example.com.../",
                "https://127.0.0.1../"):
        with pytest.raises(UrlParseError):
            parse_absolute_url(url)
    assert canonical_origin_or_empty("https://example.com../") == ""
    assert parse_absolute_url("https://example.com./").host == "example.com"


def test_surrogate_and_bidi_text_refused():
    for url in ("https://example.com/\ud800",
                "https://example.com/\u202eevil",
                "https://example.com/?q=\u2066x",
                "https://example.com/#\u200f"):
        with pytest.raises(UrlParseError):
            parse_absolute_url(url)
    # ordinary unicode path still parses
    assert parse_absolute_url("https://example.com/café").host == "example.com"
