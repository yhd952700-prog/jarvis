"""registry-check-f guards: egress registry residual shapes fail-closed."""
from __future__ import annotations

import pytest

from src.security import egress_registry as er


def test_loopback_lookalike_public_hosts_are_not_loopback():
    assert er.is_loopback("127.evil.com") is False
    assert er.is_loopback("127.0.0.1.evil.com") is False
    assert er.is_loopback("localhost.evil.com") is False
    assert er.missing_hosts(["127.evil.com"]) == ["127.evil.com"]
    # true loopback forms stay loopback
    for host in ("127.0.0.1", "127.1", "localhost", "localhost.", "[::1]",
                 "0.0.0.0", "foo.localhost"):
        assert er.is_loopback(host) is True, host
    assert er.is_loopback("") is False
    assert er.is_loopback(None) is False
    assert er.is_loopback({"api_key": "SECRET"}) is False


def test_missing_hosts_bare_string_and_garbage():
    assert er.missing_hosts("collect.example.net") == ["collect.example.net"]
    out = er.missing_hosts([{"api_key": "SECRET"}, "API.OPENAI.COM.",
                            "api.openai.com:443", "api.x.ai", "127.0.0.1"])
    assert out == ["<invalid-host>"]
    assert "SECRET" not in repr(out)


def test_lookup_judged_host():
    assert er.lookup("API.OPENAI.COM.") is not None
    assert er.lookup("api.openai.com:443") is not None
    assert er.lookup({"api_key": "SECRET"}) is None
    assert er.lookup("api.openai.com/evil") is None
    assert er.lookup("x" * 300) is None


def test_entry_garbage_rejected():
    base = dict(feature="f", trigger="t", fields="x", personal_data="否",
                default_state="关闭")
    with pytest.raises(ValueError):
        er.EgressEntry(**{**base, "feature": {"api_key": "SECRET"}})
    with pytest.raises(ValueError):
        er.EgressEntry(**{**base, "egress": "false"})
    with pytest.raises(ValueError):
        er.EgressEntry(**{**base, "disclosed_in": "ui2-clean/index.html"})
    with pytest.raises(ValueError):
        er.EgressEntry(**{**base, "personal_data": "maybe"})
    with pytest.raises(ValueError):
        er.EgressEntry(**{**base, "disclosed_in": ("../evil.txt",)})
    ok = er.EgressEntry(**base, disclosed_in=["ui2-clean/index.html"],
                        egress=False)
    assert ok.disclosed_in == ("ui2-clean/index.html",)
    assert ok.egress is False


def test_grouped_tampered_rows_skipped_no_crash_no_secret():
    er.EGRESS_REGISTRY["bad.example.com"] = "not-entry"  # type: ignore
    er.EGRESS_REGISTRY[("api_key", "SECRET")] = er.EgressEntry(  # type: ignore
        feature="f", trigger="t", fields="x", personal_data="否",
        default_state="关闭")
    try:
        listing = er.grouped_egress()
    finally:
        er.EGRESS_REGISTRY.pop("bad.example.com", None)
        for key in list(er.EGRESS_REGISTRY):
            if not isinstance(key, str):
                del er.EGRESS_REGISTRY[key]
    assert "SECRET" not in repr(listing)
    flat = [e["host"] for g in listing["groups"] for e in g["entries"]]
    assert "bad.example.com" not in flat
    assert listing["egress_count"] == len(flat)
    assert listing["total"] == listing["egress_count"] + listing["placeholder_count"]
