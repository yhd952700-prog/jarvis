"""drill-check-e guards: residual drill shapes fail closed."""
from src.common.restore_value import (
    clean_drill_record, judged_drill_evidence_ok,
    judged_drill_history)
from src.common.simulation_value import (
    chaos_error_text, chaos_evidence_or_none,
    chaos_passed_evidence_or_none, chaos_text_or_none)

AT = "2026-12-27T00:00:00Z"
BASE = {"ok": True, "backup_id": "b1", "restored_files": 2,
        "restored_bytes": 10}
FILLER = "\u3164"
SENSITIVE = ("api_key", "connection_string", "jwt", "dsn",
             "database_url")


def test_record_sensitive_extra_key_and_format_vocab():
    assert clean_drill_record(BASE, at=AT)["ok"] is True
    for key in SENSITIVE:
        row = clean_drill_record({**BASE, key: "plainvalue"}, at=AT)
        assert row["ok"] is False, key
    for key in ("author", "token_count"):
        row = clean_drill_record({**BASE, key: "plainvalue"}, at=AT)
        assert row["ok"] is True, key
    for fmt in ("age", "legacy-lhbak", "plain"):
        row = clean_drill_record(
            {**BASE, "encryption_format": fmt}, at=AT)
        assert row["encryption_format"] == fmt
    row = clean_drill_record(
        {**BASE, "encryption_format": "&#97;ge"}, at=AT)
    assert row["encryption_format"] == "age"
    for fmt in ("garbage", "aes-256", "AGE "):
        row = clean_drill_record(
            {**BASE, "encryption_format": fmt}, at=AT)
        assert row["encryption_format"] in (None, "age"), fmt
        assert row["encryption_format"] != fmt or fmt == "age"


def test_evidence_case_shadow_and_sensitive_extra():
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}}) is True
    for payload in (
            {"checks": {"a": {"ok": True, "Ok": False}}},
            {"checks": {"a": {"ok": True}}, "Ok": False},
            {"checks": {"a": {"ok": True}}, "STATUS": "failed"},
            {"checks": {"a": {"ok": True}, "A": {"ok": True}}}):
        assert judged_drill_evidence_ok(payload) is False, payload
    for key in SENSITIVE:
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True}}, key: "plainvalue"}
        ) is False, key
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, key: "plainvalue"}}}
        ) is False, key
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "author": "plainvalue"}}}
    ) is True


def test_ancient_drill_stamp_never_passes():
    for at in ("0001-01-01T00:00:00Z", "1999-12-31T00:00:00Z"):
        assert clean_drill_record(BASE, at=at)["ok"] is False, at
        assert judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True}}, "at": at}) is False, at
        assert judged_drill_history([{**BASE, "at": at}]) == [], at
    assert clean_drill_record(BASE, at=AT)["ok"] is True


def test_chaos_filler_glyph_never_rides():
    for text in ("done" + FILLER, "done\u2800", FILLER):
        assert chaos_text_or_none(text, 512) is None, repr(text)
        assert chaos_evidence_or_none({"detail": text}) is None
    assert chaos_evidence_or_none({"a" + FILLER + "b": 1}) is None
    assert FILLER not in chaos_error_text("boom" + FILLER + "x")
    assert chaos_text_or_none("fish & chips", 512) == "fish & chips"
    assert chaos_text_or_none(
        "100% coverage", 512) == "100% coverage"


def test_chaos_variant_punct_and_sensitive_key():
    assert chaos_evidence_or_none({"recovered": True}) == {
        "recovered": True}
    for key in ("a\u3002b", "a\u2010b", "a\u00b7b", "a\uff0eb"):
        assert chaos_evidence_or_none({key: 1}) is None, repr(key)
    for key in ("connection_string", "database_url"):
        assert chaos_evidence_or_none(
            {key: "plainvalue"}) is None, key
    assert chaos_evidence_or_none({"author": "plainvalue"}) == {
        "author": "plainvalue"}


def test_chaos_passed_shadow_error_key():
    assert chaos_passed_evidence_or_none(
        {"recovered": True}) == {"recovered": True}
    for key in ("\u1d07rror", "\uff45\uff52\uff52\uff4f\uff52",
                "ERROR", "Error"):
        assert chaos_passed_evidence_or_none(
            {key: "x", "recovered": True}) is None, repr(key)
