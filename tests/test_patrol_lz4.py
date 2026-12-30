from src.common.lz4_compress import lz4_compress, lz4_decompress


def test_round_trip_and_empty():
    data = "你好 Jarvis ".encode() * 200
    packed = lz4_compress(data)
    assert packed is not None and len(packed) < len(data)
    assert lz4_decompress(packed, max_output_size=len(data)) == data
    empty = lz4_compress(b"")
    assert empty is not None
    assert lz4_decompress(empty, max_output_size=0) == b""


def test_levels_and_cap():
    data = b"a" * 5000
    for level in (0, 3, 12):
        packed = lz4_compress(data, level=level)
        assert packed is not None
        assert lz4_decompress(packed, max_output_size=5000) == data
    packed = lz4_compress(data)
    assert lz4_decompress(packed, max_output_size=4999) is None


def test_fail_closed():
    assert lz4_compress(None) is None
    assert lz4_compress("text") is None
    assert lz4_compress(b"x", level=99) is None
    assert lz4_compress(b"x", level=-1) is None
    assert lz4_decompress(b"garbage", max_output_size=100) is None
    assert lz4_decompress(None, max_output_size=100) is None
    assert lz4_decompress(b"x", max_output_size=-1) is None
