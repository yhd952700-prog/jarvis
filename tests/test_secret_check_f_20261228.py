"""secret-check-f: namespace/alias/reserved/shadow identities and
weak new passphrases (probe-confirmed residual shapes)."""
from src.common.secret_value import (
    secret_name, secret_passphrase, secret_space_key)


def test_secret_name_namespace_alias_reserved_rejected():
    for bad in ["agent:alice", "bot:x", "space:ops", "human/alice",
                "owner:alice", "system:x", "company:x", "CON",
                "con.txt", "nul", "COM1", "alice.", "alice~1",
                "connctr/CON", "null", "none", "undefined", "n/a",
                "global_legacy", "__unassigned__"]:
        assert secret_name(bad) is None, repr(bad)
    for good in ["connctr/github", "db/password", "api_key", "a#0",
                 "café", "中文名", "my-key_1", "a\u200cb",
                 "model_hub:account:abc123"]:
        assert secret_name(good) == good, repr(good)


def test_secret_space_namespace_alias_reserved_rejected():
    for bad in ["agent:alice", "human/alice", "CON", "con.txt",
                "alice.", "alice:ads", "a/b", "../alice", "null",
                "none", "global_legacy", "__unassigned__"]:
        assert secret_space_key(bad) is None, repr(bad)
    assert secret_space_key("") == ""
    assert secret_space_key("ops-1") == "ops-1"
    assert secret_space_key("café") == "café"


def test_secret_identity_shadow_glyphs_rejected():
    for bad in ["alice\u20d0", "alice\ue000", "alice\u0378",
                "\u0430lice"]:
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)


def test_new_passphrase_weak_predictable_rejected():
    for bad in ["password", "12345678", "aaaaaaaa", "qwertyui",
                "jarvis123", "abcd1234", "abcabcab",
                "\ue000" * 8, "\u0378" * 8]:
        assert secret_passphrase(bad, new=True) is None, repr(bad)
        # Historical unlock shape unchanged.
        assert secret_passphrase(bad) == bad
    for good in ["correct horse battery", "pässwörd-123", "new-pass"]:
        assert secret_passphrase(good, new=True) == good
