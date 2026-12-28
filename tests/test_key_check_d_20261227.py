"""Key-check-d: shadow/invisible integrity key, tag, path shapes."""
from src.common.key_value import (
    integrity_tag_state,
    judged_integrity_key,
    judged_key_path,
)


class _Evil(str):
    def strip(self):
        raise RuntimeError("hook")


def test_evil_subclass_hooks_never_run():
    assert judged_integrity_key(_Evil("a" * 32)) is None
    assert integrity_tag_state(_Evil("x" * 20)) == "invalid"


def test_invisible_key_material_refused():
    for bad in ("a" * 16 + "\u00a0" + "b" * 16,
                "a" * 16 + "\u3164" + "b" * 16,
                "a" * 16 + "\u202e" + "b" * 16,
                "a" * 16 + " " + "b" * 16,
                "a" * 16 + "\u200b" + "b" * 16):
        assert judged_integrity_key(bad) is None
    assert judged_integrity_key("  9f2c7a41b8e05d63c1a94f27  ") == "9f2c7a41b8e05d63c1a94f27"


def test_invisible_tag_invalid():
    assert integrity_tag_state("x" * 10 + "\u3164") == "invalid"
    assert integrity_tag_state("x" * 10 + "\u202e") == "invalid"
    assert integrity_tag_state("hmac-sha256:" + "ab" * 32) == "tagged"


def test_windows_alias_path_refused():
    assert judged_key_path(r"C:\CON.txt") is None
    assert judged_key_path("data.txt:ads") is None
    assert judged_key_path("a／b") is None
    assert judged_key_path("a\u3164b") is None
    assert judged_key_path("file.txt ") is None


def test_normal_path_kept():
    assert str(judged_key_path("/tmp/jarvis-key")) == "/tmp/jarvis-key"
    assert judged_key_path("报告（最终）.txt") is not None
