from src.common.zstd_compress import zstd_compress, zstd_decompress


def test_round_trip_chinese():
    data = ("贾维斯真跑 " * 100).encode()
    comp = zstd_compress(data)
    assert comp is not None and len(comp) < len(data)
    assert zstd_decompress(comp, max_output_size=len(data)) == data


def test_empty_and_small():
    assert zstd_decompress(zstd_compress(b""), max_output_size=0) == b""
    assert zstd_decompress(zstd_compress(b"hi"), max_output_size=2) == b"hi"


def test_fail_closed():
    assert zstd_compress("not-bytes") is None
    assert zstd_compress(b"x", level=999) is None
    assert zstd_decompress(b"not-zstd", max_output_size=10) is None
    assert zstd_decompress(zstd_compress(b"hello world"), max_output_size=2) is None
