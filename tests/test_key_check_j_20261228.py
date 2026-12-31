"""key-check-j: wrapped/variant/leet-reserved/non-ASCII-namespace
config identities, labelled PII, wrapped/leet status, path shadows."""
from src.common.key_value import (
    judged_allowed_models, judged_config_id, judged_dynamic_cap,
    judged_key_path, judged_key_reason, judged_key_status)


def test_config_shadow_identities_refused():
    for bad in ("[alice]", "«alice»", "alice•", "alice。",
                "alice•bob", "human密alice", "role\U0001f600alice",
                "nu11", "n0ne", "gl0bal_legacy",
                "身份证号-110101199001011234",
                "magic_link-abc123xyz", "passw0rd"):
        assert judged_config_id(bad) is None, bad
    for good in ("alice", "llama3:8b", "café", "alice@example.com",
                 "Acme Corp", "openai/gpt-4", "token_count",
                 "author", "alice密bob", "中文配置"):
        assert judged_config_id(good) == good, good


def test_status_and_cap_shadow_read_true():
    assert judged_key_status("[revoked]") == "revoked"
    assert judged_key_status("rev0ked") == "revoked"
    assert judged_key_status("revoked。") == "revoked"
    assert judged_key_status("[limit_exceeded]") == "limit_exceeded"
    assert judged_key_status("garbage") is None
    assert judged_dynamic_cap((5, "[hard_stop]")) == (5, "hard_stop")
    assert judged_dynamic_cap((5, "hard_st0p")) == (5, "hard_stop")
    assert judged_dynamic_cap((5, "ok。")) == (5, "ok")
    assert judged_dynamic_cap((5, "garbage")) is None


def test_reason_labelled_pii_refused():
    assert judged_key_reason("信用分 750") is None
    assert judged_key_reason("normal reason") == "normal reason"
    assert judged_key_reason(
        "password manager rollout") == "password manager rollout"
    assert judged_key_reason("limit 750 reached") == "limit 750 reached"


def test_path_shadow_segments_refused():
    for bad in ("[alice].txt", "alice•bob.txt",
                "身份证号-110101199001011234.txt",
                "magic_link-abc123.txt"):
        assert judged_key_path(bad) is None, bad
    for good in ("notes.txt", "café.txt", "password-manager.txt"):
        assert judged_key_path(good) is not None, good


def test_models_shadow_duplicate_refused():
    assert judged_allowed_models(["gpt-4", "[gpt-4]"]) is None
    assert judged_allowed_models(["gpt-4", "gpt-4•"]) is None
    assert judged_allowed_models(["gpt-4", "llama3:8b"]) == [
        "gpt-4", "llama3:8b"]
