"""proxy-check-f guards: garbage-prefix caps, unicode-dot loopback,
entity/injection host identity, judged shadow duplicates."""
import ipaddress
import os

from src.common.proxy_value import (
    env_proxy_for_url, ip_in_networks, judged_no_proxy_env,
    no_proxy_bypasses, proxy_url_or_none, trusted_networks)


def test_garbage_prefix_does_not_hide_true_entries():
    garbage = ",".join(["bad;entry"] * 1000)
    assert no_proxy_bypasses(
        "alice.example.com", garbage + ",alice.example.com")
    judged = judged_no_proxy_env(garbage + ",alice.example.com")
    assert judged == "alice.example.com"
    assert trusted_networks(
        ["garbage"] * 1000 + ["127.0.0.0/8"]) == (
        ipaddress.ip_network("127.0.0.0/8"),)
    nets = [ipaddress.ip_network("10.0.0.0/8")] * 1000 + [
        ipaddress.ip_network("127.0.0.0/8")]
    assert ip_in_networks("127.0.0.1", nets)
    # duplicate prefix likewise
    dup = ",".join(["alice.example.com"] * 1000)
    assert no_proxy_bypasses("bob.example.com", dup + ",bob.example.com")
    assert judged_no_proxy_env(dup + ",bob.example.com") == (
        "alice.example.com,bob.example.com")


def test_unicode_dot_host_is_not_second_identity():
    assert proxy_url_or_none("http://localhost\u3002:8080") is None
    assert proxy_url_or_none("http://127\u30020\u30020\u30021:8080") is None
    assert proxy_url_or_none(
        "http://alice\u3002example\u3002com:8080") is None
    assert proxy_url_or_none("http://proxy.example.com:8080")
    # bypass reading folds the dot the resolver folds
    assert no_proxy_bypasses("localhost\u3002", "localhost")
    assert no_proxy_bypasses("alice\u3002example\u3002com",
                              "alice.example.com")


def test_env_loopback_unicode_dot_and_filler_never_proxy(monkeypatch):
    monkeypatch.setenv("https_proxy", "http://proxy.example.com:8080")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example.com:8080")
    monkeypatch.setenv("no_proxy", "")
    monkeypatch.setenv("NO_PROXY", "")
    assert env_proxy_for_url("https://localhost\u3002/x") is None
    assert env_proxy_for_url("https://sub\u3002localhost/x") is None
    assert env_proxy_for_url("https://localhost\u3164/x") is None
    assert env_proxy_for_url("https://alice\u3164.example.com/x") is None
    assert env_proxy_for_url("https://alice.example.com/x") == (
        "http://proxy.example.com:8080")
    assert os.environ["https_proxy"]


def test_entity_injection_host_rejected():
    for url in ("http://alice&ampbob.example.com:8080",
                "http://alice&copybob.example.com:8080",
                "http://alice;bob.example.com:8080",
                "http://alice|bob.example.com:8080",
                "http://alice,bob.example.com:8080",
                "http://user&ampname:pass@proxy.example.com:8080"):
        assert proxy_url_or_none(url) is None, url
    assert proxy_url_or_none(
        "http://user:pass@proxy.example.com:8080")
    assert proxy_url_or_none("http://my_proxy.example.com:8080")
    judged = judged_no_proxy_env(
        "alice&ampbob.example.com,alice;bob.example.com,"
        "alice.example.com")
    assert judged == "alice.example.com"
    assert not no_proxy_bypasses(
        "alice.example.com", "alice&ampbob.example.com")


def test_judged_shadow_duplicates_collapse():
    assert judged_no_proxy_env(
        "alice.example.com,ALICE.example.com,alice.example.com.") == (
        "alice.example.com")
    assert judged_no_proxy_env("*.example.com,example.com") == (
        "example.com")
