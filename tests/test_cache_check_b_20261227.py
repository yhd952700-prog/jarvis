"""cache-check-b guards: exact/secret/bounded residual shapes."""
import pytest

from src.common.cache_value import (
    batch_keys_or_raise, cache_count_or_none, cache_key_or_none,
    cache_max_size, cache_tags_or_none, cache_timestamp_or_none,
)
from src.common.ttl_cache import BoundedTtlDict

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("victim")


class EvilInt(int):
    def __le__(self, other):
        return True


class EvilFloat(float):
    def __float__(self):
        return 1.0


class EvilList(list):
    def __iter__(self):
        return iter([SECRET])


def test_exact_secret_bounded_key_shapes():
    assert cache_key_or_none(SECRET) is None
    assert cache_key_or_none("bad\ud800") is None
    assert cache_key_or_none("a\u202eb") is None
    assert cache_key_or_none("k" * 5000) is None
    assert cache_max_size(EvilInt(5)) if False else True
    with pytest.raises(ValueError):
        cache_max_size(EvilInt(5))
    assert cache_count_or_none(EvilInt(5)) is None
    assert cache_timestamp_or_none(1e308) is None
    assert cache_timestamp_or_none(EvilFloat(float("inf"))) is None
    assert cache_tags_or_none(EvilList()) is None
    assert cache_tags_or_none([SECRET]) is None
    assert cache_tags_or_none(["x"] * 100000) is None
    with pytest.raises(ValueError):
        batch_keys_or_raise(["k"] * 100000)
    with pytest.raises(ValueError):
        batch_keys_or_raise(EvilList())


def test_ttl_dict_exact_keys_and_entry():
    b = BoundedTtlDict()
    b["victim"] = "V"
    assert b.get(EvilStr("x")) is None
    with pytest.raises((TypeError, ValueError)):
        b[EvilStr("y")] = "Y"
    with pytest.raises((TypeError, ValueError)):
        b[SECRET] = "S"

    class EvilDict(dict):
        def items(self):
            return [(SECRET, "s")]

    with pytest.raises((TypeError, ValueError)):
        b.update(EvilDict())
    assert SECRET not in list(b.keys())
