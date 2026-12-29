"""spend-check-d guards: wrapped/variant/overlay/non-ascii-
namespace/leet-reserved/labelled spend identity, bare-email
keep, synonym/leet/PII params keys."""
from src.common.spend_value import (
    judged_spend_key, judged_spend_params, judged_spend_space,
    spend_id_or_none, spend_text_or_none)

BAD_IDS = ("[alice]", "«alice»", "(alice)", "alice•", "alice。",
           "alice•bob", "alice⁄bob", "alice\u0336",
           "human密alice", "role\U0001f600alice",
           "subject:alice", "login:alice", "chief:alice",
           "account:alice", "nu11", "n0ne", "undef1ned",
           "gl0bal_legacy", "身份证号-110101199001011234",
           "magic_link-abc123xyz", "invite_code-abc123",
           "passw0rd", "s3cret")


def test_spend_id_wrapped_variant_labelled_refused():
    for bad in BAD_IDS:
        assert spend_id_or_none(bad) is None, bad
    for good in ("alice", "llama3:8b", "openai/gpt-4", "café",
                 "中文模型", "password-manager", "token_count",
                 "alice@example.com", "gpt-4", "console"):
        assert spend_id_or_none(good) == good, good


def test_display_key_text_shadow_refused_phrase_keeps():
    for bad in BAD_IDS:
        assert judged_spend_key(bad) == "", bad
        assert spend_text_or_none(bad) is None, bad
    assert judged_spend_key("café") == "café"
    assert judged_spend_key("alice@example.com") == \
        "alice@example.com"
    assert spend_text_or_none("docs/guide: intro") == \
        "docs/guide: intro"
    assert spend_text_or_none("password manager") == \
        "password manager"
    assert spend_text_or_none("[draft] report") == \
        "[draft] report"


def test_envelope_space_shadow_refused_sentinel_keeps():
    for bad in ("[alice]", "alice•bob", "human密alice",
                "nu11", "gl0bal_legacy",
                "身份证号-110101199001011234"):
        assert judged_spend_space(bad) is None, bad
    assert judged_spend_space("alice") == "alice"
    assert judged_spend_space("global_legacy") == "global_legacy"
    assert judged_spend_space("alice@example.com") == \
        "alice@example.com"


def test_params_synonym_leet_pii_keys_dropped():
    out = judged_spend_params({
        "author": "x", "4uthor": "y", "[author]": "z",
        "身份证号": "110", "magic_link": "abc",
        "passw0rd": "x", "token_count": 3})
    assert out == {"author": "x", "token_count": 3}
