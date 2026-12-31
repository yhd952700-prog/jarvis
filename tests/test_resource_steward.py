"""S3-1 本机资源让路：resource_steward + 自动备份接线测试。"""

from __future__ import annotations

import os
import shutil
import time

import pytest

from src.ai import resource_steward as steward
from src.backup import auto_backup


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    # 判定唯一权威在 TS 核（第四十一批 A）：注入 one-shot 测试传输。
    import src.dual_engine.resource_steward as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


@pytest.fixture(autouse=True)
def _fresh_steward(monkeypatch):
    steward._reset_for_tests()
    # 关掉采样缓存，让每次 pressure() 都是一次新采样（迟滞按采样计数）。
    monkeypatch.setattr(steward, "CACHE_TTL_SEC", 0.0)
    yield
    steward._reset_for_tests()


def _mock_sample(monkeypatch, cpu, mem, source="mock"):
    monkeypatch.setattr(
        steward, "_sample_system", lambda: (float(cpu), float(mem), source)
    )


# --- 采样与三级判定 -----------------------------------------------------------

def test_pressure_fields_and_normal_level(monkeypatch):
    _mock_sample(monkeypatch, 10, 20)
    info = steward.pressure()
    assert info["level"] == "normal"
    assert info["cpu_pct"] == 10.0
    assert info["mem_pct"] == 20.0
    assert info["owner_active"] is False
    assert info["reason"]


@pytest.mark.parametrize(
    "cpu,mem,expected",
    [
        (10, 20, "normal"),
        (70, 20, "busy"),       # CPU_BUSY_PCT（TS 核阈值）
        (10, 80, "busy"),       # MEM_BUSY_PCT
        (90, 20, "strained"),   # CPU_STRAINED_PCT
        (10, 92, "strained"),   # MEM_STRAINED_PCT
        (69, 79, "normal"),
    ],
)
def test_raw_level_thresholds(monkeypatch, cpu, mem, expected):
    # 原始等级经 pressure() 两次采样确认（迟滞）后读 level。
    _mock_sample(monkeypatch, cpu, mem)
    steward.pressure()
    assert steward.pressure()["level"] == expected


def test_owner_active_raises_level_one_notch(monkeypatch):
    # 机主活跃 + 中等占用 -> 上调一级；机主不在场则不上调。
    _mock_sample(monkeypatch, 50, 20)
    steward.pressure()
    assert steward.pressure()["level"] == "normal"
    steward._reset_for_tests()
    steward.note_owner_activity()
    steward.pressure()
    assert steward.pressure()["level"] == "busy"
    steward._reset_for_tests()
    _mock_sample(monkeypatch, 75, 20)
    steward.note_owner_activity()
    steward.pressure()
    assert steward.pressure()["level"] == "strained"


def test_hysteresis_requires_consecutive_samples(monkeypatch):
    _mock_sample(monkeypatch, 95, 20)
    assert steward.pressure()["level"] == "normal"  # 第 1 次：迟滞未确认
    assert steward.pressure()["level"] == "strained"  # 第 2 次：确认升级
    _mock_sample(monkeypatch, 5, 20)
    assert steward.pressure()["level"] == "strained"  # 降级同样要连续采样
    assert steward.pressure()["level"] == "normal"


def test_sampling_failure_falls_back_to_normal(monkeypatch):
    def _boom():
        raise RuntimeError("no sampler")

    monkeypatch.setattr(steward, "_sample_system", _boom)
    info = steward.pressure()  # 不许抛异常
    assert info["level"] == "normal"
    assert info["cpu_pct"] is None
    assert info["mem_pct"] is None
    assert "unavailable" in info["reason"]


def test_sampler_returns_plausible_values():
    cpu, mem, source = steward._sample_system()
    assert source == "psutil"
    assert 0.0 <= cpu <= 100.0
    assert 0.0 <= mem <= 100.0


def test_cache_reuses_sample_within_ttl(monkeypatch):
    monkeypatch.setattr(steward, "CACHE_TTL_SEC", 60.0)
    calls = {"n": 0}

    def _counting():
        calls["n"] += 1
        return (10.0, 20.0, "mock")

    monkeypatch.setattr(steward, "_sample_system", _counting)
    steward.pressure()
    steward.pressure()
    assert calls["n"] == 1


# --- 机主活跃（近似判定） -------------------------------------------------------

def test_note_owner_activity_marks_active(monkeypatch):
    _mock_sample(monkeypatch, 10, 20)
    assert steward.pressure()["owner_active"] is False
    steward.note_owner_activity()
    info = steward.pressure()
    assert info["owner_active"] is True


def test_activity_file_mtime_marks_active(tmp_path, monkeypatch):
    _mock_sample(monkeypatch, 10, 20)
    marker = tmp_path / "owner-activity"
    marker.touch()
    steward.set_activity_file(marker)
    assert steward.pressure()["owner_active"] is True
    old = time.time() - 3600
    os.utime(marker, (old, old))
    assert steward.pressure()["owner_active"] is False


# --- throttle_decision 映射 -----------------------------------------------------

@pytest.mark.parametrize(
    "level,owner,weight,expected",
    [
        ("normal", False, "light", "run"),
        ("normal", False, "normal", "run"),
        ("normal", False, "heavy", "run"),
        ("normal", True, "heavy", "slow"),
        ("busy", False, "normal", "slow"),
        ("busy", False, "heavy", "slow"),
        ("busy", True, "heavy", "defer"),
        ("busy", True, "light", "run"),
        ("strained", False, "normal", "defer"),
        ("strained", False, "heavy", "defer"),
        ("strained", True, "light", "run"),
    ],
)
def test_throttle_decision_mapping(monkeypatch, level, owner, weight, expected):
    monkeypatch.setattr(
        steward,
        "pressure",
        lambda: {
            "level": level,
            "cpu_pct": 0.0,
            "mem_pct": 0.0,
            "owner_active": owner,
            "reason": "mock",
        },
    )
    assert steward.throttle_decision(weight) == expected


def test_throttle_decision_numeric_weights(monkeypatch):
    monkeypatch.setattr(
        steward,
        "pressure",
        lambda: {
            "level": "strained",
            "cpu_pct": 99.0,
            "mem_pct": 99.0,
            "owner_active": False,
            "reason": "mock",
        },
    )
    assert steward.throttle_decision(1) == "run"  # light
    assert steward.throttle_decision(3) == "defer"  # heavy


# --- 自动备份接线 ---------------------------------------------------------------

def test_backup_deferred_under_pressure(tmp_path, monkeypatch):
    monkeypatch.setattr(auto_backup, "_resource_throttle_decision", lambda: "defer")
    with pytest.raises(auto_backup.AutoBackupDeferred):
        auto_backup.run_daily_auto_backup(tmp_path)
    # 推迟发生在写任何东西之前：密钥与归档都不许生成。
    assert not (tmp_path / auto_backup.BACKUP_KEY_FILENAME).exists()
    assert not (tmp_path / "backups").exists()


class _FakeMeta:
    backup_id = "fake-1"
    size_human = "1 KB"
    file_path = "fake"


class _FakeManager:
    last_kwargs = None

    def __init__(self, **kwargs):
        type(self).last_kwargs = kwargs

    def create_backup(self, description=""):
        return _FakeMeta()


@pytest.mark.parametrize(
    "decision,expected_level", [("run", 6), ("slow", 1)]
)
def test_backup_slow_lowers_compression(tmp_path, monkeypatch, decision, expected_level):
    monkeypatch.setattr(
        auto_backup, "_resource_throttle_decision", lambda: decision
    )
    monkeypatch.setattr(auto_backup, "BackupManager", _FakeManager)
    monkeypatch.setattr(
        auto_backup, "_load_or_create_backup_key", lambda d: b"x" * 32
    )
    meta = auto_backup.run_daily_auto_backup(tmp_path)
    assert meta.backup_id == "fake-1"
    assert _FakeManager.last_kwargs["compression_level"] == expected_level


def test_backup_opt_out_skips_steward(tmp_path, monkeypatch):
    def _boom():
        raise AssertionError("steward must not be consulted")

    monkeypatch.setattr(auto_backup, "_resource_throttle_decision", _boom)
    monkeypatch.setattr(auto_backup, "BackupManager", _FakeManager)
    monkeypatch.setattr(
        auto_backup, "_load_or_create_backup_key", lambda d: b"x" * 32
    )
    meta = auto_backup.run_daily_auto_backup(
        tmp_path, respect_resource_pressure=False
    )
    assert meta.backup_id == "fake-1"


def test_steward_failure_means_run(monkeypatch):
    import src.ai.resource_steward as real_steward

    def _boom(weight):
        raise RuntimeError("steward down")

    monkeypatch.setattr(real_steward, "throttle_decision", _boom)
    assert auto_backup._resource_throttle_decision() == "run"
