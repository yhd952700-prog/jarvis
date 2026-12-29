"""Session check m: filler/QP-secret/encoded-shadow/vocab shapes."""
from src.common import session_value as sv

F = "\u3164"
QP = "=73k-abcdefghijklmnopqrstuv"
ENT = "sk&#45;abcdefghijklmnopqrstuv"


def test_filler_text_refused():
    assert sv.session_label_or_none(F * 3, 100) is None
    assert sv.session_label_or_none("ali" + F + "ce", 100) is None
    assert sv.session_preview_or_none("hello" + F + "world") is None
    assert sv.session_params_or_none({"note": "ali" + F + "ce"}) is None
    assert sv.session_params_or_none({"ali" + F + "ce": "x"}) is None
    assert sv.session_text_clean("ali" + F + "ce", 100) == ""
    assert sv.session_command_or_none(["run", "a" + F + "b"]) is None
    assert sv.session_label_or_none("café", 100) == "café"


def test_encoded_secret_refused():
    assert sv.session_label_or_none("note " + QP, 200) is None
    assert sv.session_label_or_none("note " + ENT, 200) is None
    assert sv.session_preview_or_none("hi " + QP + " yo") is None
    assert sv.session_params_or_none({"note": QP}) is None
    assert sv.session_command_or_none(["run", QP]) is None
    assert sv.session_command_or_none(["run", ENT]) is None
    assert sv.session_reason_clean("because " + QP) == ""
    assert sv.session_header_text_or_none(QP, 200) is None
    assert sv.session_label_or_none(
        "fish & chips 100% coverage", 100) is not None
    assert sv.session_label_or_none("a=20b coverage", 100) is not None


def test_params_encoded_shadow_and_sensitive_keys():
    assert sv.session_params_or_none(
        {"name": "alice", "n&#97;me": "bob"}) is None
    assert sv.session_params_or_none(
        {"pass&#119;ord": "hunter2x"}) is None
    assert sv.session_params_or_none(
        {"connection_string": "Server=h"}) is None
    assert sv.session_params_or_none(
        {"database_url": "postgres://h/db"}) is None
    assert sv.session_params_or_none({"token_count": 3}) == {
        "token_count": 3}
    assert sv.session_params_or_none({"author": "alice"}) == {
        "author": "alice"}


def test_encoded_vocab_reads_true_word():
    assert sv.principal_kind_or_unknown("h&#117;man") == "human"
    assert sv.principal_kind_or_unknown("%68uman") == "human"
    assert sv.session_token_set_or_none(
        ["r&#101;ad"], allowed=["read"]) == frozenset({"read"})
    assert sv.lifecycle_verdict_or_none(
        "enabled", {"action": "en&#97;bled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.lifecycle_verdict_or_none(
        "en&#97;bled", {"action": "enabled", "enabled": True}
    ) == {"action": "enabled", "enabled": True}
    assert sv.secret_names_or_none(["API&#95;KEY"]) == ["API_KEY"]
    assert sv.principal_kind_or_unknown("h&#59;man") == "unknown"


def test_stored_config_encoded_principal_key():
    assert sv.stored_config_principal(
        {"princip&#97;l": "alice"}) == "alice"
    assert sv.stored_config_principal({"Principal": "alice"}) == "alice"
    assert sv.stored_config_principal(
        {"principal": "alice", "Principal": "bob"}) is None
    assert sv.stored_config_principal({"principal": "alice"}) == "alice"


def test_token_set_clean_garbage_prefix():
    items = ["!!!"] * 100 + ["read"]
    assert sv.session_token_set_clean(items) == frozenset({"read"})
