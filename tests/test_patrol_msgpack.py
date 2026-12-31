from src.common.msgpack_codec import msgpack_pack, msgpack_unpack


def test_round_trip_chinese_and_binary():
    data = {"name": "贾维斯", "n": 42, "items": [1, 2.5, True, None], "bin": b"\x00\xff"}
    packed = msgpack_pack(data)
    assert isinstance(packed, bytes) and packed
    assert msgpack_unpack(packed) == data


def test_round_trip_scalars_and_nested():
    for value in [None, True, 0, -7, 3.14, "中文", [], {}, {"a": {"b": [1, {"c": "d"}]}}]:
        assert msgpack_unpack(msgpack_pack(value)) == value


def test_fail_closed():
    assert msgpack_pack(object()) is None
    assert msgpack_pack({1: "int key"}) is None
    assert msgpack_unpack(b"not-msgpack\xff\xff") is None
    assert msgpack_unpack("not-bytes") is None
    assert msgpack_unpack(b"") is None
    packed = msgpack_pack({"a": "x" * 100})
    assert msgpack_unpack(packed, max_bytes=4) is None
