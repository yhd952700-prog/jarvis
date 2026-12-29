"""tag-check-d: wrapped/tail-variant second identity, non-ASCII
namespace + synonym stems, bare-email keep, labelled PII /
synonym-secret value tags, garbage prefix hiding the real tag."""
from src.common.tag_value import tag_or_none, tags_or_empty


def test_wrapped_and_tail_variant_refused():
    for bad in ["[alice]", "«alice»", "(alice)", "alice•",
                "alice。", "bot:alice。", "bot:alice•"]:
        assert tag_or_none(bad) is None, bad
    assert tags_or_empty(["[coder]", "coder"]) == ["coder"]


def test_nonascii_and_synonym_namespace_refused():
    for bad in ["human密alice", "role😀alice", "bot:human密alice",
                "subject:alice", "login:alice", "chief:alice",
                "guest:alice", "viewer:alice", "assistant:alice",
                "session:alice"]:
        assert tag_or_none(bad) is None, bad


def test_bare_email_kept_labelled_pii_and_secret_value_refused():
    assert tag_or_none("alice@example.com") == "alice@example.com"
    for bad in ["身份证号-110101199001011234", "取件码-123456",
                "magic_link-abc123xyz", "invite_code-123456",
                "passw0rd", "s3cret", "t0ken"]:
        assert tag_or_none(bad) is None, bad


def test_garbage_prefix_does_not_hide_real_tag():
    assert tags_or_empty([";bad"] * 20000 + ["real"]) == ["real"]
    assert tags_or_empty([""] * 20000 + ["real"]) == ["real"]
    assert tags_or_empty([None] * 20000 + ["real"]) == ["real"]


def test_legitimate_tags_kept():
    for good in ["coder", "café", "mary-ann", "alice.bob",
                 "bot:alice", "human:alice", "read:docs",
                 "llama3:8b", "AT&T", "team-a", "[draft] report",
                 "纯中文标签", "alice密bob", "token_count",
                 "author", "country_code", "magic_link"]:
        assert tag_or_none(good) == good, good
