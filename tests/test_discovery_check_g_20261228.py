"""Discovery-check g: punctuation/entity split secrets, edge model
ids, garbage-prefix hiding, ai candidate consistency, split key
echo, empty/encoded host labels fail closed."""
from src.ai.model_discovery import _candidate
from src.common.discovery_value import (
    display_name_or_none, host_class_or_none, model_id_or_none,
    numeric_host_ok, protocol_or_empty, string_set_or_empty,
)
from src.model_hub.discovery import (
    _parse_gemini, _parse_openai, _upstream_error_message,
)

TOK = "A" * 24


def test_punctuation_entity_encoded_split_secret_refused():
    for text in (f"s,k-{TOK}", f"sk;{TOK}", f"s(k-{TOK}",
                 f"ghp,{TOK}", f"%73k-{TOK}", f"&#115;k-{TOK}",
                 f"s\u0301k-{TOK}"):
        assert display_name_or_none(text) is None, text
        assert model_id_or_none(text) is None, text
        assert protocol_or_empty(text) == "", text
        assert string_set_or_empty([text]) == set(), text
    assert display_name_or_none("docs/guide: intro") == "docs/guide: intro"
    assert display_name_or_none("rock & roll") == "rock & roll"
    assert display_name_or_none("100% coverage") == "100% coverage"


def test_edge_traversal_device_model_ids_refused():
    for text in (".alice", "-alice", "(alice)", "a..b", "alice//bob",
                 "/alice", "alice/", "conin$", "alice:ads.txt",
                 "c:/alice", "&#97;lice", "*"):
        assert model_id_or_none(text) is None, text
    assert protocol_or_empty(".openai") == ""
    assert string_set_or_empty([".clip"]) == set()
    for text in ("gpt-4o", "org/model:free", "qwen2.5:3b",
                 "model_v2", "cafe\u0301-1"):
        assert model_id_or_none(text) is not None, text


def test_garbage_prefix_does_not_hide_models_or_methods():
    payload = {"data": [{"bad": 1}] * 1000 + [{"id": "real-model"}]}
    models = _parse_openai(payload)
    assert [m["upstream_model_id"] for m in models] == ["real-model"]
    assert "generateContent" in string_set_or_empty(
        ["x"] * 64 + ["generateContent"])
    gemini = _parse_gemini({"models": [{
        "name": "models/gem",
        "supportedGenerationMethods": ["x"] * 64 + ["generateContent"],
    }]})
    assert gemini[0]["capabilities"]["text"] is True


def test_ai_candidate_method_and_ollama_fallback_consistent():
    for methods in (["GenerateContent"],
                    ["ｇｅｎｅｒａｔｅＣｏｎｔｅｎｔ"],
                    ["x"] * 64 + ["generateContent"]):
        _text, fact = _candidate("google", {
            "name": "models/gem",
            "supportedGenerationMethods": methods})
        assert fact["methods_has_generate"] is True, methods
    text, fact = _candidate(
        "ollama", {"name": "!!!", "model": "llama3"})
    assert text == "llama3"
    assert fact["candidate_present"] is True


def test_split_encoded_key_echo_redacted():
    import base64

    key = "sk-" + "B" * 24
    for variant in ("sk- " + "B" * 24, "s,k-" + "B" * 24,
                    "&#115;k-" + "B" * 24, "%73k-" + "B" * 24,
                    base64.b64encode(key.encode()).decode()):
        msg = _upstream_error_message(
            {"error": {"message": "bad " + variant}}, key)
        assert "B" * 24 not in msg, variant
        assert variant not in msg, variant
    benign = _upstream_error_message(
        {"error": {"message": "model not found"}}, key)
    assert "model not found" in benign


def test_empty_or_encoded_host_labels_fail_closed():
    for url in ("http://localhost../v1", "http://.localhost/v1",
                "http://sub..localhost/v1",
                "http://127.0.0.1../v1",
                "http://%6cocalhost/v1",
                "http://local%68ost/v1",
                "http://%31%32%37.0.0.1/v1"):
        assert host_class_or_none(url) == "private", url
    assert host_class_or_none("http://localhost/v1") == "loopback"
    assert host_class_or_none("http://sub.localhost/v1") == "loopback"
    assert numeric_host_ok("1..2.3") is False
    assert numeric_host_ok("127.0.0.1") is True
