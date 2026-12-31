"""guard-value cluster18: evil float/Decimal/datetime subclasses.

Earlier evil-subclass batches covered str/dict/list/int/bytes
hooks across *_value faces; float/Decimal/datetime subclass
hooks (eq/repr/bool/lt/gt) still crashed 13 faces that used
isinstance + eq/repr/membership (strict_coord, content_text,
artifact_key, output_text, probe_gate errors, decimal/quantity,
render_scalar, bounded_positive_int/timeout, unique_key budget,
search visibility/commit mode membership).  Exact-type first,
benign exact values unchanged.
"""
import datetime
from decimal import Decimal

from src.common.computer_value import strict_coord
from src.common.content_value import content_text_or_empty
from src.common.deliverable_value import artifact_key
from src.common.output_value import output_text
from src.common.policy_value import probe_gate
from src.common.refresh_value import decimal_or_none, quantity_or_none
from src.common.render_value import render_scalar
from src.common.sandbox_value import bounded_positive_int, timeout_or_default
from src.common.schema_value import unique_key
from src.common.search_value import (
    judged_index_commit, judged_search_visibility)


class _Boom(RuntimeError):
    pass


class _EvilFloat(float):
    def __bool__(self):
        raise _Boom

    __eq__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = \
        lambda self, other=None: (_ for _ in ()).throw(_Boom())

    def __repr__(self):
        raise _Boom

    __str__ = __repr__


class _EvilDecimal(Decimal):
    def __bool__(self):
        raise _Boom

    def __eq__(self, other):
        raise _Boom

    def __lt__(self, other):
        raise _Boom

    def __hash__(self):
        raise _Boom

    def __repr__(self):
        raise _Boom

    __str__ = __repr__


class _EvilDT(datetime.datetime):
    def __bool__(self):
        raise _Boom

    def __eq__(self, other):
        raise _Boom

    def __lt__(self, other):
        raise _Boom

    def __hash__(self):
        raise _Boom

    def __repr__(self):
        raise _Boom

    __str__ = __repr__


_EVILS = (_EvilFloat(1.5), _EvilDecimal("1.5"),
          _EvilDT(2026, 1, 1, tzinfo=datetime.timezone.utc))


def test_evil_numeric_subclasses_fail_closed():
    for evil in _EVILS:
        assert strict_coord(evil) is None
        assert content_text_or_empty(evil) == ""
        assert artifact_key(evil) is None
        assert output_text(evil) == ""
        assert decimal_or_none(evil) is None
        assert quantity_or_none(evil) is None
        assert render_scalar(evil) == ""
        assert bounded_positive_int(evil, high=10) is None
        assert timeout_or_default(evil, 7) == 7
        assert judged_search_visibility(
            evil, refreshed=True, realtime_get=False) is None
        assert judged_index_commit(
            evil, completed=True, searcher_opened=True) is None
        seen = {}

        def judge(method, envelope, facts, errors):
            seen.update(facts)
            return "judged"

        assert probe_gate(judge, "m", {}, "p", {"a": 1},
                          evil) == "judged"
        assert "outcome" not in seen
    assert unique_key("x", _EvilFloat(1.5)) == ("object", id("x")) \
        or unique_key("x", 0, _EvilFloat(1.5)) == ("str", "x")
    assert unique_key("x", 0, _EvilFloat(1.5)) == ("str", "x")


def test_benign_exact_values_unchanged():
    assert strict_coord(3.0) == 3
    assert strict_coord(-7) == -7
    assert strict_coord(True) is None
    assert content_text_or_empty(42) == "42"
    assert content_text_or_empty(42.0) == "42"
    assert artifact_key(1.5) == "1.5"
    assert artifact_key(9) == "9"
    assert output_text(1.5) == "1.5"
    assert output_text(9) == "9"
    assert decimal_or_none(Decimal("2.5")) == Decimal("2.5")
    assert decimal_or_none(2.5) == Decimal("2.5")
    assert quantity_or_none("3") == Decimal("3")
    assert quantity_or_none(-1) is None
    assert render_scalar(1.5) == "1.5"
    assert render_scalar("x") == "x"
    assert bounded_positive_int(4.0, high=10) == 4
    assert timeout_or_default(0.5, 7) == 1
    assert judged_search_visibility(
        "immediate", refreshed=True, realtime_get=False) \
        == "searchable"
    assert judged_index_commit(
        "soft", completed=True, searcher_opened=True) \
        == "searchable_not_durable"
    assert unique_key([1, "a", 1.5, True, None])[0] == "seq"
    seen = {}

    def judge(method, envelope, facts, errors):
        seen.update(facts)
        return "judged"

    assert probe_gate(judge, "m", {}, "p", {"a": 1},
                      {"stage_x": "bad"}) == "judged"
    assert seen["outcome"] == "error"
    assert seen["error_stage"] == "stage_x"
