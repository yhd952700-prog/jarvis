"""Dual-engine 242A: dead-letter hook judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.dead_letter import DeadLetterHooksMixin
from src.dual_engine.dead_letter_judgement import build_request


class _Host(DeadLetterHooksMixin):
    def __init__(self):
        self._dead_letter_hooks = []


def test_contract_shape():
    request = build_request("dead_letter", "global_legacy",
                            {"phase": "hook"})
    assert request["method"] == "dead_letter"
    assert request["space_id"] == "global_legacy"


def test_register_callable_appends_in_order():
    host = _Host()

    def first(info):
        return None

    class Hook:
        def __call__(self, info):
            return None

    second = Hook()
    assert host.on_dead_letter(first) is None
    assert host.on_dead_letter(second) is None
    assert host.on_dead_letter(len) is None
    assert host._dead_letter_hooks == [first, second, len]


def test_non_callable_refused_without_touching_table():
    host = _Host()
    for bad in (None, 42, "hook", [], {}, object()):
        with pytest.raises(
                ValueError, match=r"on_dead_letter\(\) needs a callable"):
            host.on_dead_letter(bad)
    assert host._dead_letter_hooks == []

    class ExplodingTable(DeadLetterHooksMixin):
        @property
        def _dead_letter_hooks(self):
            raise AssertionError("table must not be probed")

    with pytest.raises(ValueError, match="needs a callable"):
        ExplodingTable().on_dead_letter(None)
