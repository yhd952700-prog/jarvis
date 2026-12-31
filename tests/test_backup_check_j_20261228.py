"""backup-check-j guards: residual new shapes (2026-12-28)."""
from src.common.backup_value import (
    clean_backup_metadata, judged_backup_id, judged_backup_manifest,
    judged_backup_params, judged_backup_path, judged_backup_sources,
    judged_exclude_names, judged_json_object,
)

H = "a" * 64


def test_leet_shadow_duplicate_and_special_keys():
    assert clean_backup_metadata(
        {"author": "a", "4uthor": "b"}) == {"author": "a"}
    assert judged_json_object({"author": "a", "4uthor": "b"}) is None
    for key in ("tr33", "is_5tr", "probe_h1ts", "max_ag3"):
        assert judged_backup_params({key: ["o"]}) is None
    assert clean_backup_metadata({"file1": "a"}) == {"file1": "a"}
    assert judged_backup_params({"tree": ["o"]}) == {"tree": ["o"]}


def test_synonym_sensitive_keys_json_params_token_count_keeps():
    for key in ("magic_link", "invite_code", "reset_code",
                "verification_code", "session_token", "passw0rd"):
        assert judged_json_object({key: "plain"}) is None
    cleaned = judged_backup_params(
        {"magic_link": "x", "invite_code": "x", "author": "a"})
    assert cleaned == {"author": "a"}
    assert clean_backup_metadata(
        {"token_count": 3, "author": "a"}) == {
            "token_count": 3, "author": "a"}
    assert judged_json_object({"token_count": 3}) == {"token_count": 3}
    assert clean_backup_metadata({"country_code": "HK"}) == {
        "country_code": "HK"}


def test_manifest_shadow_path_refused():
    assert judged_backup_manifest({"а.txt": H, "a.txt": H}) is None
    assert judged_backup_manifest({"[a.txt]": H}) is None
    assert judged_backup_manifest({"a̶.txt": H}) is None
    assert judged_backup_manifest({"café.txt": H}) == {"café.txt": H}
    assert judged_backup_manifest(
        {"Москва.txt": H}) == {"Москва.txt": H}


def test_path_wrapped_overlay_refused():
    assert judged_backup_path("[a/b]") is None
    assert judged_backup_path("a̶/b") is None
    assert judged_backup_sources(["[a/b]"]) is None
    assert str(judged_backup_path("café/b")) == "café/b"
    assert str(judged_backup_path("a/b")) == "a/b"


def test_bare_email_identity_keeps():
    assert judged_backup_id("alice@example.com") == "alice@example.com"
    assert judged_exclude_names(
        ["alice@example.com"]) == frozenset({"alice@example.com"})
    assert judged_backup_id("email:alice@example.com") is None
    assert judged_backup_id("alice.bob") == "alice.bob"
