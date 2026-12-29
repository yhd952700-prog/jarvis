"""Input-check-b guards (2026-12-28): residual input shapes.

Probe-proven before fix: valid float tokens with long
trailing-zero / tiny mantissas (1 followed by 5000 zeros
e-5000, 1.000...0, 0e9999) refused as oversized; comma-less
arrays joined by '-' inside one greedy number token
(1e1-1e1-...) and stray ':' tokens bypassed the element
cap; a secret-shaped object key rode scan/strict/ensure
into storage; ensure_json_serializable refused exactly
64 nested containers that scan_json_shape allows;
trim_for_error(max_items=0) still returned a note item.
"""
import json

import pytest

from src.common.input_guard import (
    JsonShapeError,
    ensure_json_serializable,
    scan_json_shape,
    trim_for_error,
)
from src.common.payload_value import strict_json_ok


def test_valid_float_tokens_not_oversized():
    scan_json_shape("1" + "0" * 5000 + "e-5000")
    scan_json_shape("9" * 5000 + "e-10000")
    scan_json_shape("1.000" + "0" * 5000)
    scan_json_shape("0e9999")
    scan_json_shape("1e308")
    scan_json_shape("5e-324")
    with pytest.raises(JsonShapeError):
        scan_json_shape("1e309")
    with pytest.raises(JsonShapeError):
        scan_json_shape("9e308")
    with pytest.raises(JsonShapeError):
        scan_json_shape("9" * 5000)
    with pytest.raises(JsonShapeError):
        scan_json_shape("9" * 5000 + ".0")


def test_joined_and_stray_tokens_hit_element_cap():
    with pytest.raises(JsonShapeError):
        scan_json_shape("[" + "-".join(["1e1"] * 40000) + "]")
    with pytest.raises(JsonShapeError):
        scan_json_shape("[" + ":" * 40000 + "]")
    with pytest.raises(JsonShapeError):
        scan_json_shape("[" + " ".join([":"] * 40000) + "]")
    # Legit numbers keep passing, comma-less small arrays too.
    scan_json_shape("[-1.5e3,0,0.25,1E+2]")
    scan_json_shape('{"a":1,"b":[1,2,{"c":true}],"d":null}')


def test_secret_shaped_key_never_rides():
    with pytest.raises(JsonShapeError):
        scan_json_shape('{"sk-abcdefghijklmnopqrstuv":1}')
    with pytest.raises(JsonShapeError):
        scan_json_shape('{"=73k-abcdefghijklmnopqrstuv":1}')
    assert not strict_json_ok({"sk-abcdefghijklmnopqrstuv": 1})
    with pytest.raises(JsonShapeError):
        ensure_json_serializable({"sk-abcdefghijklmnopqrstuv": 1})
    # Ordinary keys keep passing.
    scan_json_shape('{"token_count":1,"author":"a"}')
    assert strict_json_ok({"token_count": 1, "author": "a"})


def test_depth_64_containers_agree_scan_and_ensure():
    text = "[" * 64 + "1" + "]" * 64
    scan_json_shape(text)
    ensure_json_serializable(json.loads(text))
    with pytest.raises(JsonShapeError):
        scan_json_shape("[" * 65 + "1" + "]" * 65)
    with pytest.raises(JsonShapeError):
        ensure_json_serializable(json.loads("[" * 65 + "1" + "]" * 65))


def test_trim_zero_items_returns_empty():
    assert trim_for_error([1, 2, 3], max_items=0) == []
    assert trim_for_error({"a": 1}, max_items=0) == {}
    assert trim_for_error([1, 2, 3], max_items=2)[0] == 1
