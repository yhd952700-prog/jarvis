from src.common.cbor_codec import cbor_pack, cbor_unpack


def test_round_trip():
    data = {"name": "贾维斯", "n": 42, "items": [1, 2.5, True, None], "raw": b"\x00\x01"}
    blob = cbor_pack(data)
    assert isinstance(blob, bytes)
    assert cbor_unpack(blob) == data
    assert cbor_unpack(cbor_pack("héllo")) == "héllo"


def test_strict_types_only():
    assert cbor_pack({1: "int key"}) is None
    assert cbor_pack((1, 2)) is None
    assert cbor_pack(object()) is None
    # CBOR tag payload (tag 0 datetime) must not unpack to a rich type
    assert cbor_unpack(bytes.fromhex("c074323031332d30332d32315432303a30343a30305a")) is None


def test_fail_closed():
    assert cbor_unpack(b"") is None
    assert cbor_unpack(None) is None
    assert cbor_unpack(b"\xff\xff") is None
    assert cbor_pack("x" * 100, max_bytes=10) is None
    assert cbor_unpack(cbor_pack("x" * 100), max_bytes=10) is None
