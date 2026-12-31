"""Cache invalidation sweep 2 (2026-12-26): registered residuals from sweep 1.

fallback unbounded / readiness wiring-blind + late write / employee_store
permanent negative / scanner capability rows permanent / integrations
adapter caches without TTL.
"""
from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path
from types import SimpleNamespace

import pytest


# --- 1. fallback cache bounded + expired pruned + key includes module ---

def test_fallback_cache_bounded_and_prunes_expired():
    from src.resilience.fallback import FallbackHandler

    handler = FallbackHandler(use_cache=True, cache_ttl=60.0,
                              cache_max_entries=3)

    def fn(x):
        return x * 2

    for i in range(10):
        assert handler.call(fn, i).value == i * 2
    assert len(handler._cache) <= 3
    # Expired entries for never-re-read keys must not linger forever:
    # age everything past TTL, then one fresh call prunes them.
    for key in list(handler._cache):
        value, _ts = handler._cache[key]
        handler._cache[key] = (value, time.monotonic() - 3600)
    handler.call(fn, 999)
    assert len(handler._cache) == 1


def test_fallback_cache_key_distinguishes_module():
    from src.resilience.fallback import FallbackHandler

    handler = FallbackHandler(use_cache=True, cache_ttl=60.0)

    def make(module, result):
        def fn(x):
            return result
        fn.__module__ = module
        fn.__qualname__ = "same_name"
        return fn

    assert handler.call(make("mod_a", "A"), 1).value == "A"
    # Primary of mod_b fails -> cached lookup must not serve mod_a's value.

    def failing(x):
        raise RuntimeError("boom")
    failing.__module__ = "mod_b"
    failing.__qualname__ = "same_name"
    result = handler.call(failing, 1)
    assert result.value != "A"
    assert result.source == "default"


# --- 2. readiness cache keyed by wiring, slow probe cannot overwrite ---

def _fake_request(host):
    state = SimpleNamespace(
        local_scheduler_host=host,
        scheduler_host_thread=None,
        scheduler_start_deadline=None,
        scheduler_start_timeout_s=None,
        kernel_lifecycle_report=None,
    )
    return SimpleNamespace(app=SimpleNamespace(state=state))


def test_readiness_cache_not_shared_across_wiring(monkeypatch):
    from src.gateway import system_health as sh

    monkeypatch.setattr(sh, "_readiness_cache",
                        {"at": 0.0, "status": "degraded"})

    async def fake_probe(fn):
        return fn(), 200

    def fake_payload(_name, **kwargs):
        ready = bool(kwargs.get("scheduler_wired")
                     and kwargs.get("scheduler_host") is not None)
        return {"status": "ready" if ready else "degraded"}

    monkeypatch.setattr(sh, "_readiness_payload_sync", fake_payload)
    monkeypatch.setattr(sh, "_run_probe", fake_probe)

    # Unwired first: degraded gets cached...
    assert asyncio.run(sh._readiness_overall(None)) == "degraded"
    # ...but a wired app within the TTL must not inherit it.
    wired = _fake_request(host=object())
    assert asyncio.run(sh._readiness_overall(wired)) == "ok"
    # And the wired result must not leak back to unwired either.
    assert asyncio.run(sh._readiness_overall(None)) == "degraded"


def test_readiness_slow_probe_does_not_overwrite_newer(monkeypatch):
    from src.gateway import system_health as sh

    monkeypatch.setattr(sh, "_readiness_cache",
                        {"at": 0.0, "status": "degraded"})
    monkeypatch.setattr(
        sh, "_readiness_payload_sync",
        lambda _name, **kw: {"status": "ready"})
    calls = {"n": 0}
    entered = asyncio.Event()
    release = asyncio.Event()

    async def fake_probe(fn):
        calls["n"] += 1
        if calls["n"] == 1:
            entered.set()
            await release.wait()
            return {"status": "degraded"}, 503
        return {"status": "ready"}, 200

    monkeypatch.setattr(sh, "_run_probe", fake_probe)
    wired = _fake_request(host=object())

    async def scenario():
        slow = asyncio.create_task(sh._readiness_overall(wired))
        await entered.wait()
        fast = await sh._readiness_overall(wired)
        assert fast == "ok"
        release.set()
        await slow
        # Slow stale probe finished last; cache must keep the newer ok.
        return await sh._readiness_overall(wired)

    assert asyncio.run(scenario()) == "ok"


# --- 3. employee_store import failure retries after cooldown ---

def test_employee_store_negative_cache_expires(monkeypatch):
    from src.ai import roster_payload as rp

    monkeypatch.setattr(rp, "_employee_store_class", None)
    monkeypatch.setattr(rp, "_employee_store_failed", True)
    # Failure long ago: must retry the import instead of failing forever.
    monkeypatch.setattr(rp, "_employee_store_failed_at",
                        time.monotonic() - 100000, raising=False)
    cls = rp._employee_store()
    assert cls is not None
    assert cls.__name__ == "EmployeeStore"


def test_employee_store_negative_cache_within_cooldown(monkeypatch):
    from src.ai import roster_payload as rp

    monkeypatch.setattr(rp, "_employee_store_class", None)
    monkeypatch.setattr(rp, "_employee_store_failed", True)
    monkeypatch.setattr(rp, "_employee_store_failed_at",
                        time.monotonic(), raising=False)
    with pytest.raises(ImportError):
        rp._employee_store()


# --- 4. scanner capability rows reload on file change ---

def test_scanner_capability_rows_reload_on_change(tmp_path, monkeypatch):
    from src.intel import scanner as scanner_mod

    docs = tmp_path / "docs"
    docs.mkdir()
    map_file = docs / "capability-map.md"
    map_file.write_text("v1")
    monkeypatch.setattr(
        scanner_mod, "load_capability_map",
        lambda path: [Path(path).read_text(encoding="utf-8")])
    client = SimpleNamespace(budget=None)
    scanner = scanner_mod.IntelScanner(
        store=object(), client=client, repo_root=tmp_path,
        osv_client=object())
    assert scanner._load_capability_rows() == ["v1"]
    map_file.write_text("v2-longer-content")
    assert scanner._load_capability_rows() == ["v2-longer-content"]


# --- 5. integrations adapter caches: TTL + bounded sole authority ---

def test_bounded_ttl_dict_expiry_and_cap():
    from src.common.ttl_cache import BoundedTtlDict

    now = [1000.0]
    cache = BoundedTtlDict(ttl_seconds=60.0, max_entries=3,
                           clock=lambda: now[0])
    cache["a"] = 1
    assert cache["a"] == 1
    assert "a" in cache
    now[0] += 61
    assert "a" not in cache
    assert cache.get("a") is None
    assert len(cache) == 0
    for i in range(10):
        cache[f"k{i}"] = i
    assert len(cache) == 3
    assert "k9" in cache and "k0" not in cache
    # Re-setting an existing key refreshes its TTL.
    now[0] += 30
    cache["k9"] = 99
    now[0] += 45
    assert cache["k9"] == 99
    del cache["k9"]
    assert "k9" not in cache


def test_adapter_caches_use_bounded_ttl_dict():
    from src.common.ttl_cache import BoundedTtlDict
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.base_adapter import IntegrationConfig

    adapter = AirtableAdapter(IntegrationConfig(name="airtable",
                                                base_url=""))
    assert isinstance(adapter._cached_bases, BoundedTtlDict)
    assert isinstance(adapter._cached_tables, BoundedTtlDict)
    adapter._cached_bases["b1"] = object()
    adapter.disconnect()
    # Disconnect reset must not revert to a plain unbounded dict.
    assert isinstance(adapter._cached_bases, BoundedTtlDict)
    assert len(adapter._cached_bases) == 0


def test_no_plain_dict_adapter_caches_remain():
    root = Path(__file__).resolve().parents[1] / "src" / "integrations"
    offenders = []
    for path in sorted(root.glob("*_adapter.py")):
        text = path.read_text(encoding="utf-8")
        if re.search(r"_cached_\w+\s*:\s*Dict\[[^\]]*\]\s*=\s*\{\}", text):
            offenders.append(f"{path.name}: plain-dict cache init")
        if re.search(r'"_cached_\w+"\s*:\s*dict\b', text):
            offenders.append(f"{path.name}: plain-dict disconnect reset")
    assert offenders == []


def test_meta_vault_cache_ttl_and_copy_isolation(monkeypatch):
    import src.integrations.meta_social_adapter as meta
    from src.integrations.base_adapter import IntegrationConfig

    adapter = meta.MetaSocialAdapter(
        IntegrationConfig(name="meta_social", base_url="",
                          extra={"use_decision_approval": False}))
    reads = {"n": 0}

    class FakeVaultClient:
        @staticmethod
        def get_instance():
            return FakeVaultClient()

        def read_secret(self, path):
            reads["n"] += 1
            return {"access_token": f"tok-{reads['n']}"}

    import src.integrations.vault.client as vault_client
    monkeypatch.setattr(vault_client, "VaultClient", FakeVaultClient)

    first = adapter._vault_secret()
    assert first == {"access_token": "tok-1"}
    first["access_token"] = "poisoned"
    # Within TTL: cached, and caller mutation must not poison it.
    assert adapter._vault_secret() == {"access_token": "tok-1"}
    assert reads["n"] == 1
    # Past TTL: vault rotation visible without restart/disconnect.
    adapter._vault_cache_at = time.monotonic() - 100000
    assert adapter._vault_secret() == {"access_token": "tok-2"}
    adapter.disconnect()
    assert adapter._vault_cache is None
