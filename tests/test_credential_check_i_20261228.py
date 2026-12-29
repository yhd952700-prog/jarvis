"""credential-check-i: wrapped/variant/namespace identity, bare
email keep, case-duplicate + garbage-prefix permissions, leet
shadow record keys, environ.pop/setdefault provider reads,
loopback canonical spelling."""
from src.common import credential_value as cv


def test_wrapped_variant_namespace_identity_refused():
    for bad in ("[alice]", "«alice»", "(alice)", "alice•", "alice。",
                "alice•bob", "subject:alice", "login:alice",
                "chief:alice", "human•alice", "agent:alice",
                "a\u0336lice"):
        assert cv.principal_or_empty(bad) == "", bad
    assert cv.vault_name_or_empty("[api-key]") == ""
    assert cv.auto_login_payload_or_none(
        {"version": 1, "principal": "[alice]",
         "secret": "pw123456"}, 1) is None
    # keeps
    assert cv.principal_or_empty("alice") == "alice"
    assert cv.principal_or_empty("café") == "café"
    assert cv.principal_or_empty("alice bob") == "alice bob"
    assert cv.vault_name_or_empty("my key!") == "my key!"
    assert cv.vault_name_or_empty("connctr/github") == "connctr/github"
    assert cv.permissions_or_empty(["read:docs"]) == ["read:docs"]


def test_bare_email_identity_kept():
    assert cv.principal_or_empty(
        "alice@example.com") == "alice@example.com"
    assert cv.principal_or_empty(
        "magic_link abcdefgh12345678") == ""


def test_permissions_case_dup_and_garbage_prefix():
    assert cv.permissions_or_empty(
        ["alice", "Alice", "ALICE", "bob"]) == ["alice", "bob"]
    assert cv.permissions_or_empty(
        ["[x]"] * 2000 + ["alice"]) == ["alice"]
    assert cv.permissions_or_empty(["[read]", "read"]) == ["read"]


def test_record_leet_wrapped_shadow_keys_refused():
    assert cv.clean_credential_record(
        {"author": "alice", "4uthor": "mallory"}) is None
    assert cv.clean_credential_record(
        {"author": "alice", "[author]": "mallory"}) is None
    assert cv.clean_credential_record(
        {"author": "alice"}) == {"author": "alice"}


def test_env_pop_setdefault_provider_reads():
    assert cv.env_read_literal_names(
        "x = os.environ.pop('DEEPSEEK_API_KEY')") == [
            (7, "DEEPSEEK_API_KEY")]
    assert cv.env_read_literal_names(
        "x = os.environ.setdefault('DEEPSEEK_API_KEY','')") == [
            (7, "DEEPSEEK_API_KEY")]
    assert cv.env_read_literal_names(
        "x = os.getenv('DEEPSEEK_API_KEY')") == [
            (7, "DEEPSEEK_API_KEY")]


def test_loopback_canonical_spelling():
    assert cv.loopback_base_or_empty(
        "HTTP://LOCALHOST:19052") == "http://localhost:19052"
    assert cv.loopback_base_or_empty(
        "http://127.0.0.1:19052/") == "http://127.0.0.1:19052"
    assert cv.loopback_base_or_empty(
        "http://0x7f000001:19052") == ""
