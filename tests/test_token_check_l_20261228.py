"""Token-check-l guards: entity/injection/QP/filler/encoded
shadow shapes beside the judged token identity."""
import base64
import json

import pytest

from src.common import token_value as tv

QP_SECRET = "=73k-1234567890abcdefghij"
ENTITY_SECRET = "sk&#45;1234567890abcdefghij"


def _jwt(header, payload):
    enc = lambda o: base64.urlsafe_b64encode(
        json.dumps(o).encode()).rstrip(b"=").decode()
    return f"{enc(header)}.{enc(payload)}.abcDEF123-_"


def test_identity_entity_injection_variant_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice,bob", "alice?bob",
                "alice#bob", "alice。bob", "alice‐bob",
                "alice=20bob", "alice឴bob", "ㅤㅤ",
                "subject:alice", "login:alice", "chief:alice",
                "guest:alice", "«null»", "「null」",
                "alice⁄bob", "..⁄evil", "read&#58;all"):
        assert tv.subject_or_none(bad) is None, bad
    assert tv.claim_list_clean(
        ["read:all", "read&#58;all", "alice;bob"]) == ["read:all"]
    for good in ("AT&T", "café", "mary-ann", "Mary Jane",
                 "alice.bob", "alice@example.com", "llama3:8b"):
        assert tv.subject_or_none(good) == good, good


def test_metadata_encoded_sensitive_and_qp_secret():
    for bad in ({"&#97;pi_key": "x"}, {"=61pi_key": "x"},
                {"database_url": "postgres://h/db"},
                {"connection_string": "Server=h"},
                {"dsn": "x"}, {"jwt": "x"},
                {"note": QP_SECRET}, {"note": ENTITY_SECRET},
                {"note": "helloㅤworld"}):
        assert tv.metadata_clean(bad) == {}, bad
        with pytest.raises(ValueError):
            tv.metadata_or_raise(bad)
    # Encoded duplicate key beside the exact key: one identity.
    assert tv.metadata_clean(
        {"name": "a", "n&#97;me": "b"}) == {"name": "a"}
    assert tv.metadata_clean(
        {"auth_method": "password", "author": "alice",
         "token_count": 5}) == {
             "auth_method": "password", "author": "alice",
             "token_count": 5}


def test_params_shadow_count_duplicate_and_secret():
    assert tv.judged_token_params({"database_url": "x"}) == {}
    assert tv.judged_token_params(
        {"n&#97;me": "a", "name": "b"}) == {"name": "b"}
    assert tv.judged_token_params(
        {"Name": "a", "name": "b"}) == {"Name": "a"}
    assert tv.judged_token_params({"tot&#97;l_tokens": 5}) == {}
    assert tv.judged_token_params({"note": QP_SECRET}) == {}
    assert tv.judged_token_params({"note": "hiㅤthere"}) == {}
    assert tv.judged_token_params({"total_tokens": 5}) == {
        "total_tokens": 5}
    # Shadow codes beside exact codes refuses; lone shadow
    # reads the true codes fact.
    assert tv.judged_search_token_params(
        {"codes": [1], "cod&#101;s": [9]}) is None
    assert tv.judged_search_token_params(
        {"Codes": [9]}) == {"codes": [9]}


def test_encoded_vocab_reads_true_word():
    assert tv.algorithm_or_raise("RS&#50;56") == "RS256"
    assert tv.revocation_kind_or_raise("&#97;ccess") == "access"
    assert tv.proof_scope_or_none("h&#97;ndoff") == "handoff"
    with pytest.raises(ValueError):
        tv.algorithm_or_raise("RS&#57;99")


def test_garbage_prefix_does_not_hide_true_rows():
    assert tv.claim_list_clean([None] * 5000 + ["read"]) == ["read"]
    meta = {f"api_key{i}": "x" for i in range(400)}
    meta["note"] = "true-row"
    assert tv.metadata_clean(meta) == {"note": "true-row"}
    params = {f"api_key{i}": "x" for i in range(1500)}
    params["note"] = "true-row"
    assert tv.judged_token_params(params) == {"note": "true-row"}


def test_jwt_encoded_reserved_qp_filler_and_store_path():
    head = {"alg": "HS256", "typ": "JWT"}
    for payload in ({"sub": "alice", "s&#117;b": "bob"},
                    {"sub": "alice", "note": QP_SECRET},
                    {"sub": "alice", "note": "hiㅤthere"},
                    {"sub": "alice&ampbob"}):
        assert tv.judged_jwt_payload(
            _jwt(head, payload), "HS256") is None, payload
    assert tv.judged_jwt_payload(
        _jwt(head, {"sub": "alice"}), "HS256") == {"sub": "alice"}
    assert tv.judged_jwt_payload(
        _jwt({"alg": "HS256", "kid": "alice&ampbob"},
             {"sub": "a"}), "HS256") is None
    for bad in ("/tmp/alice&ampbob.db", "/tmp/。。/evil.db",
                "/tmp/..⁄evil.db",
                "/tmp/=73k-1234567890abcdefghij.db"):
        with pytest.raises(ValueError):
            tv.store_path_or_raise(bad)
    assert tv.store_path_or_raise("/tmp/normal.db") == "/tmp/normal.db"
