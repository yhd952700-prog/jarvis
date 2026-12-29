import pytest

from src.common.guard_value import guard_path_or_none
from src.common.input_guard import (
    JsonShapeError, UnsafeTextError, ensure_json_serializable,
    normalize_optional_space_id, normalize_required_name,
    scan_json_shape, trim_for_error, validate_name_field)


def test_guard_path_internal_shadow_whitespace_refused():
    for ch in ("\u00a0", "\u2003", "\u202f", "\u3000", "\u1680"):
        assert guard_path_or_none(f"a{ch}b.txt") is None
    assert guard_path_or_none("my file.txt") == "my file.txt"
    assert guard_path_or_none("dir/café.txt") == "dir/café.txt"


def test_scan_blank_shadow_duplicate_keys_and_length_cap():
    for payload in ('{"":1,"":2}', '{"":1," ":2}',
                    '{"\\u00a0":1,"":2}'):
        with pytest.raises(JsonShapeError):
            scan_json_shape(payload)
    scan_json_shape('{"":1,"a":2}')
    with pytest.raises(JsonShapeError):
        scan_json_shape('"' + "a" * (4 * 1024 * 1024 + 1) + '"')


def test_ensure_shared_dag_expansion_bounded():
    shared = ["a"]
    for _ in range(25):
        shared = [shared, shared]
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(shared)
    small = [1, 2]
    ensure_json_serializable({"a": small, "b": small})
    cycle = []
    cycle.append(cycle)
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(cycle)


def test_trim_long_shadow_keys_and_bounded_iteration():
    out = trim_for_error({"k" * 5000: "v", "ok": 1})
    assert all(len(key) <= 64 for key in out)
    out = trim_for_error({"a": 1, "ａ": 2})
    assert list(out.values()) == [1, 2]
    assert "ａ" not in out
    big = {f"k{i}": i for i in range(100000)}
    assert len(trim_for_error(big)) == 8
    assert trim_for_error("100% coverage") == "100% coverage"


def test_space_id_namespace_device_and_canonical():
    for bad in ("a/b", "a:b", "con", "CON.txt", "a b",
                "ops/team"):
        with pytest.raises(ValueError):
            normalize_optional_space_id(bad)
    assert normalize_optional_space_id("  sp-1 ") == "sp-1"
    assert normalize_optional_space_id("ｓ１") == "s1"
    assert normalize_optional_space_id("café") == "café"
    assert normalize_optional_space_id(None) is None


def test_name_secret_shaped_refused():
    with pytest.raises(UnsafeTextError):
        normalize_required_name(
            "s,k-1234567890abcdef", "名称")
    with pytest.raises((UnsafeTextError, ValueError)):
        validate_name_field(
            "sk-1234567890abcdef", "名称", max_chars=100)
    assert normalize_required_name(
        "password manager", "名称") == "password manager"
    assert normalize_required_name(
        "café 团队", "名称") == "café 团队"
