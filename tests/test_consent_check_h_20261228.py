"""Consent check h: alias/path identity, split secret, PUA, epoch."""
from src.common.grant_value import (
    consent_epoch_or_none, consent_evidence_or_none,
    consent_map_or_empty, consent_scope_or_none, grant_id_or_none,
    grant_reason_or_none, stored_grant_ids)
from src.compliance.gdpr import ConsentManager, ConsentRecord, ConsentStatus

SECRET_TAIL = "A" * 24


def test_windows_alias_and_path_identity_refuse():
    for alias in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                  "alice.", "a/b", "a\\b", "../alice", "alice/../bob",
                  "/alice", "CON .txt"):
        assert grant_id_or_none(alias) is None, alias
    assert consent_scope_or_none(["CON"]) is None
    assert consent_map_or_empty({"CON": True, "alice.": True}) == {}
    assert stored_grant_ids(["CON", "../alice", "alice"]) == ["alice"]
    # Legit shapes keep: version dot, model colon, email, spaces.
    assert grant_id_or_none("1.0") == "1.0"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("alice@example.com") == "alice@example.com"
    assert grant_id_or_none("marketing emails") == "marketing emails"
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("中文用户") == "中文用户"
    assert grant_id_or_none("con artist") == "con artist"


def test_separator_split_secret_refuses_everywhere():
    for shape in ("sk-." + SECRET_TAIL, "s.k-" + SECRET_TAIL,
                  "sk·-" + SECRET_TAIL, "sk_-" + SECRET_TAIL,
                  "ghp/." + "A" * 36):
        assert grant_id_or_none(shape) is None, shape
        assert grant_reason_or_none("ok " + shape + " end") is None
        assert consent_evidence_or_none(
            "ua " + shape, 1024) is None
    assert grant_reason_or_none("user asked by email") == \
        "user asked by email"
    assert consent_evidence_or_none("Mozilla/5.0", 1024) == "Mozilla/5.0"


def test_private_use_and_unassigned_refuse():
    for shape in ("\ue000alice", "alice\ue000", "\u0378alice"):
        assert grant_id_or_none(shape) is None, repr(shape)
    assert grant_reason_or_none("ok \ue000x") is None
    assert consent_evidence_or_none("ua \ue000x", 1024) is None
    assert grant_id_or_none("café") == "café"


def test_far_future_epoch_is_garbage_not_never_expire():
    assert consent_epoch_or_none(253402300799) is None  # year 9999
    assert consent_epoch_or_none(4102444800) == 4102444800.0  # 2100
    assert consent_epoch_or_none(1700000000) == 1700000000.0
    manager = ConsentManager()
    manager._consents = {"alice": [ConsentRecord(
        consent_id="c1", user_id="alice", purpose="marketing",
        status=ConsentStatus.GRANTED, granted_at=1700000000.0,
        expires_at=253402300799.0, scope=["email"],
        method="web", version="1.0")]}
    assert manager.has_consent("alice", "marketing", "email") is False
