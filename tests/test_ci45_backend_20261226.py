"""ci45-backend guards: judgement overreach roots (docs/CI45-BACKEND-20261226.md)."""
from src.common.compliance_value import _synonym_spaced_secret
from src.common.grant_value import grant_id_or_none
from src.common.key_value import judged_config_id
from src.common.memory_value import judged_identity, judged_limit
from src.common.redaction import pii_violations
from src.common.session_value import secret_shaped_text
from src.common.space_value import rel_path_or_none
from src.common.token_value import claim_list_or_raise, subject_or_none


def test_human_subject_keeps_claim_refuses():
    assert subject_or_none("human:alice") == "human:alice"
    assert subject_or_none("human:") is None
    assert claim_list_or_raise(["agent:invoke"], "scopes") == ["agent:invoke"]


def test_topic_identities_keep_labelled_values_refuse():
    assert judged_config_id("key1") == "key1"
    assert judged_identity("session456") == "session456"
    assert grant_id_or_none("key-001") == "key-001"
    assert grant_id_or_none("magic_link-abc123") is None
    assert grant_id_or_none("passw0rd") is None


def test_prose_after_field_name_keeps():
    assert not _synonym_spaced_secret(
        "JARVIS_JWT_SECRET, SECRET_KEY 已包裹；旧版会把包裹文本当原文使用")
    assert not _synonym_spaced_secret("API_KEY') else 'STRIPPED'")
    assert _synonym_spaced_secret("reset_code ABC123456")


def test_bare_email_and_channel_identity_keep():
    assert not secret_shaped_text("alice@example.com")
    assert rel_path_or_none(".hidden/file.txt") == ".hidden/file.txt"
    assert rel_path_or_none("docs/~draft.txt") == "docs/~draft.txt"
    assert rel_path_or_none("~root/x") is None


def test_measurement_and_id_digit_runs_not_pii():
    assert pii_violations("0.000123456789") == []
    assert pii_violations("crypto-1798546521640320-1-361882b9") == []
    assert judged_limit(-1, 10) == 0
