"""Session check o: synonym secret/PII text, namespace identity,
wrapped vocabulary, variant shadow duplicate keys."""
from src.common import session_value as sv

S = "AbC123xYz9QwErTyUiOpAsDfGhJk"


def test_synonym_secret_text_refused():
    for text in (f"magic_link {S}", f"magic-link {S}",
                 f"magic link {S}", f"invite_code {S}",
                 f"reset_code {S}", "verification_code 123456",
                 f"session_token {S}"):
        assert sv.session_label_or_none(text, 200) is None, text
        assert sv.session_preview_or_none(text) is None, text
        assert sv.session_params_or_none({"note": text}) is None, text
        assert sv.session_text_clean(text, 200) == "", text
    assert sv.session_command_or_none(["run", "magic_link", S]) is None
    assert sv.session_reason_clean(f"magic_link {S}") == ""
    assert sv.session_label_or_none("password manager", 128) is not None
    assert sv.session_label_or_none("token count is 3", 128) is not None
    assert sv.session_preview_or_none("hello world") == "hello world"


def test_pii_labelled_text_refused():
    for text in ("身份证号：110101199001011234",
                 "手机号：13800138000",
                 "voter id: ABC123456",
                 "emergency contact: John Smith"):
        assert sv.session_preview_or_none(text) is None, text
        assert sv.session_params_or_none({"note": text}) is None, text
        assert sv.session_text_clean(text, 200) == "", text
    assert sv.session_command_or_none(
        ["run", "身份证号：110101199001011234"]) is None
    assert sv.session_preview_or_none("café meeting notes") is not None


def test_namespace_identity_refused():
    for token in ("subject:alice", "login:alice", "chief:alice",
                  "agent:alice", "human:alice", "session:abc123"):
        assert sv.session_id_or_none(token) is None, token
        assert sv.session_lookup_key_or_none(token) is None, token
    for token in ("alice.bob", "mary-ann", "llama3:8b",
                  "term_abc-1.2:3", "café"):
        assert sv.session_id_or_none(token) == token, token


def test_wrapped_vocabulary_reads_true_word():
    assert sv.principal_kind_or_unknown("[human]") == "human"
    assert sv.principal_kind_or_unknown("human。") == "human"
    assert sv.session_token_set_or_none(["[prompt]"]) == {"prompt"}
    assert sv.session_token_set_or_none(["prompt。"]) == {"prompt"}
    assert sv.session_token_set_clean(["[prompt]", "junk!!"]) == {"prompt"}
    assert sv.secret_names_or_none(["[API_KEY]"]) == ["API_KEY"]
    assert sv.secret_names_or_none(["API_KEY。"]) == ["API_KEY"]
    assert sv.stored_config_principal({"princip•al": "alice"}) == "alice"
    assert sv.stored_config_principal({"principal。": "alice"}) == "alice"
    assert sv.principal_kind_or_unknown("garbage!!") == "unknown"


def test_params_variant_shadow_duplicate_refused():
    assert sv.session_params_or_none(
        {"name": "alice", "name•": "bob"}) is None
    assert sv.session_params_or_none(
        {"name": "alice", "name。": "bob"}) is None
    assert sv.session_params_or_none(
        {"outer": {"name": "alice", "name•": "bob"}}) is None
    assert sv.session_params_or_none(
        {"name": "alice", "city": "paris"}) == {
            "name": "alice", "city": "paris"}


def test_lifecycle_wrapped_vocab_and_shadow_key():
    assert sv.lifecycle_verdict_or_none(
        "[enabled]", {"action": "enabled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "[enabled]", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "[enabled]": True}
    ) == {"action": "enabled", "enabled": True}
    # Wrapped shadow contradiction never rides beside exact.
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True,
                    "[enabled]": False}) is None
