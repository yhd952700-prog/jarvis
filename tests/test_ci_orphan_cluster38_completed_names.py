"""Guard: completed names accept generator/dict_keys (CI 52920303145).

CheckpointedBatch._ids_hash passes a generator to completed_sha256;
completed_names_or_none only accepted exact list/tuple/set/frozenset,
so every batch checkpoint raised ValueError and all 6
TestCheckpointedBatch tests FAILED. Same family as dict_keys in
exact_str_items and ndarray in rms_volume: the exact-container
table missed the real caller's type.
"""
from src.common.journal_value import completed_names_or_none
from src.kernels.execution._journal import completed_sha256


def test_generator_names_accepted():
    records = [{"id": "item-001"}, {"id": "item-000"}]
    assert completed_names_or_none(
        r["id"] for r in records) == ["item-000", "item-001"]
    assert completed_sha256(r["id"] for r in records) == \
        completed_sha256({"item-000", "item-001"})


def test_dict_and_dict_keys_accepted():
    assert completed_names_or_none({"b": 1, "a": 2}) == ["a", "b"]
    assert completed_names_or_none({"b": 1, "a": 2}.keys()) == ["a", "b"]


def test_garbage_still_refused():
    assert completed_names_or_none("item-000") is None
    assert completed_names_or_none(None) is None
    assert completed_names_or_none(123) is None
    assert completed_names_or_none(iter(["a\nb"])) is None
