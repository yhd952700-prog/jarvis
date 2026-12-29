"""vault-check-h: entity/injection/variant identities, filler glyphs,
encoded vocabulary, shadow dict keys, garbage-prefix scans, addr variants."""
from src.common.vault_value import (
    vault_actor, vault_addr, vault_claim_ids, vault_code, vault_dict,
    vault_effective_space, vault_finalize_result, vault_id, vault_keys,
    vault_kv_version, vault_needles, vault_owner_space,
    vault_posture_name, vault_purpose, vault_rows, vault_text,
    vault_transit_key_type,
)

BAD_IDS = ["alice&ampbob", "alice&copybob", "alice;bob", "alice|bob",
           "alice,bob", "alice?bob", "alice#bob", "alice。bob",
           "alice‐bob", "alice=20bob", "%61lice", "«null»",
           "subject:alice", "alice⁄bob", "agent˸alice"]


def test_identity_second_ledger_refused():
    for bad in BAD_IDS:
        assert vault_id(bad) == "", bad
        assert vault_owner_space(bad) is None, bad
        assert vault_effective_space(bad) is None, bad
        assert vault_actor(bad, "bot:unknown") == "bot:unknown", bad
        assert vault_posture_name(bad) == "", bad
    for good in ["AT&T", "café", "alice.bob", "mary-ann", "llama3:8b",
                 "alice@example.com", "bot:unknown", "human:alice",
                 "global_legacy", "entry-1"]:
        assert vault_id(good) == good, good
    assert vault_actor("alice smith", "bot:unknown") == "alice smith"


def test_filler_glyphs_refused():
    for bad in ["aliceㅤbob", "alice⠀bob", "alice￼bob", "alice឴bob"]:
        assert vault_id(bad) == "", bad
        assert vault_text(bad) == "", bad
        assert vault_actor(bad, "bot:unknown") == "bot:unknown", bad
        assert vault_posture_name(bad) == "", bad
    assert vault_text("ㅤㅤ") == ""
    assert vault_text("real text") == "real text"
    assert "ㅤ" not in vault_purpose("do ㅤ thing")


def test_encoded_vocabulary_reads_true_word():
    assert vault_kv_version("&#50;") == 2
    assert vault_kv_version("%32") == 2
    assert vault_kv_version("=32") == 2
    assert vault_kv_version("&#51;") == 0
    assert vault_transit_key_type("aes256&#45;gcm96") == "aes256-gcm96"
    assert vault_transit_key_type("%61es256") == "aes256"
    assert vault_transit_key_type("garbage") == ""
    assert vault_code("vault&#95;error") == "vault_error"
    assert vault_code("%76ault_error") == "vault_error"


def test_dict_shadow_keys_refused():
    assert vault_dict({"name": "a", "n&#97;me": "b"}) == {}
    assert vault_dict({"name": "a", "name=20": "b"}) == {}
    assert vault_dict({"aㅤ": 1}) == {}
    assert vault_dict({"api_key": "x"}) == {"api_key": "x"}
    assert vault_dict({"Name": "a", "name": "b"}) == {"Name": "a", "name": "b"}


def test_garbage_prefix_wide_scan():
    assert vault_keys(["../evil"] * 1000 + ["real/key"]) == ["real/key"]
    assert vault_rows(["x"] * 256 + [{"a": 1}]) == [{"a": 1}]
    assert vault_claim_ids(["alice;bob"] * 64 + ["real1"]) == ["real1"]
    states = {f"bad;{i}": "done" for i in range(64)}
    states["real1"] = "done"
    result = vault_finalize_result(
        {"ok": True, "outcome": "finalized", "states": states})
    assert result["states"] == {"real1": "done"}
    assert vault_needles([""] * 64 + ["realneedle"]) == ["realneedle"]


def test_addr_variant_host_path_refused():
    for bad in ["https://vault。example.com",
                "https://vault.example.com/‥/evil",
                "https://vault.example.com/..;/evil",
                "https://vault.example.com/%2e%2e/evil",
                "https://vault.example.com/aliceㅤ",
                "https://ｖault.example.com"]:
        assert vault_addr(bad) == "", bad
    assert vault_addr("https://vault.example.com/%76%31") == \
        "https://vault.example.com/v1"
    assert vault_addr("https://vault.example.com/v1") == \
        "https://vault.example.com/v1"
    assert vault_addr("http://127.0.0.1:8200") == "http://127.0.0.1:8200"
    assert vault_addr("http://localhost:8200") == "http://localhost:8200"
