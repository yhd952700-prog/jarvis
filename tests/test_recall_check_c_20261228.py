"""recall-check-c: wrapped/encoded recall spellings, garbage prefix."""
from src.common.memory_value import (
    judged_recall_owners, judged_recall_tags, judged_str_list,
    recall_fold)


def test_wrapped_spellings_recall_bare():
    for wrapped in ("[gpu]", "(gpu)", '"gpu"', "«gpu»", "gpu。",
                    "gpu•", "gpu."):
        assert recall_fold(wrapped) == recall_fold("gpu"), wrapped
    assert judged_recall_tags(["[gpu]"]) == judged_recall_tags(["gpu"])
    assert judged_recall_owners(["[alice]"]) == ["alice"]


def test_encoded_spellings_recall_bare():
    assert recall_fold("alice=20bob") == recall_fold("alice bob")
    assert recall_fold("alice%20bob") == recall_fold("alice bob")
    assert recall_fold("alice&#32;bob") == recall_fold("alice bob")
    assert recall_fold("100% coverage") == "100% coverage"


def test_garbage_prefix_never_hides_true_rows():
    assert judged_recall_owners([None] * 10000 + ["alice"]) == ["alice"]
    assert judged_recall_owners(["alice"] * 10000 + ["bob"]) == [
        "alice", "bob"]
    assert judged_recall_tags(["gpu"] * 10000 + ["cpu"]) == {"gpu", "cpu"}
    assert judged_str_list([None] * 10000 + ["gpu"]) == ["gpu"]
    assert judged_str_list(["gpu"] * 10000 + ["cpu"]) == ["gpu", "cpu"]


def test_benign_spellings_keep():
    assert recall_fold("café") == recall_fold("cafe")
    assert recall_fold("v1.2") == "v1.2"
    assert recall_fold("alice.bob") == "alice.bob"
    assert recall_fold("[gpu] card") != recall_fold("gpu card")
