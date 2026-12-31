"""vault-check-i: wrapped/overlay/homoglyph identities, bare-email
identity regression, wrapped vocabulary, dict wrapped shadow keys,
addr trailing-dot/double-slash second spellings."""
from src.common.vault_value import (
    vault_actor, vault_addr, vault_claim_ids, vault_code, vault_dict,
    vault_effective_space, vault_field_name, vault_fields,
    vault_finalize_result, vault_id, vault_kv_version,
    vault_owner_space, vault_posture_name, vault_rows,
    vault_transit_key_type,
)

BAD_IDS = ["[alice]", "«alice»", "(alice)", "alice•", "alice。",
           "a\u0336lice", "аlice", "ɑlice"]


def test_wrapped_overlay_homoglyph_identity_refused():
    for bad in BAD_IDS:
        assert vault_id(bad) == "", bad
        assert vault_owner_space(bad) is None, bad
        assert vault_effective_space(bad) is None, bad
        assert vault_actor(bad, "bot:unknown") == "bot:unknown", bad
        assert vault_posture_name(bad) == "", bad
    assert vault_claim_ids(BAD_IDS + ["alice"]) == ["alice"]
    for good in ["alice", "mary-ann", "alice.bob", "café", "AT&T",
                 "llama3:8b", "bot:unknown", "human:alice"]:
        assert vault_id(good) == good, good
    assert vault_actor("alice smith", "bot:unknown") == "alice smith"


def test_bare_email_identity_kept():
    assert vault_id("alice@example.com") == "alice@example.com"
    assert vault_actor("alice@example.com", "bot:unknown") == \
        "alice@example.com"
    assert vault_owner_space("alice@example.com") == "alice@example.com"


def test_wrapped_vocabulary_reads_true_word():
    assert vault_kv_version("[2]") == 2
    assert vault_kv_version("2。") == 2
    assert vault_kv_version("[3]") == 0
    assert vault_transit_key_type("[aes256-gcm96]") == "aes256-gcm96"
    assert vault_transit_key_type("aes256-gcm96。") == "aes256-gcm96"
    assert vault_transit_key_type("garbage") == ""
    assert vault_code("[vault_error]") == "vault_error"
    assert vault_code("vault_error。") == "vault_error"
    assert vault_field_name("[name]") == "name"
    assert vault_fields(["name", "[name]"]) == ["name"]
    result = vault_finalize_result(
        {"ok": True, "outcome": "[finalized]",
         "states": {"alice": "[done]"}})
    assert result == {"ok": True, "outcome": "finalized",
                      "states": {"alice": "done"}}


def test_dict_wrapped_shadow_keys_refused():
    assert vault_dict({"name": "a", "[name]": "b"}) == {}
    assert vault_dict({"name": "a", "name。": "b"}) == {}
    assert vault_dict({"[name]": "b"}) == {}
    assert vault_rows([{"name": "a", "[name]": "b"}]) == []
    assert vault_dict({"api_key": "x"}) == {"api_key": "x"}
    assert vault_dict({"Name": "a", "name": "b"}) == \
        {"Name": "a", "name": "b"}


def test_addr_second_spelling_refused_or_normalized():
    assert vault_addr("https://vault.example.com./v1") == ""
    assert vault_addr("https://vault.example.com//v1") == ""
    assert vault_addr("https://VAULT.example.com/v1") == \
        "https://vault.example.com/v1"
    assert vault_addr("https://vault.example.com/v1") == \
        "https://vault.example.com/v1"
    assert vault_addr("http://127.0.0.1:8200") == "http://127.0.0.1:8200"
