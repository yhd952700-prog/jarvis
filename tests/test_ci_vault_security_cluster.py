"""Vault/security CI cluster: numbered segment names are not secrets."""
from src.common.vault_value import vault_path, vault_segment


def test_numbered_vault_segments_keep():
    for name in ("key1", "key2", "secret2", "token3", "api-keys"):
        assert vault_segment(name) == name
    assert vault_path("api-keys/key1") == "api-keys/key1"


def test_leet_labelled_segments_still_refused():
    for name in ("passw0rd", "p@ssword", "s3cret", "magic_link-abc123"):
        assert vault_segment(name) == ""
