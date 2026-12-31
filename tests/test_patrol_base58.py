from src.common.base58_codec import (
    base58_decode,
    base58_decode_check,
    base58_encode,
    base58_encode_check,
)


def test_encode_decode_round_trip():
    assert base58_encode(b"hello world") == "StV1DL6CwTryKyV"
    assert base58_decode("StV1DL6CwTryKyV") == b"hello world"
    assert base58_encode(b"\x00\x00abc") == "11ZiCa"
    assert base58_decode("11ZiCa") == b"\x00\x00abc"


def test_check_round_trip():
    assert base58_encode_check(b"hello") == "2L5B5yqsVG8Vt"
    assert base58_decode_check("2L5B5yqsVG8Vt") == b"hello"
    assert base58_decode_check("2L5B5yqsVG8Vu") is None


def test_fail_closed():
    assert base58_encode("hello") is None
    assert base58_encode(b"") is None
    assert base58_decode("") is None
    assert base58_decode(None) is None
    assert base58_decode("0OIl") is None
    assert base58_decode("StV1 DL6") is None
    assert base58_encode_check(None) is None
    assert base58_decode_check("") is None
