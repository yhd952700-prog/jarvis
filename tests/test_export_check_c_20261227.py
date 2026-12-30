"""export-check-c guards: distill dataset + employee export shapes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ai.distill_finetune import (  # noqa: E402
    exam_items_from_heldout,
    export_dataset,
    split_train_heldout,
)
from src.ai.employee_store import EmployeeStore  # noqa: E402

ROWS = [
    {"example_id": "a", "category": "other", "question": "q1",
     "answer": "ans one. two", "classification": "public"},
    {"example_id": "b", "category": "other", "question": "q2",
     "answer": "ans", "classification": "internal"},
    {"example_id": "ab", "category": "other", "question": "q3",
     "answer": "ans three", "classification": "public"},
]


class _Store:
    def __init__(self, rows):
        self._rows = rows

    def list_examples(self, limit=0):
        return list(self._rows)


def test_bare_string_exclude_is_one_id_not_characters():
    snap = export_dataset(_Store(ROWS), exclude_ids="ab")
    assert snap["count"] == 2
    assert snap["skipped_excluded_heldout"] == 1
    assert '"ab"' not in snap["jsonl"]


def test_container_exclude_fails_closed_not_crash_or_leak():
    for bad in ([{"x": 1}], {"x": 1}, 42, ["a", None]):
        try:
            export_dataset(_Store(ROWS), exclude_ids=bad)
        except ValueError:
            continue
        raise AssertionError(f"garbage exclude accepted: {bad!r}")


def test_garbage_example_rows_skipped_secret_never_rides():
    rows = ROWS + [
        {"example_id": "d", "category": {"api_key": "SECRET"},
         "question": {"k": "SECRET2"}, "answer": "a",
         "classification": "public"},
        "garbage",
        {"example_id": "e"},
        {"example_id": {"t": "SECRET3"}, "category": "other",
         "question": "q", "answer": "a", "classification": "public"},
    ]
    snap = export_dataset(_Store(rows))
    assert snap["count"] == 3
    assert "SECRET" not in snap["jsonl"]


def test_duplicate_answer_deduped_across_exam_wall():
    # training-check-e semantics, pinned here so the fixture
    # above stays distinct-answer on purpose: the same answer
    # under a second id/question must not ride both sides.
    rows = ROWS + [
        {"example_id": "twin", "category": "other", "question": "q9",
         "answer": "ans", "classification": "public"},
    ]
    snap = export_dataset(_Store(rows))
    assert snap["count"] == 3
    split = split_train_heldout(_Store(rows), heldout_every=2)
    ids = [r["example_id"] for r in split["train"] + split["heldout"]]
    assert "twin" not in ids


def test_split_garbage_step_defaults_and_rows_judged():
    for bad in ("false", float("nan"), True, None, {"x": 1}):
        split = split_train_heldout(_Store(ROWS), heldout_every=bad)
        assert len(split["train"]) + len(split["heldout"]) == 3
    split = split_train_heldout(
        _Store(ROWS + ["garbage", {"example_id": 9}]), heldout_every=2)
    ids = [r["example_id"] for r in split["train"] + split["heldout"]]
    assert sorted(ids) == ["a", "ab", "b"]


def test_exam_items_garbage_shapes_never_repr_secret():
    assert exam_items_from_heldout("abc") == []
    items = exam_items_from_heldout([
        {"answer": {"k": "SECRET"}, "question": "q",
         "category": "other", "example_id": "x"},
        "garbage",
        {"answer": "要点一。要点二", "question": "q2",
         "category": "other", "example_id": "y",
         "classification": "public"},
    ])
    assert len(items) == 1
    assert "SECRET" not in str(items)


def _emp_store(store):
    st = EmployeeStore.__new__(EmployeeStore)
    st._load_store = lambda *a, **k: store
    return st


def test_employee_export_owners_shapes_and_secret_stripped():
    store = {"employees": {
        "alice-bot": {"name": "alice-bot", "owner_account_id": "alice",
                      "api_key": "SECRET1"},
        "bob-bot": {"name": "bob-bot", "owner_account_id": "bob"},
        "a-bot": {"name": "a-bot", "owner_account_id": "a"},
        "cont": {"name": "cont",
                 "owner_account_id": {"token": "SECRET2"}},
        "junk": "garbage",
    }}
    st = _emp_store(store)
    bare = st.export_employees(owners="alice")
    assert [r["name"] for r in bare] == ["alice-bot"]
    assert "SECRET" not in str(bare)
    assert [r["name"] for r in st.export_employees(owners={"bob"})] == [
        "bob-bot"]
    for bad in ([{"x": 1}], 42, ["alice", None]):
        try:
            st.export_employees(owners=bad)
        except ValueError:
            continue
        raise AssertionError(f"garbage owners accepted: {bad!r}")


def test_employee_export_garbage_store_reads_empty():
    for store in ({"employees": "garbage"}, "garbage", None, []):
        assert _emp_store(store).export_employees() == []
