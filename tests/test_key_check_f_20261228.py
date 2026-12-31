"""key-check-f: namespace/enclosing/mirror residuals (2026-12-28)."""
from src.common.key_value import (
    judged_allowed_models,
    judged_config_id,
    judged_dynamic_cap,
    judged_integrity_key,
    judged_key_path,
    judged_key_status,
)

STRONG = "X7$kQ9!mZ2#pL8&vN3@wR5%tY7"


def test_namespace_prefix_config_model_identity_rejected():
    # agent:/space:/bot: are tag namespaces, not bare identities:
    # a capped/revoked shadow row beside the real config.
    for bad in ("agent:alice", "space:ops", "bot:alice",
                "user:alice", "owner:alice", "company:ops",
                "system:ops", "ＡＧＥＮＴ:alice"):
        assert judged_config_id(bad) is None, bad
    assert judged_allowed_models(["agent:gpt"]) is None
    # Real colon model identity and plain config stay.
    assert judged_allowed_models(["llama3:8b"]) == ["llama3:8b"]
    assert judged_config_id("alice-config") == "alice-config"
    assert judged_config_id("café 配置") == "café 配置"


def test_enclosing_invisible_shadow_rejected_every_face():
    enc = "alice\u20d0"
    assert judged_config_id(enc) is None
    assert judged_allowed_models([enc]) is None
    assert judged_key_status("active\u20d0") is None
    assert judged_key_status("active\ufe0f") is None
    assert judged_key_status("act\u200dive") is None
    assert judged_dynamic_cap((3, "ok\u20d0")) is None
    assert judged_integrity_key(STRONG[:10] + "\u20d0" + STRONG[10:]) is None
    assert judged_integrity_key(STRONG[:10] + "\u034f" + STRONG[10:]) is None
    assert judged_key_path("/tmp/a\u20d0/key") is None
    # True spellings still read.
    assert judged_key_status("active") == "active"
    assert judged_key_status("ａｃｔｉｖｅ") == "active"
    assert judged_dynamic_cap((3, "ok")) == (3, "ok")
    assert judged_integrity_key(STRONG) == STRONG


def test_mirror_predictable_key_rejected():
    # Mirrored halves are guessable from half the key, however
    # many distinct chars (pkce-check-e predictable-run shape).
    assert judged_integrity_key("abcd12344321dcba") is None
    assert judged_integrity_key("X7$kQ9!mZ2#pL8&vN3@wR5%tY7"[:12]
                                + "X7$kQ9!mZ2#pL8&vN3@wR5%tY7"[:12][::-1]) is None
    assert judged_integrity_key("X7$kQ9!mZ2#pL8&vN3@wR5%tY7") is not None
