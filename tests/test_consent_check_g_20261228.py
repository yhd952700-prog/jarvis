"""Consent check g: shadow identity is one identity."""
from src.common.grant_value import (
    consent_map_or_empty, consent_scope_or_none, grant_id_or_none,
    grant_ids_or_none, stored_grant_ids)
from src.compliance.gdpr import ConsentManager


def test_fullwidth_identity_is_one_identity():
    assert grant_id_or_none("ａｌｉｃｅ") == "alice"
    assert grant_id_or_none("ＡＬＩＣＥ") == "ALICE"
    assert grant_ids_or_none(["alice", "ａｌｉｃｅ"]) == ["alice"]
    assert stored_grant_ids(["ａｌｉｃｅ", "alice"]) == ["alice"]
    assert consent_map_or_empty(
        {"alice": True, "ａｌｉｃｅ": True}) == {"alice": True}
    assert consent_scope_or_none("ｍａｒｋｅｔｉｎｇ") == ["marketing"]
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("中文用户") == "中文用户"


def test_homoglyph_and_reserved_refuse():
    assert grant_id_or_none("аlice") is None  # Cyrillic а
    for reserved in ("null", "ｎｕｌｌ", "none", "undefined",
                     "n/a", "global_legacy",
                     "ｇｌｏｂａｌ＿ｌｅｇａｃｙ"):
        assert grant_id_or_none(reserved) is None, reserved


def test_withdrawal_reaches_fullwidth_grant():
    manager = ConsentManager()
    manager.grant_consent("ａｌｉｃｅ", "ｍａｒｋｅｔｉｎｇ",
                          scope=["ｅｍａｉｌ"])
    rows = manager.get_consent_history("alice", "marketing")
    assert len(rows) == 1
    assert rows[0].user_id == "alice"
    assert rows[0].purpose == "marketing"
    assert rows[0].scope == ["email"]
    assert manager.withdraw_consent("alice", "marketing") is not None
    assert manager.get_active_consents("ａｌｉｃｅ") == []
