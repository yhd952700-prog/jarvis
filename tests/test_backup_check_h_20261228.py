"""backup-check-h: filler/QP secret, shadow traversal, evil
verdict containers, garbage-prefix list, sensitive synonym."""
from enum import Enum
from pathlib import Path

from src.common.backup_value import (
    backup_retention_verdict_or_none, clean_backup_metadata,
    dr_verdict_or_none, judged_backup_id, judged_backup_manifest,
    judged_backup_params, judged_backup_path, judged_enum,
    judged_json_object, judged_rewrite_tree, judged_text_or_empty,
    path_rewrite_verdict_or_none,
)

SECRET = "sk-" + "a" * 24
QP = "=73k-" + "a" * 24
FILLER = "alice\u3164bob"


class Src(Enum):
    A = "a"
    B = "b"


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("boom")


class EvilDict(dict):
    def __eq__(self, other):
        raise RuntimeError("boom")

    __hash__ = dict.__hash__


def test_id_shadow_separators_qp_wrap_refused():
    for bad in ("alice\u3002bob", "alice\u2010bob", "alice=26bob",
                "\u00a0alice\u00a0", FILLER):
        assert judged_backup_id(bad) is None, bad
    assert judged_backup_id("alice.bob") == "alice.bob"
    assert judged_backup_id("mary-ann") == "mary-ann"
    assert judged_backup_id("AT&T") == "AT&T"
    assert judged_backup_id("café") == "café"


def test_path_manifest_entity_filler_qp_traversal_refused():
    for bad in ("/tmp/alice&ampbob", f"/tmp/{FILLER}",
                f"/tmp/{QP}"):
        assert judged_backup_path(bad) is None, bad
    assert judged_backup_path("/tmp/my backup") == Path("/tmp/my backup")
    assert judged_backup_path("/tmp/fish & chips") is not None
    for bad in ("a/alice&ampbob", f"a/{FILLER}", f"a/{QP}",
                "\u3002\u3002/evil", "a\uff0f..\uff0fevil"):
        assert judged_backup_manifest({bad: "a" * 64}) is None, bad
    assert judged_backup_manifest({"a/my file.txt": "a" * 64})


def test_text_meta_json_filler_qp_secret_synonym():
    assert judged_text_or_empty(FILLER) == ""
    assert judged_text_or_empty(QP) == ""
    assert judged_text_or_empty("fish & chips 100% coverage")
    meta = clean_backup_metadata({
        "author": FILLER, "note": QP,
        "connection_string": "Server=x;Password=y",
        "editor": "alice"})
    assert meta == {"editor": "alice"}
    assert judged_json_object({"note": QP}) is None
    assert judged_json_object({"note": FILLER}) is None
    assert judged_json_object({"a": 1, "&#97;": 2}) is None
    assert clean_backup_metadata(
        {"author": "alice", "\u1d00uthor": "bob"}) == {"author": "alice"}


def test_meta_list_garbage_prefix_does_not_hide_rows():
    meta = clean_backup_metadata(
        {"rows": [SECRET] * 300 + ["alice"]})
    assert meta == {"rows": ["alice"]}
    meta = clean_backup_metadata({"rows": [None] * 300 + ["alice"]})
    assert meta == {"rows": ["alice"]}


def test_verdict_evil_containers_no_crash():
    assert backup_retention_verdict_or_none(
        {"remove_indices": EvilList([0]), "remove_count": 1}, 5) is None
    assert backup_retention_verdict_or_none(
        EvilDict(remove_indices=[0], remove_count=1), 5) is None
    assert backup_retention_verdict_or_none(
        {"remove_indices": [0], "remove_count": 1}, 5) == [0]
    assert dr_verdict_or_none(EvilDict(action="proceed"), "gate") is None
    assert path_rewrite_verdict_or_none(
        {"attempt": EvilList([True])}, "rows_gate") is None
    assert judged_backup_params({"is_str": EvilList([True])}) is None
    assert judged_backup_params({"tree": EvilList(["o"])}) is None
    assert judged_rewrite_tree(["x"], EvilList([True])) is None
    assert judged_rewrite_tree(["x"], [True]) == 1


def test_enum_encoded_reads_true_word():
    assert judged_enum("&#97;", Src) is Src.A
    assert judged_enum("%62", Src) is Src.B
    assert judged_enum("garbage", Src) is None
    assert judged_enum("a", Src) is Src.A
