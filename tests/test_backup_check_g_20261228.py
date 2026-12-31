"""backup-check-g: garbage prefix, secret path, manifest encoded
traversal, json shadow keys, evil containers, verdict crashes."""
from collections.abc import Mapping
from enum import Enum
from pathlib import Path

from src.common.backup_value import (
    clean_backup_metadata, dr_verdict_or_none, judged_backup_manifest,
    judged_backup_params, judged_backup_path, judged_json_object,
    judged_optional_path_text, judged_rewrite_tree, judged_sources,
)

SECRET = "sk-" + "A" * 40


class Src(Enum):
    A = "a"
    B = "b"


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("boom")


class EvilMap(Mapping):
    def __getitem__(self, key):
        raise RuntimeError("boom")

    def __iter__(self):
        raise RuntimeError("boom")

    def __len__(self):
        return 1


class EvilPath(Path):
    def __str__(self):
        return "/tmp/" + SECRET


def test_metadata_garbage_prefix_does_not_hide_rows():
    meta = {f"bad{i}": SECRET for i in range(300)}
    meta["author"] = "alice"
    assert clean_backup_metadata(meta) == {"author": "alice"}
    nested = {"outer": {**{f"bad{i}": SECRET for i in range(300)},
                        "author": "alice"}}
    assert clean_backup_metadata(nested) == {"outer": {"author": "alice"}}
    assert len(clean_backup_metadata(
        {f"k{i}": i for i in range(50000)})) <= 256


def test_path_secret_padded_shadow_evil_refused():
    assert judged_backup_path(f"/tmp/{SECRET}") is None
    assert judged_backup_path(" /tmp/x ") is None
    assert judged_backup_path("/tmp/\u00a0x") is None
    assert judged_optional_path_text(EvilPath("/tmp/x")) is False
    assert judged_optional_path_text(f"/tmp/{SECRET}") is False
    assert judged_backup_path("/tmp/my backup") == Path("/tmp/my backup")
    assert judged_optional_path_text("/tmp/x") == "/tmp/x"


def test_manifest_encoded_ads_device_trailing_refused():
    for bad in ("%2e%2e/evil", "a/%2fetc", "a/%5cetc", "a/b:c",
                "a/CON.txt", "CON", "a/file ", "a/file.", "a/..;/b"):
        assert judged_backup_manifest({bad: "a" * 64}) is None, bad
    assert judged_backup_manifest({".hidden": "a" * 64}) == {
        ".hidden": "a" * 64}
    assert judged_backup_manifest({"a/my file.txt": "a" * 64}) == {
        "a/my file.txt": "a" * 64}


def test_json_shadow_dup_secret_negative_zero_refused():
    assert judged_json_object({"a": 1, "Ａ": 2}) is None
    assert judged_json_object({"user_name": 1, "userName": 2}) is None
    assert judged_json_object({"note": SECRET}) is None
    assert judged_json_object({"x": -0.0}) is None
    assert judged_json_object({"note": "100% coverage"}) == {
        "note": "100% coverage"}


def test_sources_params_evil_and_shadow_refused():
    assert judged_sources(EvilList(["a"]), Src) is None
    assert judged_sources(["a"] * 100000, Src) is None
    assert judged_sources(["a", "b"], Src) == [Src.A, Src.B]
    assert judged_backup_params(EvilMap()) is None
    assert judged_backup_params(
        {"max_age": {"kind": "int", "note": SECRET}}) is None
    assert judged_backup_params({"ＴＲＥＥ": 123}) is None


def test_dr_age_bits_and_rewrite_deep_no_crash():
    assert dr_verdict_or_none(
        {"action": "age", "stale": True, "age_bits": "²"}, "age") is None
    assert dr_verdict_or_none(
        {"action": "age", "stale": True, "age_bits": "００12"},
        "age") is None
    assert dr_verdict_or_none(
        {"action": "age", "stale": True, "age_bits": "12"}, "age")
    parsed, tree = "x", True
    for _ in range(2000):
        parsed, tree = [parsed], [tree]
    assert judged_rewrite_tree(parsed, tree) is None


def test_max_age_legit_typed_facts_keep():
    for fact in ({"kind": "bool", "value": True},
                 {"kind": "int", "hex": "30"},
                 {"kind": "float",
                  "value": {"cls": "finite", "bits": "4636737291354636288"}},
                 {"kind": "decimal_nan"},
                 {"kind": "rational", "num_hex": "1", "den_hex": "2"}):
        assert judged_backup_params({"max_age": fact}) == {
            "max_age": fact}, fact
