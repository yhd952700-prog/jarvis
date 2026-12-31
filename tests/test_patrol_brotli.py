from src.common.brotli_compress import brotli_compress, brotli_decompress


def test_round_trip_and_empty():
    data = "你好 Jarvis ".encode() * 200
    packed = brotli_compress(data)
    assert packed is not None and len(packed) < len(data)
    assert brotli_decompress(packed, max_output_size=len(data)) == data
    empty = brotli_compress(b"")
    assert empty is not None
    assert brotli_decompress(empty, max_output_size=0) == b""


def test_quality_and_cap():
    data = b"a" * 5000
    for quality in (0, 5, 11):
        packed = brotli_compress(data, quality=quality)
        assert packed is not None
        assert brotli_decompress(packed, max_output_size=5000) == data
    packed = brotli_compress(data)
    assert brotli_decompress(packed, max_output_size=4999) is None
    # truncated stream must not pass as complete
    assert brotli_decompress(packed[:3], max_output_size=5000) is None


def test_fail_closed():
    assert brotli_compress(None) is None
    assert brotli_compress("text") is None
    assert brotli_compress(b"x", quality=99) is None
    assert brotli_compress(b"x", quality=-1) is None
    assert brotli_compress(b"x", quality=True) is None
    assert brotli_decompress(b"garbage", max_output_size=100) is None
    assert brotli_decompress(None, max_output_size=100) is None
    assert brotli_decompress(b"x", max_output_size=-1) is None
