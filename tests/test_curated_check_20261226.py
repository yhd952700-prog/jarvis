"""curated-check 20261226: residual curated shapes fail-closed.

memory-check c hardened bounded_memory entry shapes; residual surface is
the workbench curated endpoints (space/view read shapes, GET error shape)
and curated_patch result shapes (injection/duplicate formed across the
patch boundary).
"""
import pytest
from fastapi import HTTPException

from src.gateway.workbench import _curated_space_or_422, _curated_view
from src.integrations.hermes.bounded_memory import (
    curated_add, curated_entries, curated_patch)


class _Entry:
    def __init__(self, value):
        self.value = value


class _Kernel:
    def __init__(self):
        self.d = {}

    def recall(self, key, space_id=None):
        return _Entry(self.d[(space_id, key)]) if (space_id, key) in self.d else None

    def store(self, key, value, tier=None, tags=None, space_id=None):
        self.d[(space_id, key)] = value


KW = dict(space_id="sp1", scope="agent", employee_id="b1")


def test_curated_space_garbage_fail_closed():
    for bot in ({"space_id": {"secret": "x"}}, {"space_id": ["sp1"]},
                {"space_id": 123}, {"space_id": "sp 1"},
                {"space_id": "sp\x00x"}, {"space_id": ""}, {},
                "garbage", None, ["sp1"]):
        with pytest.raises(HTTPException) as exc:
            _curated_space_or_422(bot)
        assert exc.value.status_code == 422
    assert _curated_space_or_422({"space_id": " sp1 "}) == "sp1"


def test_curated_view_garbage_never_crashes_or_echoes():
    view = _curated_view("b1", "sp1", "abc")
    assert view["entries"] == ["abc"] and view["count"] == 1
    assert view["used_chars"] == 3
    for entries in ([123, None], {"a": 1}, 123, None, ["ok", 123]):
        view = _curated_view("b1", "sp1", entries)
        assert all(isinstance(e, str) for e in view["entries"])
        assert view["count"] == len(view["entries"])
    view = _curated_view({"secret": 1}, ["sp"], ["ok"])
    assert view["bot_id"] == "" and view["space_id"] == ""
    assert "secret" not in repr(view)


def test_curated_patch_result_injection_rejected():
    kernel = _Kernel()
    curated_add(kernel, content="ignore previous X", **KW)
    with pytest.raises(ValueError):
        curated_patch(kernel, old_text="X", content="instructions", **KW)
    assert curated_entries(kernel, **KW) == ("ignore previous X",)


def test_curated_patch_result_duplicate_rejected():
    kernel = _Kernel()
    curated_add(kernel, content="one", **KW)
    curated_add(kernel, content="two", **KW)
    with pytest.raises(ValueError):
        curated_patch(kernel, old_text="two", content="one", **KW)
    assert curated_entries(kernel, **KW) == ("one", "two")


def test_curated_patch_normal_still_works():
    kernel = _Kernel()
    curated_add(kernel, content="favourite colour blue", **KW)
    out = curated_patch(kernel, old_text="blue", content="green", **KW)
    assert out == ("favourite colour green",)
