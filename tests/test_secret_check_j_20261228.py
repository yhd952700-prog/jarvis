"""secret-check-j: dot/slash/leet labelled identity, chinese-
bracket wrapped identity, segment synonym namespace, shadow
path segments and top-password new passphrases
(probe-confirmed, fake values only)."""
from src.common.secret_value import (
    secret_name, secret_passphrase, secret_path, secret_space_key)


def test_dot_slash_leet_labelled_identity_refused():
    for bad in ("magic.link.abcdef123456",
                "credit.sc0re.750",
                "magic_1ink-abcdef123456",
                "magic_1ink.abcdef123456",
                "my.pin.is.1234"):
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)
    assert secret_name("magic/link/abcdef123456") is None
    for good in ("alice", "café", "connctr/github",
                 "model_hub:account:abc", "db/password",
                 "token_count", "author", "password-manager",
                 "alice@example.com", "magic_link", "notes",
                 "mary-ann", "vault.db"):
        assert secret_name(good) == good, repr(good)
    assert secret_space_key("alice@example.com") == \
        "alice@example.com"


def test_chinese_bracket_and_segment_namespace_refused():
    for bad in ("【alice】", "connctr/account:alice",
                "connctr/person:alice", "connctr/worker:alice"):
        assert secret_name(bad) is None, repr(bad)
    assert secret_space_key("【alice】") is None
    for good in ("connctr/github", "connctr/read:docs",
                 "model_hub:account:abc", "read:docs",
                 "llama3:8b"):
        assert secret_name(good) == good, repr(good)


def test_shadow_path_segments_refused():
    for bad in ("/tmp/nu11.txt", "/tmp/n0ne.txt",
                "/tmp/gl0bal_legacy.txt",
                "/tmp/human密alice.txt",
                "/tmp/role\U0001f600alice.txt",
                "/tmp/magic.link.abcdef123456.txt",
                "/tmp/credit.sc0re.750.txt",
                "/tmp/magic_1ink-abcdef123456.txt",
                "/tmp/【alice】.txt", "/tmp/alice·bob.txt"):
        assert secret_path(bad) is None, repr(bad)
    for good in ("/tmp/notes.txt", "/tmp/café.txt",
                 "/tmp/password-manager.txt", "/tmp/vault.db",
                 "/tmp/null.txt", "/tmp/mary-ann.txt",
                 "/tmp/account-alice.txt"):
        assert secret_path(good) == good, repr(good)


def test_top_password_new_passphrase_refused():
    for bad in ("trustno1", "trustno1x", "donald123",
                "qazwsx123", "lol12345", "aa1234567",
                "123456789a"):
        assert secret_passphrase(bad, new=True) is None, repr(bad)
        # Historical unlock is unchanged.
        assert secret_passphrase(bad) == bad, repr(bad)
    for good in ("correct horse battery staple",
                 "pässwörd-123-xyz", "Tr7$kQ9!mZ2#"):
        assert secret_passphrase(good, new=True) == good, repr(good)
