"""vault-check-f 守卫：vault_value 本体残留 exact/secret/无界形状。"""
from src.common.vault_value import (
    vault_actor, vault_addr, vault_backend_name, vault_claim_ids, vault_code,
    vault_dict, vault_id, vault_kek_entry, vault_needles, vault_posture_name,
    vault_priority, vault_purpose, vault_rows, vault_segment, vault_text,
    vault_transit_data, vault_transit_text, vault_finalize_result)

SECRET = "sk-" + "live-" + "1234567890abcdef" * 2


def test_invisible_shadow_and_secret_identity():
    assert vault_id("alice\u034f") == ""
    assert vault_id("alice\ufe0f") == ""
    assert vault_id(SECRET) == ""
    assert vault_id("alice") == "alice"
    assert vault_actor(SECRET, "bot:x") == "bot:x"
    assert vault_actor(None, ["x"]) == "bot:unknown"
    assert vault_posture_name("vault\u034f") == ""
    assert vault_posture_name(SECRET) == ""
    assert SECRET not in vault_purpose("use " + SECRET + " \u202eabc")
    assert "\u202e" not in vault_purpose("use " + SECRET + " \u202eabc")


def test_garbage_cap_and_fallback_no_crash():
    assert vault_text("abc", cap="x") == ""
    assert vault_text("a" * 100000, cap=10 ** 9) == ""
    assert vault_id("abc", cap="x") == ""
    assert vault_transit_text("abc", cap="x") == ""
    assert vault_backend_name(None, ["x"]) == "keyring"
    assert vault_code(None, ["x"]) == "vault_unavailable"
    assert vault_priority(10 ** 400) == 0.0
    assert vault_priority(1e308) == 0.0
    assert vault_priority(2.5) == 2.5
    assert vault_id(" " * 5000000 + "alice") == ""
    assert vault_kek_entry(" " * 5000000 + "A" * 44) is None


def test_addr_and_segment_shapes():
    assert vault_addr("https://vault.example.com:99999") == ""
    assert vault_addr("https://vault.example.com:0") == ""
    assert vault_addr("https://vault.example.com/?token=" + SECRET) == ""
    assert vault_addr("https://vault.example.com/\u202e#x") == ""
    assert vault_addr("https://[::1") == ""
    assert vault_addr("https://vault.example.com:8200") == \
        "https://vault.example.com:8200"
    assert vault_addr("http://127.0.0.1:8200") == "http://127.0.0.1:8200"
    assert vault_segment("CON") == ""
    assert vault_segment("con.txt") == ""
    assert vault_segment("key.") == ""
    assert vault_segment("my-key_1") == "my-key_1"


def test_dict_plain_bounded_no_alias():
    shared = {"x": 1}
    out = vault_dict({"a": shared, "b": shared})
    out["a"]["x"] = 9
    assert shared["x"] == 1 and out["b"]["x"] == 1
    assert vault_dict({"x": "\ud800"}) == {}
    assert vault_dict({"x": float("nan")}) == {}
    assert vault_dict({"x": object()}) == {}
    deep = cur = {}
    for _ in range(50):
        cur["n"] = {}
        cur = cur["n"]
    assert vault_dict(deep) == {}
    assert vault_dict({"k": "v", "n": [1, True, None]}) == \
        {"k": "v", "n": [1, True, None]}


def test_alias_dup_and_bounded_scans():
    resp = {"data": {"ciphertext": "vault:v1:abc"}}
    vault_transit_data(resp)["ciphertext"] = "tampered"
    assert resp["data"]["ciphertext"] == "vault:v1:abc"
    rows = [{"id": "a"}]
    vault_rows(rows)[0]["id"] = "tampered"
    assert rows[0]["id"] == "a"
    assert vault_needles(["\ud800", "x", "x"]) == ["x"]
    assert sum(len(s) for s in vault_needles(["a" * 100000] * 64)) <= 200000
    assert vault_claim_ids(["a"] * 200000) == ["a"]
    r = vault_finalize_result({"ok": True, "outcome": "finalized",
                               "states": {" a": "done", "a": "failed"}})
    assert r["states"] == {"a": "done"}
