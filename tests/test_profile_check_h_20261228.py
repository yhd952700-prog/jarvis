"""Profile-check-h: non-ASCII namespace / leet reserved identity,
labelled PII / synonym-secret hyphen values, leet sensitive
spelling (2026-12-28)."""
from src.common import profile_value as pv


def test_nonascii_namespace_identity_refused():
    for bad in ("human密alice", "role😀alice", "agent€carol"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("space_id", bad) is None, bad
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{bad}/avatar") == "", bad
    assert pv.profile_or_none("name", "alice密bob") == "alice密bob"
    assert pv.profile_or_none("name", "café") == "café"
    assert pv.registry_or_none("model_id", "llama3:8b") == "llama3:8b"


def test_leet_reserved_identity_refused():
    for bad in ("nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.registry_or_none("space_id", bad) is None, bad
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{bad}/avatar") == "", bad
    assert pv.profile_or_none("name", "alice") == "alice"
    assert pv.profile_or_none(
        "name", "alice@example.com") == "alice@example.com"


def test_labelled_pii_synonym_secret_values_refused():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc123xyz789",
                "invite_code-abc123xyz789",
                "信用分-750", "取件码-123456",
                "voter-id-abc12345"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.profile_or_none("job", bad) is None, bad
        assert pv.profile_or_none("personality", bad) is None, bad
        assert pv.profile_or_none("accessory", bad) is None, bad
        assert pv.profile_for_prompt("job", bad) == "", bad
        assert pv.avatar_url_or_empty(
            f"/v1/workbench/bots/{bad}/avatar") == "", bad
    # Bare topic / prose without a value keeps.
    assert pv.profile_or_none(
        "job", "password manager") == "password manager"
    assert pv.profile_or_none("job", "token count") == "token count"
    assert pv.profile_or_none(
        "job", "credit score explained") == "credit score explained"
    assert pv.profile_or_none(
        "job", "负责身份证号核验") == "负责身份证号核验"
    assert pv.profile_or_none(
        "job", "[draft] report") == "[draft] report"


def test_leet_sensitive_spelling_refused():
    for bad in ("passw0rd", "s3cret", "t0ken"):
        assert pv.profile_or_none("name", bad) is None, bad
        assert pv.profile_or_none("job", bad) is None, bad
    assert pv.profile_or_none("job", "author") == "author"
    assert pv.profile_or_none("name", "alice.bob") == "alice.bob"
