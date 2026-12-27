"""Size judgement sweep (2026-12-26): bad sizes must fail closed.

Negative body limits used to become "unlimited", NaN cache caps
never evicted, a zero-entry prompt cache looped/crashed, the disk
prompt cache never enforced its cap, and a weights download wrote
unbounded bytes before checking the declared expected size.
"""
from __future__ import annotations

import math

import pytest


def test_size_authority():
    from src.common.size_value import (
        bounded_size, clamped_size, size_or_default)
    assert bounded_size(10) == 10
    assert bounded_size("10") == 10
    assert bounded_size(0) == 0
    for bad in (-1, True, None, math.nan, math.inf, -math.inf, "x", object()):
        assert bounded_size(bad) is None, bad
        assert size_or_default(bad, 7) == 7, bad
    assert bounded_size(5, low=10) is None
    assert bounded_size(50, high=10) is None
    assert clamped_size(-5, default=7, low=1, high=10) == 1
    assert clamped_size(50, default=7, low=1, high=10) == 10
    assert clamped_size(math.nan, default=7, low=1, high=10) == 7
    assert clamped_size(True, default=7, low=1, high=10) == 7


def test_body_limit_negative_is_not_unlimited():
    from src.gateway.http_limits import BodyLimitMiddleware

    async def app(scope, receive, send):
        pass

    mw = BodyLimitMiddleware(app, max_body_bytes=-1,
                             max_upload_bytes=math.inf,
                             max_backup_bytes=True)
    assert mw.max_body_bytes > 0
    assert mw.max_upload_bytes > 0
    assert mw.max_backup_bytes > 0
    # Explicit 0 stays the documented "unlimited" opt-out.
    mw0 = BodyLimitMiddleware(app, max_body_bytes=0)
    assert mw0.max_body_bytes == 0
    mw1 = BodyLimitMiddleware(app, max_body_bytes=123)
    assert mw1.max_body_bytes == 123


def test_context_store_bad_caps_clamped(tmp_path):
    from src.ai.context_compression import SpaceOriginalStore
    store = SpaceOriginalStore(base=tmp_path, max_entries=math.nan,
                               max_bytes=math.nan)
    assert store._max_entries >= 1
    assert store._max_bytes >= 1024
    store2 = SpaceOriginalStore(base=tmp_path, max_entries=0,
                                max_bytes=-5)
    assert store2._max_entries >= 1
    assert store2._max_bytes >= 1024
    token = store.put("s1", "hello")
    assert store.get("s1", token) == "hello"


def test_prompt_cache_zero_entries_and_nan_size():
    from src.model_gateway.prompt_cache import MemoryCache, SemanticCache
    cache = MemoryCache(max_entries=0, max_size_bytes=math.nan)
    cache.set("k", "v")  # used to spin forever in _evict_if_needed
    assert cache.get("k") == "v"
    sem = SemanticCache(max_entries=0)
    sem.store("hello world", "resp")  # used to StopIteration
    assert len(sem) == 1
    cache2 = MemoryCache(max_entries=-3, max_size_bytes=-1)
    cache2.set("k", "v")
    assert cache2.get("k") == "v"


def test_disk_prompt_cache_enforces_cap(tmp_path):
    from src.model_gateway.prompt_cache import PromptDiskCache
    cache = PromptDiskCache(str(tmp_path), max_size_bytes=2000)
    for i in range(10):
        cache.set(f"k{i}", "x" * 500)
    total = sum(p.stat().st_size for p in tmp_path.glob("*.cache"))
    assert total <= 2000
    # A single entry larger than the cap is not stored.
    cache.set("big", "y" * 5000)
    assert cache.get("big") is None


def test_backup_meta_bad_size(tmp_path):
    from src.backup.backup_manager import BackupMetadata
    for bad in (-5, True, math.inf, "junk", None):
        meta = BackupMetadata.from_dict(
            {"backup_id": "b1", "size_bytes": bad})
        assert meta.size_bytes == 0, bad
    meta = BackupMetadata.from_dict({"backup_id": "b1", "size_bytes": 42})
    assert meta.size_bytes == 42


def test_weights_expected_size_validated_and_stream_capped(tmp_path):
    from src.model_hub.weights import WeightsError, LocalWeightsManager

    mgr = LocalWeightsManager(root=tmp_path)
    for bad in (-1, 0, True, math.inf, "junk"):
        with pytest.raises(WeightsError):
            mgr.download("https://example.com/w.gguf", "w.gguf",
                         expected_size=bad)

    # Stream cap: declared 10 bytes, server sends far more; the
    # .part must not grow past the cap before the mismatch check.
    class Resp:
        status_code = 200
        headers = {}

        def iter_bytes(self, n):
            for _ in range(100):
                yield b"x" * 1024

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Client:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def stream(self, method, url, headers=None):
            return Resp()

    import src.common.http_client as hc
    orig = hc.httpx_client
    hc.httpx_client = lambda *a, **k: Client()
    try:
        mgr2 = LocalWeightsManager(
            root=tmp_path / "w2", validate_target=lambda url: None)
        with pytest.raises(WeightsError):
            mgr2.download("https://example.com/w.gguf", "w.gguf",
                          expected_size=10)
    finally:
        hc.httpx_client = orig
    part = tmp_path / "w2" / "w.gguf.part"
    assert not part.exists() or part.stat().st_size <= 10 + 1024


def test_terminal_cap_and_selfmod_tail_bad_size(tmp_path):
    from src.computer.terminal.local import cap_output
    out = cap_output(b"x" * 100, max_bytes=math.inf)
    assert len(out["text"]) <= 65536
    out = cap_output(b"x" * 100, max_bytes=math.nan)
    assert out["truncated"] is False or len(out["text"]) <= 65536
    from src.selfmod.sandbox import _tail
    path = tmp_path / "out.txt"
    path.write_bytes(b"y" * 300000)
    text = _tail(path, math.nan)
    assert len(text) < 300000  # NaN must not read the whole file
