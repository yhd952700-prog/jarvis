from src.common.disk_cache import DiskCacheStore


def test_roundtrip_and_fail_closed(tmp_path):
    s = DiskCacheStore(str(tmp_path / "c"))
    assert s is not None
    assert s.set("k", {"a": [1, "x", True, None]}) is True
    assert s.get("k") == {"a": [1, "x", True, None]}
    assert s.get("missing") is None
    assert s.set("bad", object()) is False
    assert s.set("nan", float("nan")) is False
    assert s.set("", 1) is False
    assert s.set("k2", 1, expire_seconds=-1) is False
    assert s.set("k2", 1, expire_seconds=True) is False
    assert s.delete("k") is True
    assert s.get("k") is None
    s.close()

def test_garbage_directory():
    assert DiskCacheStore("") is None
    assert DiskCacheStore(123) is None
