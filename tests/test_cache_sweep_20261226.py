"""Cache invalidation sweep 2026-12-26: stale/negative/mutable caches."""
from __future__ import annotations

import json
import os
from pathlib import Path


def _same_mtime(path: Path, ref: Path) -> None:
    st = ref.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def test_reloadable_cache_slow_loader_does_not_overwrite_set():
    from src.common.singleton import ReloadableCache

    cache = ReloadableCache()
    calls = []

    def loader():
        calls.append(1)
        if len(calls) == 1:
            # A newer write lands while the first load is in flight.
            cache.set("new", key="k")
            return "old"
        return "fresh"

    cache.get("k", loader)
    assert cache.get("k", loader) in ("new", "fresh")
    assert cache.get("k", loader) != "old"


def test_reloadable_cache_slow_loader_does_not_undo_reload():
    from src.common.singleton import ReloadableCache

    cache = ReloadableCache()
    calls = []

    def loader():
        calls.append(1)
        if len(calls) == 1:
            cache.reload()
            return "old"
        return "fresh"

    cache.get("k", loader)
    assert cache.get("k", loader) == "fresh"


def test_relay_secret_cache_keyed_by_path_and_size(tmp_path, monkeypatch):
    import secrets as _secrets

    from src.gateway import device_sessions as ds

    # Strong generated shapes (token_urlsafe, distinct sizes):
    # placeholder-shaped fixtures are rightly rotated by the
    # relay-secret authority and never served back.
    secret_a = _secrets.token_urlsafe(32)
    secret_b = _secrets.token_urlsafe(40)
    rotated = _secrets.token_urlsafe(48)
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    for d, secret in ((dir_a, secret_a), (dir_b, secret_b)):
        (d / "mobile_access").mkdir(parents=True)
        (d / "mobile_access" / "relay.secret").write_text(secret)
    _same_mtime(dir_b / "mobile_access" / "relay.secret",
                dir_a / "mobile_access" / "relay.secret")
    monkeypatch.setattr(ds, "_secret_cache", None)
    monkeypatch.setattr(ds, "_secret_mtime", 0.0)
    monkeypatch.setattr(ds, "_secret_stamp", None, raising=False)
    monkeypatch.setattr(ds, "_data_dir", lambda: dir_a)
    assert ds.load_relay_secret() == secret_a
    # Same mtime, different data dir + size: must not serve dir A's secret.
    monkeypatch.setattr(ds, "_data_dir", lambda: dir_b)
    assert ds.load_relay_secret() == secret_b
    # Rotation in place, mtime preserved, size changed.
    target = dir_b / "mobile_access" / "relay.secret"
    ref = dir_a / "mobile_access" / "relay.secret"
    target.write_text(rotated)
    _same_mtime(target, ref)
    assert ds.load_relay_secret() == rotated


def test_roster_registry_stamp_and_mutation_isolation(tmp_path, monkeypatch):
    from src.ai import roster_payload as rp

    registry = tmp_path / "capability-registry.yaml"
    registry.write_text(
        "capability-registry:\n  version: 1\n  capabilities: []\n"
        "  capability-layers: []\n")
    monkeypatch.setattr(rp, "REGISTRY_PATH", registry)
    monkeypatch.setattr(rp, "_cache", None)
    monkeypatch.setattr(
        rp, "_roster_call",
        lambda method, facts: {"kernels": [], "layers": [],
                               "domains": [], "bands": []})
    first = rp.load_registry()
    assert first["version"] == 1
    first["kernels"].append({"id": "poison"})
    second = rp.load_registry()
    assert second["kernels"] == []
    # Same mtime, different size/content must reload.
    ref = tmp_path / "ref"
    ref.write_text("x")
    _same_mtime(registry, ref)
    rp.load_registry()
    registry.write_text(
        "capability-registry:\n  version: 22\n  total_capabilities: 0\n"
        "  capabilities: []\n  capability-layers: []\n")
    _same_mtime(registry, ref)
    assert rp.load_registry()["version"] == 22


def test_org_builtin_cache_recovers_and_isolates_mutation(tmp_path, monkeypatch):
    from src.gateway import org_templates as ot

    builtin_dir = tmp_path / "builtin"
    monkeypatch.setattr(ot, "BUILTIN_DIR", str(builtin_dir))
    monkeypatch.setattr(ot, "_builtin_cache", None)
    monkeypatch.setattr(ot, "_builtin_stamp", None, raising=False)
    monkeypatch.setattr(ot, "_validate_payload", lambda payload: payload)
    assert ot._load_builtins() == []
    builtin_dir.mkdir()
    payload = {"template": {"key": "builtin.x", "name": "X",
                            "industry": "i", "description": "d",
                            "version": 1, "sort": 1, "root": {}}}
    (builtin_dir / "x.json").write_text(json.dumps(payload))
    loaded = ot._load_builtins()
    assert [e["template_id"] for e in loaded] == ["builtin.x"]
    loaded[0]["name"] = "poison"
    loaded.append({"template_id": "poison"})
    again = ot._load_builtins()
    assert [e["template_id"] for e in again] == ["builtin.x"]
    assert again[0]["name"] == "X"


def test_pricing_adapter_reloads_when_file_changes(
        monkeypatch, allow_repo_deletion):
    from src.ai import external_requests as er

    skills = Path(__file__).resolve().parents[1] / "skills"
    adapter = skills / "cache_sweep_test_adapter.py"
    ref = skills / "cache_sweep_test_ref.txt"
    monkeypatch.setattr(er, "_ADAPTER_CACHE", {})
    # 适配器只允许 skills/ 路径：本用例自创文件，登记后清理删除。
    allow_repo_deletion.register(
        adapter, reason="cache sweep 自创定价适配器探针")
    allow_repo_deletion.register(
        ref, reason="cache sweep 自创 mtime 参考文件")
    try:
        ref.write_text("x")
        adapter.write_text("def price_line(*a, **k):\n    return 1\n")
        _same_mtime(adapter, ref)
        assert er._load_adapter(str(adapter)).price_line() == 1
        adapter.write_text(
            "def price_line(*a, **k):\n    return 22222  # edited\n")
        _same_mtime(adapter, ref)
        assert er._load_adapter(str(adapter)).price_line() == 22222
    finally:
        adapter.unlink(missing_ok=True)
        ref.unlink(missing_ok=True)


def test_chain_key_negative_cache_rereads_repaired_file(tmp_path, monkeypatch):
    from src.kernels.audit import chain_key

    key_file = tmp_path / "audit_chain.key"
    key_file.write_bytes(b"garbage-not-a-key-at-all........extra")
    monkeypatch.setenv("JARVIS_AUDIT_CHAIN_KEY_FILE", str(key_file))
    monkeypatch.delenv("JARVIS_AUDIT_CHAIN_KEY", raising=False)
    chain_key.reset_cache()
    try:
        assert chain_key.get_key(create=False) is None
        key_file.write_bytes(b"k" * 32)
        assert chain_key.get_key(create=False) == b"k" * 32
    finally:
        chain_key.reset_cache()


def test_ollama_installed_cache_expires(monkeypatch):
    from src.ai import sensitive_routing as sr

    monkeypatch.setattr(sr, "_ollama_installed_cached", False)
    monkeypatch.setattr(sr, "_ollama_installed_at", 0.0, raising=False)
    monkeypatch.setattr(sr.shutil, "which", lambda name: "/usr/bin/ollama")
    assert sr._ollama_installed() is True
