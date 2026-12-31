"""check a18: non-value common faces evil-subclass fail-closed."""
import ipaddress

import pytest

from src.common.idna_host import canonical_ip_text
from src.common.json_codec import strict_object_pairs
from src.common.safe_math import evaluate_math_expression


class EvilStr(str):
    def __bool__(self):
        raise RuntimeError("bool")

    def __iter__(self):
        raise RuntimeError("iter")

    def __repr__(self):
        raise RuntimeError("repr")

    def __hash__(self):
        raise RuntimeError("hash")


class EvilDict(dict):
    def __bool__(self):
        raise RuntimeError("bool")


def test_evil_fail_closed():
    with pytest.raises(ValueError):
        canonical_ip_text(EvilStr("127.0.0.1"))
    with pytest.raises(ValueError):
        canonical_ip_text("127.0.0.1")
    with pytest.raises(ValueError):
        strict_object_pairs(EvilStr("ab"))
    with pytest.raises(ValueError):
        strict_object_pairs([(EvilStr("a"), 1)])
    with pytest.raises(ValueError):
        strict_object_pairs([("a", 1), ("a", 2)])
    with pytest.raises(ValueError):
        evaluate_math_expression(EvilStr("1+1"))
    with pytest.raises(ValueError):
        evaluate_math_expression("1+1", functions=EvilDict())
    with pytest.raises(ValueError):
        evaluate_math_expression("1+1", names=EvilDict())


def test_benign_preserved():
    assert canonical_ip_text(ipaddress.IPv4Address("127.0.0.1")) == "127.0.0.1"
    assert canonical_ip_text(ipaddress.IPv6Address("::ffff:7f00:1")) == "::ffff:7f00:1"
    assert strict_object_pairs([("a", 1), ("b", 2)]) == {"a": 1, "b": 2}
    assert evaluate_math_expression("1+2*3") == 7
    assert evaluate_math_expression("x+1", names={"x": 2}) == 3
