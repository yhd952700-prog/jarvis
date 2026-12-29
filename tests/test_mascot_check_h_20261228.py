"""Mascot-check-h guards: synonym namespace, labelled bank/pin
shapes, garbage prefix, deep params, shadow 1-variant."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    detail_text, judged_avatar_params, judged_avatar_space,
    mascot_id_or_none, payload_or_none, persist_path_or_none,
    seen_ids_or_empty)


def test_synonym_namespace_identity_refused():
    for stem in ("account", "person", "identity", "contact",
                 "operator", "sender", "author", "creator",
                 "approver", "reviewer", "manager", "leader",
                 "staff", "worker"):
        assert mascot_id_or_none(f"{stem}:alice") is None, stem
    assert mascot_id_or_none("account密alice") is None
    assert collaborators_or_empty(["account:alice", "alice"]) == ["alice"]
    assert seen_ids_or_empty(["person:alice", "alice"]) == ["alice"]
    assert judged_avatar_space("account:alice") is None
    # keeps
    assert mascot_id_or_none("alice") == "alice"
    assert mascot_id_or_none("read:docs") == "read:docs"
    assert mascot_id_or_none("llama3:8b") == "llama3:8b"
    assert mascot_id_or_none("alice@example.com") == "alice@example.com"
    assert mascot_id_or_none("café") == "café"
    assert mascot_id_or_none("ops") == "ops"
    assert judged_avatar_space("global_legacy") == "global_legacy"
    assert judged_avatar_space("中文空间") == "中文空间"


def test_labelled_bank_pin_shapes_refused():
    for bad in ("bank_account-12345678", "account_number-12345678",
                "national_id-12345678", "id_number-12345678",
                "bank_account_number-12345678"):
        assert mascot_id_or_none(bad) is None, bad
        assert persist_path_or_none(bad + ".db") is None, bad
    for key in ("bank_account", "account_number", "national_id",
                "id_number", "bank_account_number", "ssh_key",
                "access_key_id", "pin_code"):
        assert payload_or_none({key: "abc12345", "author": "alice"}) \
            == {"author": "alice"}, key
        assert detail_or_empty({key: "abc12345", "prompt": "hi"}) \
            == {"prompt": "hi"}, key
    for text in ("pin code 1234", "pin code is 1234",
                 "my pin is 1234", "bank_account 6222021234567890"):
        assert detail_text(text) == "", text
    # keeps
    assert detail_text("pin count 5") == "pin count 5"
    assert detail_text("bank account explained") == "bank account explained"
    assert detail_text("password manager notes") == "password manager notes"
    assert payload_or_none({"author": "alice", "token_count": 5,
                            "country_code": "US"}) == {
        "author": "alice", "token_count": 5, "country_code": "US"}
    assert persist_path_or_none("notes.db") == "notes.db"


def test_garbage_prefix_never_hides_real_rows():
    rows = [f"passport-{100000000 + i}" for i in range(10001)]
    assert collaborators_or_empty(rows + ["realone"]) == ["realone"]
    rows = [f"account:alice{i}" for i in range(10001)]
    assert collaborators_or_empty(rows + ["realone"]) == ["realone"]
    rows = [f"bank_account-{10000000 + i}" for i in range(10001)]
    assert collaborators_or_empty(rows + ["realone"]) == ["realone"]
    rows = [f"passport-{100000000 + i}" for i in range(200001)]
    assert seen_ids_or_empty(rows + ["realone"]) == ["realone"]


def test_deep_params_labelled_and_secret_keys():
    value = "身份证号-110101199001011234"
    for _ in range(6):
        value = {"a": value}
    assert judged_avatar_params(value) is None
    deep = {"a": {"b": {"c": {"d": {"e": {"pin_code": "1234",
                                          "author": "alice"}}}}}}
    cleaned = judged_avatar_params(deep)
    assert cleaned is not None
    assert "pin_code" not in repr(cleaned)
    assert judged_avatar_params({"author": "alice@example.com"}) == {
        "author": "alice@example.com"}


def test_shadow_one_variant_reads_true_word():
    assert activity_or_none(
        {"type": "collaborat1ng", "collaborators": ["alice"],
         "task_id": "t1", "step": "s"}) == {
        "type": "collaborating", "collaborators": ["alice"],
        "task_id": "t1", "step": "s"}
    assert activity_or_none({"type": "garbage"}) is None
    assert detail_or_empty({"wa1ting_for": "input"}) == {
        "waiting_for": "input"}
    assert detail_or_empty({"prompt": "hello"}) == {"prompt": "hello"}
