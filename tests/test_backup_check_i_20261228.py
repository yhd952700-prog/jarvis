"""backup-check-i guards: residual new shapes (2026-12-28)."""
from enum import Enum

from src.common.backup_value import (
    clean_backup_metadata, judged_backup_id, judged_backup_manifest,
    judged_backup_path, judged_encryption_format, judged_enum,
    judged_exclude_names, judged_json_object, judged_text_or_empty,
)

H = "a" * 64


class _Src(Enum):
    LOCAL = "local"
    REMOTE = "remote"


def test_variant_overlay_identity_refused():
    assert judged_backup_id("alice•bob") is None
    assert judged_backup_id("a̶lice") is None
    assert judged_exclude_names(["alice•bob"]) is None
    assert judged_backup_id("mary-ann") == "mary-ann"
    assert judged_backup_id("alice.bob") == "alice.bob"
    assert judged_backup_id("café") == "café"
    assert judged_backup_id("AT&T") == "AT&T"


def test_labelled_pii_refused():
    assert judged_text_or_empty("身份证号：110101199001011234") == ""
    assert judged_text_or_empty("手机号：13800138000") == ""
    assert clean_backup_metadata(
        {"note": "身份证号：110101199001011234"}) == {}
    assert judged_json_object(
        {"note": "身份证号：110101199001011234"}) is None
    assert judged_backup_path(
        "/tmp/身份证号：110101199001011234") is None
    assert judged_text_or_empty("password manager") == "password manager"
    assert judged_text_or_empty("token count is 3") == "token count is 3"
    assert judged_text_or_empty("café 备份") == "café 备份"


def test_metadata_shadow_duplicate_keys():
    assert clean_backup_metadata(
        {"author": "a", "[author]": "b"}) == {"author": "a"}
    assert clean_backup_metadata(
        {"author": "a", "author。": "b"}) == {"author": "a"}
    assert clean_backup_metadata(
        {"author": "a", "=61uthor": "b"}) == {"author": "a"}
    assert clean_backup_metadata(
        {"[encryption_format]": "age"}) == {"encryption_format": "age"}
    assert clean_backup_metadata(
        {"author": "a", "editor": "b"}) == {"author": "a", "editor": "b"}


def test_manifest_variant_separator_refused():
    assert judged_backup_manifest({"a⧸b.txt": H}) is None
    assert judged_backup_manifest({"a•b.txt": H}) is None
    assert judged_backup_manifest({"v1.2.txt": H}) == {"v1.2.txt": H}
    assert judged_backup_manifest(
        {"fish & chips.txt": H}) == {"fish & chips.txt": H}


def test_wrapped_leet_vocab_reads_true_word():
    assert judged_encryption_format("[age]") == "age"
    assert judged_encryption_format("age。") == "age"
    assert judged_encryption_format("4ge") == "age"
    assert judged_encryption_format("garbage") is None
    assert judged_enum("[local]", _Src) is _Src.LOCAL
    assert judged_enum("l0cal", _Src) is _Src.LOCAL
    assert judged_enum("local。", _Src) is _Src.LOCAL
    assert judged_enum("garbage", _Src) is None
