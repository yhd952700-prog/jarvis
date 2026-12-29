"""engine-check-g guards: entity/filler identity, encoded secret,
synonym sensitive keys, shadow duplicate keys, unsafe ints,
garbage-prefix methods, ambiguous response."""
import json

from src.common.engine_value import (
    engine_detail, engine_error_text, engine_hello, engine_method,
    engine_methods, engine_params, engine_response, engine_space_id)

SECRET = "sk-" + "A" * 24


def test_space_entity_injection_edge_filler_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "alice;bob", "alice|bob", "alice,bob", ".alice",
                "alice..bob", "[alice]", "ㅤ", "alice⠀bob"):
        assert engine_space_id(bad) is None, bad
    assert engine_space_id("system") == "system"
    assert engine_space_id("café-space") == "café-space"


def test_method_edge_refused():
    for bad in ("engine.", "engine..hello", "engine.-x", "engine-.hello"):
        assert engine_method(bad) is None, bad
    assert engine_method("engine.hello") == "engine.hello"


def test_params_synonym_sensitive_keys_refused():
    for key in ("jwt", "dsn", "database_url", "connection_string",
                "access_key", "auth_code", "verification_code",
                "one_time_code", "token", "authorization", "cookie",
                "csrf", "signature"):
        assert engine_params({key: "x"}) is None, key
    assert engine_params({"token_count": 3, "country_code": "US"}) == {
        "token_count": 3, "country_code": "US"}


def test_encoded_unicode_hyphen_secret_refused_everywhere():
    for bad in ("%73k-" + "A" * 24, "sk&#45;" + "A" * 24,
                "sk‐" + "A" * 24, SECRET):
        assert engine_params({"note": bad}) is None, bad
        assert engine_detail(bad) is None, bad
        assert engine_error_text(bad) is None, bad
    assert engine_params({"note": "fish & chips 100% coverage"}) == {
        "note": "fish & chips 100% coverage"}


def test_filler_and_shadow_duplicate_keys_refused():
    assert engine_params({"note": "ㅤ⠀"}) is None
    assert engine_params({"ㅤ": "x"}) is None
    assert engine_detail("ㅤ") is None
    assert engine_params({"Name": "a", "name": "b"}) is None
    assert engine_params({"a": 1, "%61": 2}) is None
    assert engine_params({"a": 1, "ａ": 2}) is None
    assert engine_params({"api_key_ref": "ㅤ"}) is None
    assert engine_params({"api_key_ref": "alice&ampbob"}) is None
    assert engine_params({"api_key_ref": "vault:main"}) == {
        "api_key_ref": "vault:main"}


def test_unsafe_int_and_garbage_prefix_methods():
    assert engine_params({"n": 9007199254740993}) is None
    assert engine_params({"n": 9007199254740991}) == {
        "n": 9007199254740991}
    assert engine_methods(["!!"] * 512 + ["engine.hello"]) == [
        "engine.hello"]


def test_hello_and_response_ambiguity():
    hello = engine_hello(
        {"protocol": 1, "engine": "alice&ampbob",
         "go_version": "ㅤ", "methods": ["engine.hello"]}, 1)
    assert hello == {"protocol": 1, "go_version": None,
                     "methods": ["engine.hello"]}
    both = json.dumps({"id": 1, "result": {"ok": 1},
                       "error": {"api_key": SECRET}})
    assert engine_response(both, 1) is None
    enc = json.dumps({"id": 1, "result": {"note": "%73k-" + "A" * 24}})
    assert engine_response(enc, 1) is None
    ok = json.dumps({"id": 1, "result": {"ok": 1}})
    assert engine_response(ok, 1) == {"id": 1, "result": {"ok": 1}}
