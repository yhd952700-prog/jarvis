"""Phishing judgement sole authority is the TS core
(dual268 A): src/security/phishing.py judges through
sidecar/src/phishing-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.phishing_judgement as contract
from src.security.phishing import assess_text, assess_url


def test_assess_url_verdicts():
    r = assess_url("https://www.paypal.com/account",
                   known_domains=["paypal.com"])
    assert r["verdict"] == "allow"
    assert r["host"] == "www.paypal.com"
    r = assess_url("https://paypal-secure-login.example.com/verify")
    assert r["verdict"] == "block"
    assert "brand_lookalike:paypal" in r["reasons"]
    r = assess_url("https://paypa1.com/login")
    assert r["verdict"] == "block"
    assert "brand_typosquat:paypal" in r["reasons"]
    assert assess_url("https://bit.ly/abc")["verdict"] == "warn"
    assert assess_url("javascript:alert(1)")["reasons"] == [
        "non_http_scheme"]
    assert assess_url("")["reasons"] == ["empty_or_non_string_url"]
    assert assess_url(None)["verdict"] == "block"
    r = assess_url("http://192.0.2.10/login?token=abc")
    assert "ip_host" in r["reasons"]
    assert "credential_in_query" in r["reasons"]
    assert "abc" not in str(r)


def test_assess_text_combination():
    r = assess_text(
        "URGENT: verify now, enter your password at "
        "https://paypal-secure.example.net/login",
        sender_domain="paypal.com")
    assert r["verdict"] == "block"
    assert "urgency_plus_credential_plus_link" in r["reasons"]
    assert "sender_link_domain_mismatch" in r["reasons"]
    assert assess_text("") == {"verdict": "allow", "score": 0,
                                "reasons": [], "urls": []}
    r = assess_text("see https://example.com/page")
    assert r["verdict"] == "allow"
    assert len(r["urls"]) == 1


def test_probe_errors_propagate():
    # exact-str 判定：str 子类钩子永不跑，垃圾形 fail-closed block，
    # 不再指望 evil strip 异常传播（钩子被调用本身就是洞）。
    class _EvilStr(str):
        def strip(self, *args):
            raise RuntimeError("strip boom")

    r = assess_url(_EvilStr("https://example.com/"))
    assert r["verdict"] == "block"
    assert r["reasons"] == ["empty_or_non_string_url"]


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        assess_url("https://example.com/")
    with pytest.raises(contract.SidecarUnavailableError):
        assess_text("hello https://example.com/")
