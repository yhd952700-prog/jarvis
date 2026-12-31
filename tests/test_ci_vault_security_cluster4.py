"""ci-vault-security-cluster4: leet reserved identity refused
on token subject/jti/issuer/audience faces (auth-check-k rule
the token face had not followed)."""
import pytest

from src.common.token_value import (
    audience_or_raise, issuer_or_raise, jti_or_none,
    subject_or_none)

LEET_RESERVED = ("nu11", "n0ne", "undef1ned", "gl0bal_legacy")


def test_leet_reserved_subject_and_jti_refused():
    for bad in LEET_RESERVED:
        assert subject_or_none(bad) is None
        assert jti_or_none(bad) is None
        assert subject_or_none("human:" + bad) is None


def test_leet_reserved_issuer_and_audience_refused():
    for bad in LEET_RESERVED + ("null", "none", "undefined"):
        with pytest.raises(ValueError):
            issuer_or_raise(bad)
        with pytest.raises(ValueError):
            audience_or_raise(bad)


def test_real_identities_keep():
    assert subject_or_none("alice") == "alice"
    assert subject_or_none("human:alice") == "human:alice"
    assert subject_or_none("alice@example.com") == \
        "alice@example.com"
    assert jti_or_none("abc-123") == "abc-123"
    assert issuer_or_raise("jarvis-issuer") == "jarvis-issuer"
    assert audience_or_raise("api") == "api"
