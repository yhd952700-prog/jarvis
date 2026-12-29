"""Fence-check-d guards (20261228): residual fence shapes.

Variant-slash / wrapped-reserved / variant-colon executor
identities beside the bare identity, entity/injection/QP/filler
correlation spellings as a second replay key, install-status
shadow keys beside the exact verdict, filler/entity error text.
"""
from src.common.fence_value import (
    capabilities_or_none,
    correlation_or_none,
    failure_label,
    identity_or_none,
    install_status_clean,
)


def test_identity_variant_slash_wrapped_reserved_refused():
    for bad in ("alice\u2044bob", "alice\u2215bob", "alice\u29f8bob",
                "alice\u2571bob", "\u00abnull\u00bb", "\u300cnull\u300d",
                "agent\u02f8alice", "alice\u16ebbob", "alice\u17b4bob"):
        assert identity_or_none(bad) is None, repr(bad)
    assert capabilities_or_none(["alice\u2044bob"]) is None
    for good in ("alice", "exec-1", "café", "llama3:8b",
                 "host_command.submit", "100% coverage"):
        assert identity_or_none(good) is not None, good


def test_correlation_entity_injection_qp_filler_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice\u3002bob", "alice\u2010bob",
                "alice=20bob", "alice\u17b4bob", "corr\ufe0f",
                "alice\u2044bob"):
        assert correlation_or_none(bad) is None, repr(bad)
    assert correlation_or_none("host_command.submit") == \
        "host_command.submit"
    assert correlation_or_none("corr-1") == "corr-1"
    assert correlation_or_none("fish & chips") == "fish & chips"
    assert correlation_or_none("a=b") == "a=b"


def test_install_status_shadow_key_fails_closed():
    status = install_status_clean(
        {"attached": True, "Attached": False, "error": "ok"})
    assert status["attached"] is False
    status = install_status_clean(
        {"attached": True, "error": "a\u17b4b"})
    assert status["error"] is None
    status = install_status_clean(
        {"attached": True, "error": "alice&ampbob"})
    assert status["error"] is None
    status = install_status_clean({"attached": True, "error": "ok"})
    assert status["attached"] is True and status["error"] == "ok"


def test_failure_label_entity_filler_not_echoed():
    label = failure_label(ValueError("alice&ampbob failed"))
    assert "alice&ampbob" not in label
    label = failure_label(ValueError("a\u17b4b failed"))
    assert "\u17b4" not in label
    assert failure_label(ValueError("plain reason")) == \
        "ValueError: plain reason"
