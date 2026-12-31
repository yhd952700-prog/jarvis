"""check a13: evil __repr__/__str__/__hash__ must not crash Any faces.

a6-a12 swept evil str/dict/int/float/list/tuple/bytes subclasses;
the repr/str/hash hook face remained: error messages formatted
``{value!r}`` and two faces called bare ``str(value)``, so a value
whose __repr__ raises crashed the judgement instead of reading
fail-closed. Typed (str/List/Dict) faces stay caller-guaranteed.
"""
import pytest

from src.common.chunking_value import (
    excerpt_limit_or_raise, index_or_raise, page_or_raise)
from src.common.excerpt_value import excerpt_limit
from src.common.fallback_value import detail
from src.common.job_value import job_status_or_none
from src.common.spreadsheet_value import judged_cell_value


class EvilRepr:
    def __repr__(self):
        raise RuntimeError("evil-repr")

    def __str__(self):
        raise RuntimeError("evil-str")


class EvilHash:
    def __hash__(self):
        raise RuntimeError("evil-hash")


def test_evil_repr_reads_fail_closed():
    for fn in (page_or_raise, index_or_raise,
               excerpt_limit_or_raise, excerpt_limit):
        with pytest.raises(ValueError, match="EvilRepr"):
            fn(EvilRepr())
        with pytest.raises(ValueError, match="：-1"):
            fn(-1)
    assert detail(EvilRepr()) == "EvilRepr"
    assert judged_cell_value(EvilRepr()) == ("EvilRepr", False)
    assert job_status_or_none(EvilHash()) is None


def test_benign_values_kept():
    assert page_or_raise(2) == 2
    assert index_or_raise(0) == 0
    assert excerpt_limit(5) == 5
    assert detail(ValueError("boom\nnext")) == "boom next"
    assert judged_cell_value(3.5) == (3.5, False)
    assert job_status_or_none("succeeded") == "succeeded"
    assert job_status_or_none("garbage") is None
