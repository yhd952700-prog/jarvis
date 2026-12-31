"""egress-check-e guards: internal allowlist / explicit proxy / shadow keys."""
from datetime import datetime

import pytest

from src.ai import net_guard as ng
from src.common.admin_value import admin_text_or_none


@pytest.fixture(autouse=True)
def _no_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_NET_GUARD_ALLOWLIST_FILE",
                       str(tmp_path / "none.json"))
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}
    yield
    ng.refresh_owner_allowlist()
    ng._PIN_STATE.pins = {}


def test_allowlist_rejects_internal_suffix_hosts():
    # Internal names resolve inside a proxy; allowlisting one
    # resurrects the proxied DNS-layer skip for metadata/LAN names.
    for host in ("metadata.google.internal", "foo.local", "foo.onion",
                 "foo.corp", "foo.home.arpa", "foo.internal."):
        normalized, error = ng.validate_allowlist_entry(
            {"host": host, "label": "x endpoint", "reason": "testing"})
        assert normalized is None and error, host
    normalized, error = ng.validate_allowlist_entry(
        {"host": "api.example.com", "label": "x endpoint",
         "reason": "testing"})
    assert error is None and normalized["host"] == "api.example.com"


def test_explicit_proxy_never_falls_back_to_env(monkeypatch):
    # An explicit empty/garbage proxy means the client direct-connects
    # or fails; judging env proxy instead skips the DNS layer.
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:7890")
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    for explicit in ("", "garbage", "direct://"):
        assert ng.request_uses_proxy(
            "https://example.com/", explicit_proxy=explicit,
            trust_env=True) is False, explicit
    assert ng.request_uses_proxy(
        "https://example.com/",
        explicit_proxy="http://127.0.0.1:7890", trust_env=True) is True
    assert ng.request_uses_proxy(
        "https://example.com/", explicit_proxy=None,
        trust_env=True) is True


def test_allowlist_entry_shadow_duplicate_keys_rejected():
    base = {"host": "api.example.com", "label": "x endpoint",
            "reason": "testing"}
    for shadow in ({"ｈost": "metadata.google.internal"},
                   {"ｌabel": "y"}, {"ｅｘpires_at": "2020-01-01"},
                   {"HOST": "evil.example.com"}):
        normalized, error = ng.validate_allowlist_entry({**base, **shadow})
        assert normalized is None and error, shadow
    normalized, error = ng.validate_allowlist_entry(base)
    assert error is None and normalized["host"] == "api.example.com"


def test_admin_text_separator_split_secret_any_punctuation():
    for sep in ("\\", ":", "|", "#", "@", ",", ";", "(", ")", "~",
                "+", "="):
        assert admin_text_or_none("sk-" + sep + "A" * 32, 200) is None, sep
    assert admin_text_or_none("café 端点", 200) == "café 端点"
    assert admin_text_or_none("docs/guide: intro", 200) is not None


def test_entry_expired_evil_now_and_raw_shapes():
    class EvilNow(datetime):
        @property
        def tzinfo(self):
            raise RuntimeError("boom")

    # Evil datetime subclass hooks never run; garbage now reads the
    # real clock, far-future entry stays unexpired, past stays expired.
    assert ng._entry_expired(
        {"expires_at": "2999-01-01"}, now=EvilNow(2026, 1, 1)) is False
    assert ng._entry_expired(
        {"expires_at": "2020-01-01"}, now=EvilNow(2026, 1, 1)) is True

    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError("boom")

    assert ng._entry_expired({"expires_at": EvilStr("")}) is True
