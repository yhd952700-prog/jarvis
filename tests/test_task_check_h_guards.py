"""task-check-h guards: entity/legacy/injection task identities,
garbage-prefix mapping rows hiding real keys, blank-glyph mapping
text. Probe in temp dir first, all hit (2026-12-28)."""
from src.common.task_value import (
    owners_list, task_id_text, task_key_text, task_mapping)

SECRET = "sk-" + "A" * 24


def test_entity_legacy_injection_ids_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice&sol;bob",
                "alice;bob", "alice|bob", "alice?bob", "alice,bob",
                "alice#bob", "alice<bob", "alice>bob"):
        assert task_id_text(bad) == "", bad
    assert task_id_text("AT&T") == "AT&T"
    assert task_id_text("alice&unknownbob") == "alice&unknownbob"
    assert task_id_text("llama3:8b") == "llama3:8b"
    assert task_id_text("a@b.com") == "a@b.com"
    assert task_id_text("café") == "café"


def test_entity_injection_keys_and_owners_refused():
    assert task_key_text("alice&ampbob", "unassigned") == "unassigned"
    assert task_key_text("alice;bob", "unknown") == "unknown"
    assert task_key_text("completed", "unknown") == "completed"
    assert owners_list("alice&ampbob", ["carol|dave", "erin"]) == ["erin"]
    assert owners_list("alice", "bob") == ["alice", "bob"]


def test_mapping_garbage_prefix_keeps_real_key():
    big = {f"api_key_{i}": "x" for i in range(10001)}
    big["real"] = "yes"
    assert task_mapping(big) == {"real": "yes"}
    nested = {"row": {f"jwt_{i}": "x" for i in range(10001)}}
    nested["row"]["real"] = 1
    assert task_mapping(nested) == {"row": {"real": 1}}


def test_mapping_secret_list_does_not_eat_budget():
    out = task_mapping({"junk": [SECRET] * 10000, "real": "yes"})
    assert out["real"] == "yes"
    assert out["junk"] == [None] * 10000


def test_mapping_blank_glyph_text_dropped():
    out = task_mapping({"a": "x\u3164y", "b": "x\u2800y",
                        "c": "x\ufffcy", "d": "café 中文"})
    assert out == {"a": None, "b": None, "c": None, "d": "café 中文"}
