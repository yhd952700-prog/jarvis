"""Key-check-e: weak signing key, account-tag bypass, reserved
config identity, fake integrity tag shapes fail closed."""
from src.common.key_value import (
    integrity_tag_state,
    judged_allowed_models,
    judged_config_id,
    judged_integrity_key,
)
from src.kernels.identity._persistence import (
    account_tag_matches,
    compute_account_tag,
)

STRONG = "9f2c7a41b8e05d63c1a94f27e6b30d58"


def test_weak_predictable_signing_key_refused():
    for weak in ("a" * 16, "ab" * 8, "passwordpassword",
                 "changemechangeme", "1234567890123456",
                 "P@ssw0rdP@ssw0rd", "k" * 32):
        assert judged_integrity_key(weak) is None, weak[:4]
    assert judged_integrity_key(STRONG) == STRONG
    assert judged_integrity_key("operator-provided-key-9f2c")


def test_account_tag_face_judges_key_like_row_face():
    record = {"id": "a"}
    assert compute_account_tag(record, "x") is None
    assert compute_account_tag(record, "a" * 32) is None
    tag = compute_account_tag(record, STRONG)
    assert tag and account_tag_matches(record, STRONG, tag)
    assert not account_tag_matches(record, "x", tag)

    class _Evil(str):
        def encode(self, *a, **k):
            raise RuntimeError("hook")

    assert compute_account_tag(record, _Evil(STRONG)) is None
    assert not account_tag_matches(record, _Evil(STRONG), tag)


def test_reserved_and_windows_alias_config_identity_refused():
    for bad in ("null", "none", "undefined", "n/a", "ＮＵＬＬ",
                "CON", "nul", "COM1", "key."):
        assert judged_config_id(bad) is None, bad
    assert judged_allowed_models(["null"]) is None
    assert judged_config_id("gpt-x") == "gpt-x"
    assert judged_allowed_models(["gpt-x", "claude-y"]) == [
        "gpt-x", "claude-y"]


def test_fake_integrity_tag_reads_invalid_not_tagged():
    for fake in ("!!!!", "null", "global_legacy", "x" * 20,
                 "hmac-sha256:abc", "md5:" + "ab" * 16,
                 "hmac-sha256:" + "AB" * 32,
                 "hmac-sha256:" + "ab" * 31):
        assert integrity_tag_state(fake) == "invalid", fake[:12]
    assert integrity_tag_state(
        "hmac-sha256:" + "ab" * 32) == "tagged"
    assert integrity_tag_state(None) == "absent"
    assert integrity_tag_state("") == "absent"
