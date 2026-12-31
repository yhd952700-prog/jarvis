"""vault-check-j: non-ASCII namespace / leet reserved identities,
labelled PII / synonym-secret / leet-sensitive identities and
segments, dict/fields leet shadow keys, fullwidth kv and leet
known-code vocabulary, numeric-host addr second spellings."""
from src.common.vault_value import (
    vault_actor, vault_addr, vault_code, vault_dict,
    vault_effective_space, vault_fields, vault_finalize_result,
    vault_id, vault_keys, vault_kv_version, vault_owner_space,
    vault_path, vault_posture_name, vault_segment,
)

BAD_IDS = ["human密alice", "role😀alice", "agent€carol",
           "nu11", "n0ne", "undef1ned", "gl0bal_legacy",
           "身份证号-110101199001011234", "magic_link-abc123xyz",
           "invite_code-abc123", "credit-score-750", "passw0rd",
           "s3cret", "t0ken"]


def test_nonascii_namespace_leet_reserved_labelled_refused():
    for bad in BAD_IDS:
        assert vault_id(bad) == "", bad
        assert vault_owner_space(bad) is None, bad
        assert vault_effective_space(bad) is None, bad
        assert vault_actor(bad, "bot:unknown") == "bot:unknown", bad
        assert vault_posture_name(bad) == "", bad
    for good in ["alice", "alice密bob", "café", "bot:unknown",
                 "human:alice", "alice@example.com", "token_count",
                 "author", "llama3:8b"]:
        assert vault_id(good) == good, good


def test_labelled_segment_path_keys_refused():
    for bad in ["magic_link-abc123xyz", "invite_code-abc123",
                "passw0rd", "s3cret"]:
        assert vault_segment(bad) == "", bad
        assert vault_path("secret/" + bad) == "", bad
        assert vault_keys([bad, "notes"]) == ["notes"], bad
    for good in ["notes", "password-manager", "magic_link",
                 "token_count"]:
        assert vault_segment(good) == good, good


def test_dict_fields_leet_shadow_keys_refused():
    assert vault_dict({"author": "a", "4uthor": "b"}) == {}
    assert vault_dict({"name": "a", "n4me": "b"}) == {}
    assert vault_dict({"author": "a", "token_count": 3}) == \
        {"author": "a", "token_count": 3}
    assert vault_dict({"Name": "a", "name": "b"}) == \
        {"Name": "a", "name": "b"}
    assert vault_fields(["name", "n4me"]) is None
    assert vault_fields(["name", "author"]) == ["name", "author"]


def test_fullwidth_kv_and_leet_known_code_read_true_word():
    assert vault_kv_version("２") == 2
    assert vault_kv_version("１") == 1
    assert vault_code("f1nalized") == "finalized"
    assert vault_code("unavailab1e") == "unavailable"
    assert vault_code("vault_error") == "vault_error"
    result = vault_finalize_result(
        {"ok": True, "outcome": "f1nalized",
         "states": {"c1": "f1nalized"}})
    assert result == {"ok": True, "outcome": "finalized",
                      "states": {"c1": "finalized"}}


def test_numeric_host_addr_refused():
    for bad in ["https://0x7f000001:8200", "https://2130706433:8200",
                "https://0177.0.0.1:8200", "https://127.1:8200",
                "https://999.999.999.999:8200"]:
        assert vault_addr(bad) == "", bad
    assert vault_addr("https://127.0.0.1:8200") == \
        "https://127.0.0.1:8200"
    assert vault_addr("https://vault.example.com:8200") == \
        "https://vault.example.com:8200"
    assert vault_addr("http://localhost:8200") == \
        "http://localhost:8200"
