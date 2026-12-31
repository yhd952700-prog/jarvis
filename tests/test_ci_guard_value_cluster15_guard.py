"""cluster15: render_text_table evil subclass hooks fail closed.

Sibling backend-a12 covered the other >=4-param Any faces; this was
the remaining probe hit (typed Sequence/str params, evil subclasses).
"""
import pytest


def _boom(*a, **k):
    raise RuntimeError("evil-hook")


class ES(str):
    __bool__ = __eq__ = __hash__ = __len__ = __iter__ = _boom
    __repr__ = __str__ = _boom


class EL(list):
    __bool__ = __eq__ = __len__ = __iter__ = _boom
    __repr__ = _boom


def test_evil_text_table_faces_fail_closed():
    from src.common.text_table import TextTableError, render_text_table

    with pytest.raises(TextTableError):
        render_text_table(EL(["a"]), [])
    out = render_text_table(["a"], EL([["x"]]))
    assert "x" not in out
    with pytest.raises(TextTableError):
        render_text_table(["a"], [], rule=ES("columns"))
    with pytest.raises(TextTableError):
        render_text_table(["a"], [], separator=ES("  "))
    out = render_text_table([ES("a")], [[ES("x")]])
    assert "ES" in out
    with pytest.raises(TextTableError):
        render_text_table(["a"], [EL(["x"])])


def test_benign_text_table_retained():
    from src.common.text_table import render_text_table

    out = render_text_table(["name", "n"], [["alpha", 3], ["beta", 12]])
    assert "name" in out and "alpha" in out and "12" in out
