"""drill-check-h guards: residual drill shapes fail closed."""
from src.common.restore_value import clean_drill_record
from src.common.simulation_value import (
    chaos_evidence_or_none, chaos_text_or_none)

AT = "2026-12-27T00:00:00Z"
BASE = {"ok": True, "backup_id": "b1", "restored_files": 2,
        "restored_bytes": 10}
SPACE_KEYS = ("teacher account:alice", "lead human\u5bc6alice",
              "team nu11", "team gl0bal_legacy",
              "lead alice\u2022bob",
              "magic link abcdefghijklmnop",
              "magic-link-abcdefghijklmnop")


def test_space_token_key_never_rides_chaos_evidence():
    assert chaos_evidence_or_none({"author": "alice"}) == {
        "author": "alice"}
    for key in SPACE_KEYS:
        assert chaos_evidence_or_none({key: "alice"}) is None, key
        assert clean_drill_record(
            {**BASE, key: "alice"}, at=AT)["ok"] is False, key
    for key in ("Alice Smith", "read:docs guide",
                "caf\u00e9 \u2605"):
        assert chaos_evidence_or_none({key: "alice"}) == {
            key: "alice"}, key


def test_bare_email_value_keeps_labelled_refuses():
    assert clean_drill_record(
        {**BASE, "note": "alice@example.com"},
        at=AT)["ok"] is True
    assert chaos_evidence_or_none(
        {"note": "alice@example.com"}) == {
        "note": "alice@example.com"}
    assert chaos_text_or_none(
        "alice@example.com", 512) == "alice@example.com"
    for value in ("email alice@example.com",
                  "magic link abcdefghijklmnop"):
        assert clean_drill_record(
            {**BASE, "note": value}, at=AT)["ok"] is False, value
        assert chaos_evidence_or_none(
            {"note": value}) is None, value
