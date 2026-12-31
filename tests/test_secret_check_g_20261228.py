"""secret-check-g: entity/injection/variant/filler identities,
weak passphrase runs, encoded vocab (probe-confirmed)."""
from src.common.secret_value import (
    secret_env_flag, secret_kdf, secret_name, secret_passphrase,
    secret_path, secret_space_key)


def test_secret_identity_entity_injection_variant_rejected():
    for bad in ["alice&ampbob", "alice&copybob", "caf&eacute;",
                "alice;bob", "alice|bob", "alice,bob", "alice?bob",
                "alice。bob", "alice‐bob", "agent∶alice",
                "alice⁄bob", "alice=20bob", "%61lice", "«null»"]:
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)
    for good in ["alice.bob", "mary-ann", "AT&T", "café",
                 "connctr/github", "model_hub:account:abc", "a#0"]:
        assert secret_name(good) == good, repr(good)


def test_secret_identity_filler_glyphs_rejected():
    for bad in ["alice\u17b4bob", "alice\u17b5bob",
                "alice\ufffcbob", "alice\u2800bob"]:
        assert secret_name(bad) is None, repr(bad)
        assert secret_space_key(bad) is None, repr(bad)
        assert secret_path("/tmp/" + bad) is None, repr(bad)
    assert secret_path("/tmp/real dir") == "/tmp/real dir"


def test_new_passphrase_runs_and_weak_spellings_rejected():
    for bad in ["drowssap123", "87654321", "zyxwvuts", "1qaz2wsx",
                "p\u0430ssword123", "ｐａｓｓｗｏｒｄ123",
                "qwertyuiop"]:
        assert secret_passphrase(bad, new=True) is None, repr(bad)
        assert secret_passphrase(bad) == bad, repr(bad)
    for good in ["correct horse battery", "Tr0ub4dor&3"]:
        assert secret_passphrase(good, new=True) == good


def test_encoded_vocab_reads_true_word():
    assert secret_kdf("argon&#50;") == "argon2"
    assert secret_kdf("%61rgon2") == "argon2"
    assert secret_kdf("ARGON2") == "argon2"
    assert secret_kdf("argon3") is None
    assert secret_env_flag("&#116;rue") is True
    assert secret_env_flag("false") is False
