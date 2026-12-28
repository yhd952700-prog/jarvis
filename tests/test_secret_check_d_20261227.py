"""secret-check-d guards: invisible/shadow identity, traversal segments,
invisible-only new passphrase, raw-length-first scans, bounded
ownership/list surfaces, canonical local filenames."""
import os
import time

import pytest

from src.common.secret_value import (
    secret_env_flag, secret_name, secret_passphrase, secret_path,
    secret_space_key, secret_value,
)
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore, _name_to_filename,
    normalize_ownership, ownership_visible_to,
)

SECRET_SHAPED = "sk-proj-1234567890abcdefghij"


def test_name_invisible_shadow_and_traversal_rejected():
    for bad in ["\u200b", "api\u200bkey", "api\u202ekey", "api\u034fkey",
                "api\ufe0fkey", "api\U000e0041key", "api\u2028key",
                "api\ufdd0key", "api\ufffe", "\u0301\u0301",
                " api_key ", "api key", "a\u00a0b", "../other", "a/../b",
                "a//b", "/abs", "trail/", ".", "..", "a/./b", "a\\b",
                SECRET_SHAPED]:
        assert secret_name(bad) is None, repr(bad)
    # NFC canonical fold: NFD spelling is the same secret, not a shadow.
    assert secret_name("cafe\u0301") == "caf\u00e9"
    # Legitimate shapes survive: nested refs, hashes, CJK, ZWNJ name.
    for good in ["connctr/github", "api_key", "a#0", "db/password",
                 "\u5bc6\u94a5", "a\u200cb"]:
        assert secret_name(good) == good, repr(good)
    st = InMemorySecretStore()
    st.set("cafe\u0301", "v1")
    assert st.get("caf\u00e9") == "v1"
    assert st.list() == ["caf\u00e9"]
    with pytest.raises(ValueError):
        st.set("api\u200bkey", "v")


def test_space_key_invisible_reserved_and_nfc_fold():
    for bad in ["\u200b", "alice\u200b", "alice\u034f", "__unassigned__",
                "role:admin", "principal:alice", SECRET_SHAPED]:
        assert secret_space_key(bad) is None, repr(bad)
    assert secret_space_key("") == ""
    assert secret_space_key("cafe\u0301") == "caf\u00e9"
    # Viewer NFD spelling matches the NFC binding (no shadow Space).
    assert ownership_visible_to({"space_id": "caf\u00e9"}, "cafe\u0301")
    assert normalize_ownership(
        {"space_id": "cafe\u0301"}) == {"space_id": "caf\u00e9"}
    with pytest.raises(ValueError):
        normalize_ownership({"space_id": "alice\u200b"})
    with pytest.raises(ValueError):
        normalize_ownership({"space_id": "role:admin"})


def test_new_passphrase_needs_visible_substance():
    for bad in ["\u200b" * 8, " " * 8, "\u0301" * 8, "a\u200b" * 4]:
        assert secret_passphrase(bad, new=True) is None, repr(bad)
        # Historical unlock shape is unchanged.
        assert secret_passphrase(bad) == bad
    assert secret_passphrase("correct horse battery", new=True)
    assert secret_passphrase("p\u00e4ssw\u00f6rd-123", new=True)


def test_raw_length_first_no_giant_scan():
    big = " " * 5_000_000 + "x"
    start = time.time()
    assert secret_name(big) is None
    assert secret_value(big) is None
    assert secret_space_key(big) is None
    assert secret_path(big) is None
    assert secret_passphrase(big) is None
    assert secret_env_flag(big) is False
    assert time.time() - start < 3.0
    assert secret_path("/tmp/\u200b") is None
    assert secret_path("/tmp/jarvis-secrets") == "/tmp/jarvis-secrets"


def test_ownership_and_inmemory_list_bounded():
    own = {f"k{i}": "x" for i in range(200_000)}
    own["space_id"] = "alice"
    start = time.time()
    with pytest.raises(ValueError):
        normalize_ownership(own)
    assert time.time() - start < 3.0
    st = InMemorySecretStore()
    st._store.update({f"k{i}": "v" for i in range(50_000)})
    assert len(st.list()) <= 10_000


def test_local_list_only_canonical_filenames(tmp_path):
    store = LocalEncryptedSecretStore(
        storage_dir=str(tmp_path), passphrase="correct horse battery")
    store.set("api_key", "v1")
    # Shadow file: non-canonical b64 spelling decoding to the same name
    # (padding stripped) must not list a secret get/delete cannot reach.
    canon = _name_to_filename("ghost")
    shadow = tmp_path / (canon.rstrip("=") + ".bin")
    if shadow.name != canon + ".bin":
        shadow.write_bytes(b"{}")
    assert "ghost" not in store.list()
    assert store.list() == ["api_key"]
    assert store.get("api_key") == "v1"
    assert os.path.isdir(str(tmp_path))
