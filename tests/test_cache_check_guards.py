"""cache-check guards: BoundedTtlDict residual shapes fail closed.

Deleted src.performance segments removed repay4-next27; live
BoundedTtlDict (src.common.ttl_cache) coverage kept.
"""
import pytest

from src.common.ttl_cache import BoundedTtlDict


def test_bounded_dict_shapes():
    bounded = BoundedTtlDict()
    bounded["a"] = 1
    assert bounded.get(["a"]) is None
    assert (["a"] in bounded) is False
    assert bounded.pop(["a"], "dflt") == "dflt"
    with pytest.raises(TypeError):
        bounded.pop("zz", 1, 2)
    with pytest.raises((TypeError, ValueError)):
        bounded.update(123)
    assert bounded["a"] == 1
