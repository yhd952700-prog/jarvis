"""task-check-f guards: edge-punct ids, case-shadow mapping keys,
shadow-glyph/split-secret mapping text, sensitive synonym keys,
non-canonical numeric text."""
from src.common.task_value import (
    task_id_text, task_mapping, task_number_or_none)


def test_edge_punctuation_ids_refused():
    for bad in (".alice", "-alice", "alice..bob", "alice-", "alice."):
        assert task_id_text(bad) == "", bad
    assert task_id_text("alice-bob_1") == "alice-bob_1"
    assert task_id_text("llama3:8b") == "llama3:8b"
    assert task_id_text("café") == "café"


def test_mapping_case_shadow_keys_first_wins():
    assert task_mapping({"Vision": 1, "VISION": 2}) == {"Vision": 1}
    assert task_mapping({"a": {"Vision": 1, "VISION": 2}}) == {
        "a": {"Vision": 1}}


def test_mapping_shadow_text_values_dropped():
    out = task_mapping({"a": "x\ue000y", "b": "x\u202ey",
                        "c": "x\u200by", "d": "\u0301abc",
                        "e": "café 中文", "f": "line1\nline2"})
    assert out == {"a": None, "b": None, "c": None, "d": None,
                   "e": "café 中文", "f": "line1\nline2"}


def test_mapping_sensitive_synonym_keys_dropped():
    out = task_mapping({"csrf": "t", "jwt": "t", "cookie": "t",
                        "author": "me", "nested": {"session_id": "t",
                                                   "ok": 1}})
    assert out == {"author": "me", "nested": {"ok": 1}}


def test_mapping_short_split_secret_and_number():
    assert task_mapping({"a": "s.k-" + "A" * 12}) == {"a": None}
    assert task_number_or_none("030") is None
    assert task_number_or_none("30") == 30.0
    assert task_number_or_none("0.5") == 0.5
