"""后端融合十批分片D：死码删除 + 重复判定收敛单权威的负测/回归。

- 三个真死模块（十查零消费）必须不存在，防止复活；
- 七组重复判定只剩一个权威实现，旧名委托/转出行为不变。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import threading

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 死码不复活
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "module,rel",
    [
        ("src.gateway.validation", "src/gateway/validation.py"),
        ("src.pipelines.parser", "src/pipelines/parser.py"),
        ("src.performance.benchmarks", "src/performance/benchmarks.py"),
    ],
)
def test_dead_modules_stay_deleted(module, rel):
    assert not (REPO / rel).exists()
    try:
        spec = importlib.util.find_spec(module)
    except ModuleNotFoundError:
        spec = None  # parent package itself deleted: module cannot exist
    assert spec is None


# ---------------------------------------------------------------------------
# loopback 唯一权威
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "host,expected",
    [
        ("127.0.0.1", True),
        ("127.0.0.2", True),
        ("localhost", True),
        ("LOCALHOST", True),
        ("::1", True),
        ("[::1]", True),
        ("0.0.0.0", False),
        ("192.168.1.1", False),
        ("example.com", False),
        ("", False),
        ("not a host", False),
    ],
)
def test_loopback_authority(host, expected):
    from src.common.loopback import is_loopback_host

    assert is_loopback_host(host) is expected


def test_loopback_delegates_are_the_authority():
    from src.common.loopback import is_loopback_host
    from src.desktop import service as desktop_service
    from src.gateway import __main__ as gateway_main
    from src.gateway import remote_access

    assert desktop_service.is_loopback_host is is_loopback_host
    assert gateway_main.is_loopback_host is is_loopback_host
    assert remote_access._is_loopback_host is is_loopback_host


# ---------------------------------------------------------------------------
# JSON 状态 load/save 唯一权威（a2a/a2b/a3m/a3s 共用）
# ---------------------------------------------------------------------------

def test_load_json_state_missing_corrupt_and_merge(tmp_path):
    from src.common.atomic_write import load_json_state

    path = tmp_path / "state.json"
    default = lambda: {"a": 1, "b": []}  # noqa: E731
    assert load_json_state(path, default) == {"a": 1, "b": []}
    path.write_text("{corrupt", encoding="utf-8")
    assert load_json_state(path, default) == {"a": 1, "b": []}
    path.write_text('["not", "dict"]', encoding="utf-8")
    assert load_json_state(path, default) == {"a": 1, "b": []}
    path.write_text(json.dumps({"a": 9, "c": 3}), encoding="utf-8")
    assert load_json_state(path, default) == {"a": 9, "b": [], "c": 3}


def test_save_json_state_roundtrip(tmp_path):
    from src.common.atomic_write import load_json_state, save_json_state

    path = tmp_path / "state.json"
    save_json_state(
        path, {"x": "中文"}, lock=threading.Lock(), description="test 状态"
    )
    assert load_json_state(path, dict) == {"x": "中文"}


@pytest.mark.parametrize("name", ["a2a", "a2b", "a3m", "a3s"])
def test_gateway_state_modules_use_authority(name, tmp_path, monkeypatch):
    import importlib

    module = importlib.import_module(f"src.gateway.{name}")
    path = tmp_path / f"{name}.json"
    monkeypatch.setattr(module, "_state_path", lambda: str(path))
    state = module.load_state()
    assert state == module._default_state()
    state["__probe__"] = 1
    module.save_state(state)
    assert module.load_state()["__probe__"] == 1


# ---------------------------------------------------------------------------
# fsync_directory 唯一权威
# ---------------------------------------------------------------------------

def test_fsync_directory_best_effort(tmp_path):
    from src.common.atomic_write import fsync_directory
    from src.security import secret_store

    fsync_directory(tmp_path)  # 不抛
    fsync_directory(tmp_path / "missing")  # 不抛（best-effort）
    assert not hasattr(secret_store, "_fsync_store_directory")


# ---------------------------------------------------------------------------
# 注册表价格唯一权威
# ---------------------------------------------------------------------------

def test_registry_price_authority_and_delegates():
    from src.ai import auto_pick, model_router
    from src.models.registry import registry_price_per_1k

    assert registry_price_per_1k(None) is None
    assert registry_price_per_1k("") is None
    assert registry_price_per_1k("no-such-model-xyz") is None
    for name in (None, "", "no-such-model-xyz"):
        assert auto_pick._registry_price(name) == registry_price_per_1k(name)
        assert model_router._registry_price(name) == registry_price_per_1k(name)


# ---------------------------------------------------------------------------
# wav 编码唯一权威
# ---------------------------------------------------------------------------

def test_wav_codec_authority_and_delegates():
    from src.voice import session, tts
    from src.voice.wav_codec import samples_to_wav_bytes

    samples = [0.0, 0.5, -0.5, 2.0, -2.0]  # 含削波
    expected = samples_to_wav_bytes(samples, 16000)
    assert expected[:4] == b"RIFF"
    assert session.samples_to_wav_bytes(samples, 16000) == expected
    assert tts._wav_bytes(samples, 16000) == expected


# ---------------------------------------------------------------------------
# 推送台账唯一权威
# ---------------------------------------------------------------------------

def test_push_ledger_authority_and_delegates(tmp_path, monkeypatch):
    from src.tasks import alert_push, approval_push
    from src.tasks.push_ledger import load_push_ledger, save_push_ledger

    path = tmp_path / "ledger.json"
    assert load_push_ledger(path) == {"entries": {}}
    path.write_text("{corrupt", encoding="utf-8")
    assert load_push_ledger(path) == {"entries": {}}
    save_push_ledger(path, {"entries": {"k": {"n": 1}}})
    assert load_push_ledger(path)["entries"]["k"] == {"n": 1}

    for module in (alert_push, approval_push):
        own = tmp_path / f"{module.__name__}.json"
        monkeypatch.setattr(module, "_ledger_path", lambda own=own: own)
        assert module._load_ledger() == {"entries": {}}
        module._save_ledger({"entries": {"a": {}}})
        assert module._load_ledger() == {"entries": {"a": {}}}


# ---------------------------------------------------------------------------
# DPAPI 判定唯一权威
# ---------------------------------------------------------------------------

def test_dpapi_delegate_matches_authority():
    from src.gateway import recovery_handoff
    from src.security.encryption import dpapi_available

    assert recovery_handoff.dpapi_available() == dpapi_available()
