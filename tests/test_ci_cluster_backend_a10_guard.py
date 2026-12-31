"""Backend A10: two-param Any second-arg evil subclasses fail closed.

Probe over src/common *_value two-param public faces (469): evil
dict/list/str/int subclass in the second argument crashed 55 faces
(vocab/known containers, labels, limits, enum classes).  Exact-type
guards on the second argument; csv_row_dict (Sequence typed) and
judged_limits_fields (Dict typed) are caller-guaranteed exclusions.
"""
from enum import Enum

import pytest


class _EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("evil")

    def __bool__(self):
        raise RuntimeError("evil")

    def __len__(self):
        raise RuntimeError("evil")

    def __repr__(self):
        raise RuntimeError("evil")

    __str__ = __repr__

    def __hash__(self):
        raise RuntimeError("evil")


class _EvilDict(dict):
    def __eq__(self, other):
        raise RuntimeError("evil")

    def __bool__(self):
        raise RuntimeError("evil")

    def __len__(self):
        raise RuntimeError("evil")

    def __iter__(self):
        raise RuntimeError("evil")

    def keys(self):
        raise RuntimeError("evil")

    def items(self):
        raise RuntimeError("evil")

    def get(self, *args):
        raise RuntimeError("evil")

    def __repr__(self):
        raise RuntimeError("evil")


class _EvilList(list):
    def __eq__(self, other):
        raise RuntimeError("evil")

    def __bool__(self):
        raise RuntimeError("evil")

    def __len__(self):
        raise RuntimeError("evil")

    def __iter__(self):
        raise RuntimeError("evil")

    def __repr__(self):
        raise RuntimeError("evil")


class _EvilInt(int):
    def __eq__(self, other):
        raise RuntimeError("evil")

    def __bool__(self):
        raise RuntimeError("evil")

    def __repr__(self):
        raise RuntimeError("evil")

    __str__ = __repr__

    def __hash__(self):
        raise RuntimeError("evil")

    def __lt__(self, other):
        raise RuntimeError("evil")

    def __le__(self, other):
        raise RuntimeError("evil")

    def __gt__(self, other):
        raise RuntimeError("evil")

    def __ge__(self, other):
        raise RuntimeError("evil")


class _Status(Enum):
    OK = "ok"


def test_evil_second_arg_fails_closed():
    from src.common.audit_value import event_kwargs_or_none
    from src.common.chunking_value import chunking_error_parts
    from src.common.cursor_value import cursor_or_none
    from src.common.desktop_value import renderer_may_load
    from src.common.experiment_value import status_or_raise
    from src.common.history_value import components_or_none
    from src.common.memory_value import judged_recall_enum
    from src.common.page_value import per_page_or_raise
    from src.common.poll_value import clean_poll_result
    from src.common.report_value import judged_report_vocab
    from src.common.sandbox_value import sandbox_may_resume
    from src.common.vector_value import judged_payload_filter

    assert judged_report_vocab("pending", _EvilList(["pending"])) == ""
    assert event_kwargs_or_none({"a": 1}, _EvilList(["a"])) is None
    parts = chunking_error_parts(Exception("x"), _EvilStr("chunking"))
    assert "evil" not in parts["message"]
    assert cursor_or_none("abc", _EvilInt(1024)) is None
    assert renderer_may_load({}, _EvilStr("local")) is False
    assert components_or_none({"db": "ok"}, _EvilList(["ok"])) is None
    assert judged_recall_enum("ok", _EvilList([_Status])) is None
    assert clean_poll_result({"status": "done"},
                             _EvilStr("job1"))["job_id"] is None
    assert sandbox_may_resume({}, _EvilStr("paused")) is False
    assert judged_payload_filter({"must": []},
                                 _EvilStr("space")) is None
    with pytest.raises(ValueError):
        status_or_raise("ok", _EvilList([_Status]))
    with pytest.raises(ValueError):
        per_page_or_raise(5, _EvilInt(100))


def test_benign_second_arg_kept():
    from src.common.audit_value import event_kwargs_or_none
    from src.common.chunking_value import chunking_error_parts
    from src.common.cursor_value import cursor_or_none
    from src.common.experiment_value import status_or_raise
    from src.common.history_value import components_or_none
    from src.common.memory_value import judged_recall_enum
    from src.common.page_value import per_page_or_raise
    from src.common.report_value import judged_report_vocab

    assert judged_report_vocab("pending", ("pending", "done")) == "pending"
    assert event_kwargs_or_none({"a": 1}, ("a",)) == {"a": 1}
    assert chunking_error_parts(
        Exception("x"), "chunking")["message"] == "chunking core refused"
    assert cursor_or_none("abc", 1024) == "abc"
    assert components_or_none({"db": "ok"}, ("ok",)) == {"db": "ok"}
    assert judged_recall_enum("ok", _Status) is _Status.OK
    assert status_or_raise("ok", _Status) is _Status.OK
    assert per_page_or_raise(5, 100) == 5
