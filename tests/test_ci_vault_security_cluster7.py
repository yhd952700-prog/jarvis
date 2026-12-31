"""Leet reserved refused at the principal authority + proxy host.

reserved_principal_identity is the one authority ~157 call sites
delegate to, yet it only refused exact null/none/undefined:
nu11/n0ne/undef1ned/gl0bal_legacy posed as real principals on
every delegating face.  The proxy host face likewise refused
exact placeholders but accepted the leet respelling as a host.
Judgement delegates to the catalog leet-reserved authority;
real identities and hosts keep.
"""
from src.common.principal_names import reserved_principal_identity
from src.common.proxy_value import proxy_url_or_none

LEET = ("nu11", "n0ne", "undef1ned", "gl0bal_legacy",
        "__unassign3d__", "Nu11")


def test_leet_reserved_refused_at_principal_authority():
    for bad in LEET:
        assert reserved_principal_identity(bad) is True
    assert reserved_principal_identity("null") is True
    assert reserved_principal_identity("human:alice") is True


def test_leet_reserved_proxy_host_refused():
    for bad in LEET:
        assert proxy_url_or_none(f"http://{bad}:8080") is None


def test_real_values_keep():
    assert reserved_principal_identity("alice") is False
    assert reserved_principal_identity("alice-42") is False
    assert reserved_principal_identity("jarvis.local.heartbeat",
                                       allow_dotted_system=True) is False
    assert proxy_url_or_none("http://example.com:8080") == \
        "http://example.com:8080"
    assert proxy_url_or_none("http://proxy-42:8080") == \
        "http://proxy-42:8080"
