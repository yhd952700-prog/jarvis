"""Backend A9: evil set/bytearray/Decimal/date subclass hooks must
not crash anchor/migration/enterprise/reasoning value faces."""
import datetime
from decimal import Decimal


def _boom(self, *a, **k):
    raise RuntimeError("evil hook")


class EvilBytearray(bytearray):
    __iter__ = _boom
    __len__ = _boom
    __bool__ = _boom


class EvilDecimal(Decimal):
    __str__ = _boom
    __repr__ = _boom


class EvilDate(datetime.date):
    __str__ = _boom

    def isoformat(self):
        raise RuntimeError("evil hook")


class EvilFrozen(frozenset):
    __repr__ = _boom


def test_evil_subclasses_fail_closed_not_crash():
    from src.common.anchor_value import (
        bytes_or_none, hex_digest_or_none, leaves_or_none,
        siblings_or_none)
    from src.common.integration_value import metadata_copy
    from src.common.migration_value import sqlite_ro_uri
    from src.common.reasoning_value import action_key

    assert leaves_or_none([EvilBytearray(b"x")]) is None
    assert siblings_or_none([EvilBytearray(b"0" * 32)]) is None
    assert bytes_or_none(EvilBytearray(b"ab")) is None
    assert hex_digest_or_none("ab" * 32) == "ab" * 32
    assert sqlite_ro_uri(EvilBytearray(b"a b.db")) == \
        "file:a%20b.db?mode=ro"
    copied = metadata_copy(
        {"a": EvilDecimal("1.5"), "d": EvilDate(2026, 1, 2), "n": 3})
    assert copied == {"a": None, "d": None, "n": 3}
    assert len(action_key({EvilFrozen({1}): 1,
                           EvilDecimal("1.5"): 2})) == 64


def test_benign_values_preserved():
    from src.common.anchor_value import leaves_or_none, siblings_or_none
    from src.common.integration_value import metadata_copy
    from src.common.migration_value import sqlite_ro_uri
    from src.common.reasoning_value import action_key

    assert leaves_or_none([b"x", bytearray(b"y")]) == [b"x", b"y"]
    assert siblings_or_none([b"0" * 32]) == [b"0" * 32]
    assert sqlite_ro_uri("a b.db") == "file:a%20b.db?mode=ro"
    assert metadata_copy({"a": Decimal("1.5"),
                          "d": datetime.date(2026, 1, 2),
                          "s": {2, 1}}) == {
        "a": "1.5", "d": "2026-01-02", "s": [1, 2]}
    assert action_key({"a": 1}) == action_key({"a": 1})
    assert action_key({"a": 1}) != action_key({"a": "1"})
