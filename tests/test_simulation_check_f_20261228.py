"""simulation-check-f guards: variant/homoglyph/overlay/namespace
identity, synonym secret key/value in params, variant-separator
synonym secret text, leet error key."""
from src.common.simulation_value import (
    chaos_error_text, chaos_evidence_or_none,
    chaos_passed_evidence_or_none, chaos_text_or_none,
    judged_simulation_params, judged_simulation_space,
    last_content_or_none, simulation_error_parts)

VARIANT = ["alice•bob", "alice⁄bob", "alice⧵bob", "alice⦂bob",
           "alice⸱bob", "alice։bob", "alice।bob", "alice∷bob",
           "alice˸bob", "аlice", "ɑlice", "a̶lice",
           "subject:alice", "login:alice", "human•alice"]


def test_variant_identity_refused():
    for name in VARIANT:
        assert last_content_or_none(
            [{"role": "user", "name": name,
              "content": "hi"}]) is None, name
        assert judged_simulation_space(name) is None, name
        assert chaos_evidence_or_none({name: 1}) is None, name
    for name in ["alice.bob", "mary-ann", "café"]:
        assert last_content_or_none(
            [{"role": "user", "name": name,
              "content": "hi"}]) == "hi", name
    assert judged_simulation_space("team-a") == "team-a"
    assert chaos_evidence_or_none({"author": 1}) == {"author": 1}


def test_synonym_secret_params_dropped():
    for key in ["magic_link", "invite_code", "reset_code",
                "verification_code", "session_token"]:
        assert judged_simulation_params(
            {key: "abcdefgh" + "12345678", "rows": 2}) == {"rows": 2}, key
    assert judged_simulation_params(
        {"token_count": 3}) == {"token_count": 3}
    assert judged_simulation_params(
        {"note": "magic•link " + "abcdefgh" + "12345678",
         "rows": 2}) == {"rows": 2}
    parts = simulation_error_parts({
        "name": "ChaosDrillCoreError", "reason": "space_mismatch",
        "params": {"magic_link": "abcdefgh" + "12345678", "rows": 2}})
    assert parts["params"] == {"rows": 2}


def test_variant_separator_synonym_secret_text():
    for text in ["magic•link " + "abcdefgh" + "12345678",
                 "magic/link " + "abcdefgh" + "12345678",
                 "invite⁄code " + "abcdefgh" + "12345678"]:
        assert chaos_text_or_none(text, 512) is None, text
        assert chaos_error_text(text) == "Error: [redacted]", text
    assert chaos_text_or_none("password manager notes", 512)


def test_leet_error_key_not_passed():
    for key in ["3rror", "err0r"]:
        assert chaos_passed_evidence_or_none(
            {key: "x", "rows": 2}) is None, key
    assert chaos_passed_evidence_or_none({"rows": 2}) == {"rows": 2}


def test_global_legacy_sentinel_kept():
    assert judged_simulation_space("global_legacy") == "global_legacy"
    assert judged_simulation_space(None) == "global_legacy"
