"""Session check q: synonym/non-ASCII namespace and leet-reserved
identity, bank/pin labelled text, bare email kept, wrapped/leet
vocabulary, synonym/leet shadow params keys."""
from src.common import session_value as sv

S = "AbC123xYz9QwErTyUiOpAsDfGhJk"


def test_synonym_nonascii_namespace_and_leet_reserved_refused():
    for token in ("account:alice", "person:alice", "worker:alice",
                  "4ccount:alice", "human密alice", "account密alice",
                  "nu11", "n0ne", "undef1ned", "gl0bal_legacy",
                  "bank_account-12345678", f"magic_link-{S}"):
        assert sv.session_id_or_none(token) is None, token
        assert sv.session_lookup_key_or_none(token) is None, token
    for token in ("alice", "café", "alice密bob", "mary-ann",
                  "llama3:8b", "read:docs", "key1"):
        assert sv.session_id_or_none(token) == token, token


def test_bank_pin_labelled_text_refused_bare_email_kept():
    for text in ("bank_account-12345678", "pin code 1234",
                 "my pin is 1234", "credit-score-750", "信用分 750",
                 f"magic.link.{S}", f"magic/link/{S}",
                 "credit.sc0re.750", f"magic_1ink-{S}"):
        assert sv.session_label_or_none(text, 200) is None, text
        assert sv.session_preview_or_none(text) is None, text
        assert sv.session_params_or_none({"note": text}) is None, text
        assert sv.session_text_clean(text, 200) == "", text
    assert sv.session_command_or_none(
        ["run", "bank_account-12345678"]) is None
    assert sv.session_command_or_none(["run", "pin", "code", "1234"]) \
        is None
    # Bare email is an identity, not a credential.
    assert sv.session_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert sv.session_label_or_none("alice@example.com", 128) == \
        "alice@example.com"
    assert sv.session_preview_or_none("alice@example.com") == \
        "alice@example.com"
    assert sv.session_params_or_none({"note": "alice@example.com"}) == \
        {"note": "alice@example.com"}
    for text in ("password manager", "token count is 3",
                 "bank account explained", "pin count is 3"):
        assert sv.session_label_or_none(text, 128) == text, text


def test_params_sensitive_and_shadow_keys_refused():
    for key in ("bank_account", "credit_score", "voter_id",
                "account_number", "national_id"):
        assert sv.session_params_or_none({key: "12345678"}) is None, key
    assert sv.session_params_or_none(
        {"name": "alice", "account:name": "bob"}) is None
    assert sv.session_params_or_none(
        {"name": "alice", "n4me": "bob"}) is None
    assert sv.session_params_or_none(
        {"outer": {"name": "alice", "account密name": "bob"}}) is None
    assert sv.session_params_or_none(
        {"author": "alice", "token_count": 5,
         "country_code": "HK"}) == {
            "author": "alice", "token_count": 5, "country_code": "HK"}


def test_wrapped_leet_vocabulary_reads_true_word():
    assert sv.principal_kind_or_unknown("【human】") == "human"
    assert sv.principal_kind_or_unknown("hum4n") == "human"
    assert sv.principal_kind_or_unknown("h.uman") == "human"
    assert sv.session_token_set_or_none(["【prompt】"]) == {"prompt"}
    assert sv.session_token_set_or_none(["pr0mpt"]) == {"prompt"}
    assert sv.session_token_set_or_none(["p.rompt"]) == {"prompt"}
    assert sv.secret_names_or_none(["【API_KEY】"]) == ["API_KEY"]
    assert sv.secret_names_or_none(["API_K3Y"]) == ["API_KEY"]
    assert sv.principal_kind_or_unknown("garbage!!") == "unknown"


def test_stored_principal_shadow_key_and_conflict():
    assert sv.stored_config_principal({"【principal】": "alice"}) == \
        "alice"
    assert sv.stored_config_principal({"princip4l": "alice"}) == "alice"
    assert sv.stored_config_principal(
        {"principal": "alice", "account:principal": "bob"}) is None
    assert sv.stored_config_principal(
        {"principal": "alice@example.com"}) == "alice@example.com"


def test_lifecycle_wrapped_leet_vocab_and_shadow_key():
    assert sv.lifecycle_verdict_or_none(
        "【enabled】", {"action": "enabled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "enabl3d", {"action": "enabled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabl3d", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    # Synonym/leet shadow contradiction never rides beside exact.
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True,
                    "account:enabled": False}) is None
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "enabled", "enabled": True,
                    "enabl3d": False}) is None
