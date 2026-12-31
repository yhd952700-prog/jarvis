"""credential-check-j: non-ASCII namespace / leet reserved /
labelled-PII identity, PII record keys, 1-shadow keys,
labelled data-dir segments, environ.__getitem__ provider reads."""
from src.common import credential_value as cv


def test_nonascii_namespace_and_leet_reserved_refused():
    for bad in ("human密alice", "role😀alice", "agent€carol",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert cv.principal_or_empty(bad) == "", bad
        assert cv.vault_name_or_empty(bad) == "", bad
    assert cv.permissions_or_empty(
        ["human密alice", "read:docs"]) == ["read:docs"]
    # keeps
    assert cv.principal_or_empty("alice密bob") == "alice密bob"
    assert cv.principal_or_empty("café") == "café"
    assert cv.principal_or_empty("llama3:8b") == "llama3:8b"
    assert cv.principal_or_empty(
        "alice@example.com") == "alice@example.com"


def test_labelled_pii_and_leet_sensitive_identity_refused():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc123xyz", "invite_code-abc123",
                "credit-score-750", "取件码-123456",
                "passw0rd", "s3cret", "t0ken"):
        assert cv.principal_or_empty(bad) == "", bad
        assert cv.vault_name_or_empty(bad) == "", bad
    # bare topic / prose keeps
    assert cv.vault_name_or_empty("magic_link") == "magic_link"
    assert cv.vault_name_or_empty("token_count") == "token_count"
    assert cv.vault_name_or_empty("author") == "author"
    assert cv.vault_name_or_empty(
        "password-manager") == "password-manager"
    assert cv.vault_name_or_empty("身份证号") == "身份证号"
    assert cv.vault_name_or_empty("credit score") == "credit score"
    assert cv.vault_name_or_empty("my key!") == "my key!"


def test_record_pii_keys_dropped():
    cleaned = cv.clean_credential_record({
        "author": "alice", "voter_id": "v123",
        "credit_score": 750,
        "nested": {"身份证号": "110", "alarm_code": "1234",
                   "note": "hi"},
        "note": "hi"})
    assert cleaned == {"author": "alice",
                       "nested": {"note": "hi"}, "note": "hi"}


def test_one_shadow_keys_refused():
    assert cv.clean_credential_record(
        {"enabled": True, "enab1ed": False}) is None
    assert cv.clean_credential_record(
        {"label": "a", "1abel": "b"}) is None
    assert cv.plain_body_or_empty(
        {"enabled": True, "enab1ed": False}) == {}
    assert cv.json_object_no_dup_or_none(
        '{"enabled":true,"enab1ed":false}') is None
    assert cv.auto_login_payload_or_none(
        {"version": 1, "principal": "alice", "secret": "x",
         "pr1ncipal": "bob"}, 1) is None
    # distinct keys keep
    assert cv.clean_credential_record(
        {"author": "alice", "note": "hi"}) == {
            "author": "alice", "note": "hi"}


def test_data_dir_labelled_and_variant_segments_refused():
    for bad in ("/tmp/[alice]", "/tmp/alice•bob",
                "/tmp/身份证号-110101199001011234",
                "/tmp/magic_link-abc123"):
        assert cv.data_dir_or_none(bad) is None, bad
    assert cv.data_dir_or_none("/tmp/data") == "/tmp/data"
    assert cv.data_dir_or_none(
        "/tmp/password-manager") == "/tmp/password-manager"
    assert cv.data_dir_or_none("/tmp/café") == "/tmp/café"


def test_env_getitem_provider_reads():
    assert cv.env_read_literal_names(
        "x = os.environ.__getitem__('DEEPSEEK_API_KEY')") == [
            (7, "DEEPSEEK_API_KEY")]
    assert cv.env_read_literal_names(
        "x = os.getenv('DEEPSEEK_API_KEY')") == [
            (7, "DEEPSEEK_API_KEY")]
