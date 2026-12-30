from src.common.snappy_compress import snappy_compress, snappy_decompress


def test_round_trip_and_empty():
    data = "你好 Jarvis ".encode() * 200
    packed = snappy_compress(data)
    assert packed is not None and len(packed) < len(data)
    assert snappy_decompress(packed, max_output_size=len(data)) == data
    empty = snappy_compress(b"")
    assert empty is not None
    assert snappy_decompress(empty, max_output_size=0) == b""


def test_cap_enforced_from_header():
    data = b"a" * 5000
    packed = snappy_compress(data)
    assert packed is not None
    assert snappy_decompress(packed, max_output_size=5000) == data
    assert snappy_decompress(packed, max_output_size=4999) is None
    # truncated stream must not pass as complete
    assert snappy_decompress(packed[:3], max_output_size=5000) is None


def test_fail_closed():
    assert snappy_compress(None) is None
    assert snappy_compress("text") is None
    assert snappy_decompress(b"garbage", max_output_size=100) is None
    assert snappy_decompress(None, max_output_size=100) is None
    assert snappy_decompress(b"x", max_output_size=-1) is None
    assert snappy_decompress(b"x", max_output_size=True) is None
