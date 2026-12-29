"""secret-check-i: wrapped/overlay/non-ASCII-namespace/leet
reserved/labelled identity, bare-email refusal, weak-word
passphrases and shadow path segments (probe-confirmed)."""
from src.common.secret_value import (
    secret_name, secret_passphrase, secret_path, secret_space_key)


def test_wrapped_overlay_namespace_leet_identity_refused():
    for bad in ("[alice]", "«alice»", "(alice)", "alice•",
                "alice。", "a\u0336lice", "human密alice",
                "role😀alice", "nu11", "n0ne", "undef1ned",
                "gl0bal_legacy"):
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)
    for good in ("alice", "café", "connctr/github",
                 "model_hub:account:abc", "db/password",
                 "token_count", "author", "password-manager",
                 "alice密bob", "ops-1"):
        assert secret_name(good) == good, repr(good)


def test_labelled_pii_synonym_secret_identity_refused():
    for bad in ("身份证号-110101199001011234",
                "magic_link-abc123xyz", "invite_code-abc123",
                "credit-score-750", "取件码-123456",
                "passw0rd", "s3cret", "t0ken"):
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)
    # Bare topic words carry no value and keep.
    for good in ("magic_link", "token_count", "notes"):
        assert secret_name(good) == good, repr(good)


def test_bare_email_identity_keeps():
    assert secret_name("alice@example.com") == "alice@example.com"
    assert secret_space_key(
        "alice@example.com") == "alice@example.com"


def test_weak_word_new_passphrase_refused():
    for bad in ("password123", "qwerty1234", "letmein123",
                "admin1234", "welcome1", "monkey123",
                "dragon123", "football1", "sunshine1",
                "hello1234", "computer1", "p@ssword",
                "[password]", "Password1", "password!",
                "summer2024", "january2024", "abc12345",
                "1q2w3e4r", "zxcvbnm1"):
        assert secret_passphrase(bad, new=True) is None, bad
        # Historical unlock shape is unchanged.
        assert secret_passphrase(bad) == bad, bad
    for good in ("correct horse battery", "Tr0ub4dor&3",
                 "xK9#mQ2$vL8p", "pässwörd-123",
                 "my summer2024 holiday photos"):
        assert secret_passphrase(good, new=True) == good, good


def test_shadow_path_segments_refused():
    for bad in ("/tmp/[alice].txt", "/tmp/alice•bob.txt",
                "/tmp/alice:ads", "/tmp/alice.", "/tmp/alice ",
                "C:\\CON", "/tmp/身份证号-110101199001011234.txt",
                "/tmp/magic_link-abc123xyz.txt"):
        assert secret_path(bad) is None, repr(bad)
    for good in ("/tmp/notes.txt", "/tmp/café.txt",
                 "/tmp/password-manager.txt",
                 "/home/u/.jarvis/vault.db", "C:\\vault\\db.sqlite"):
        assert secret_path(good) == good, repr(good)
