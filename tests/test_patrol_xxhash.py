from src.common.fast_hash import fast_hash64, fast_hash128


def test_known_vectors_and_chinese():
    assert fast_hash64(b"hello") == "9555e8555c62dcfd"
    assert fast_hash64("中文") == fast_hash64("中文".encode("utf-8"))
    assert fast_hash128("中文".encode("utf-8")) == "e488e3b4925a7257a29d0eeb66ee134a"
    assert len(fast_hash64(b"")) == 16
    assert len(fast_hash128(b"")) == 32


def test_seed_changes_digest_and_deterministic():
    assert fast_hash64(b"data", seed=1) == fast_hash64(b"data", seed=1)
    assert fast_hash64(b"data", seed=1) != fast_hash64(b"data", seed=2)
    assert fast_hash128(b"data", seed=7) != fast_hash128(b"data")


def test_fail_closed():
    assert fast_hash64(object()) is None
    assert fast_hash64(123) is None
    assert fast_hash128(None) is None
    assert fast_hash64(b"x", seed=-1) is None
    assert fast_hash64(b"x", seed=True) is None
    assert fast_hash128(b"x", seed="1") is None
