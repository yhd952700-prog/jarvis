"""drill-check-f guards: residual drill shapes fail closed."""
from src.common.restore_value import (
    clean_drill_record, judged_drill_evidence_ok)
from src.common.simulation_value import chaos_evidence_or_none

AT = "2026-12-27T00:00:00Z"
BASE = {"ok": True, "backup_id": "b1", "restored_files": 2,
        "restored_bytes": 10}
LEET_KEYS = ("session_token", "p@ssword", "passw0rd", "s3cret",
             "api-k3y", "t0ken")


def test_leet_synonym_sensitive_key_never_rides():
    assert clean_drill_record(BASE, at=AT)["ok"] is True
    for key in LEET_KEYS:
        assert clean_drill_record(
            {**BASE, key: "plainvalue"}, at=AT)["ok"] is False, key
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True}}, key: "plainvalue"}
        ) is False, key
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, "meta": {key: "plainvalue"}}}}
        ) is False, key
        assert chaos_evidence_or_none({key: "plainvalue"}) is None, key
    for key in ("author", "token_count", "country_code"):
        assert clean_drill_record(
            {**BASE, key: "plainvalue"}, at=AT)["ok"] is True, key
        if key != "token_count":  # chaos payload table already
            assert chaos_evidence_or_none({key: "plainvalue"}) == {
                key: "plainvalue"}, key


def test_variant_separator_synonym_secret_text_never_rides():
    for text in ("magic\u2022link abcdef123456",
                 "invite\u2044code abcdef123456",
                 "magic\u29f5link abcdef123456"):
        row = clean_drill_record({**BASE, "message": text}, at=AT)
        assert "abcdef123456" not in row["message"], text
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, "detail": text}}}
        ) is False, text
    row = clean_drill_record(
        {**BASE, "message": "password manager drill done"}, at=AT)
    assert row["message"] == "password manager drill done"


def test_leet_shadow_known_key_never_passes():
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}}) is True
    for key in ("0k", "st4tus", "ch3cks", "v3rdict", "r3sult"):
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True}}, key: "failed"}
        ) is False, key
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "0k": False}}}) is False


def test_leet_duplicate_check_name_is_one_check():
    assert judged_drill_evidence_ok(
        {"checks": {"author": {"ok": True}}}) is True
    assert judged_drill_evidence_ok(
        {"checks": {"author": {"ok": True},
                    "4uthor": {"ok": True}}}) is False
