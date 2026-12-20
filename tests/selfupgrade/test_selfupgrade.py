"""自升级模块单元测试。

覆盖：目录硬边界、版本行规范化、盖章版本断言派生、清单校验/篡改检测、
哈希链、连续失败锁死与解锁、策略拒绝清单。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from src.selfupgrade import install, paths
from src.selfupgrade.manifest import (
    canonical_json,
    normalize_content,
    relaxed_version_test,
    sha256_bytes,
    verify_manifest,
)
from src.selfupgrade import gates as upgrade_gates
from src.selfupgrade.policy import PolicyError, load_policy
from src.selfupgrade.state import StateStore


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _make_lock(root: Path, *, isc_content: bytes | None = None) -> Path:
    lock = root / "release-lock"
    isc = isc_content or b'#define AppVersion "@VERSION@"\nDefaultDirName={code:GetDefaultDir}\n'
    _write(lock / "installer" / "jarvis.iss", isc)
    spec = {
        "schema": "jarvis.release-lock.files/1",
        "files": [
            {
                "target": "installer/jarvis.iss",
                "source": "installer/jarvis.iss",
                "mode": "normalized",
            }
        ],
    }
    _write(lock / "FILES.json", json.dumps(spec, ensure_ascii=False).encode("utf-8"))

    normalized = normalize_content("installer/jarvis.iss", "normalized", isc)
    manifest = {
        "schema": "jarvis.release-lock/1",
        "seq": 1,
        "source_commit": "0" * 40,
        "stamped_at": "2026-11-11T00:00:00+00:00",
        "git_author": "test",
        "entries": [
            {
                "target": "installer/jarvis.iss",
                "source": "installer/jarvis.iss",
                "mode": "normalized",
                "sha256": sha256_bytes(normalized),
                "size": len(normalized),
            }
        ],
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    _write(lock / "MANIFEST.json", manifest_bytes)
    _write(
        lock / "CURRENT",
        json.dumps({"seq": 1, "manifest_sha256": sha256_bytes(manifest_bytes)}).encode("utf-8"),
    )
    body = {"seq": 1, "prev": "", "manifest_sha256": sha256_bytes(manifest_bytes)}
    body["line_sha256"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    _write(lock / "STAMP-LOG.jsonl", (canonical_json(body) + "\n").encode("utf-8"))
    return lock


@pytest.mark.skipif(os.name != "nt", reason="安装目标白名单是 Windows 安装布局（D:\\ 盘符），非 Windows 上无意义")
def test_install_target_guard_accepts_test_and_rejects_live():
    install, data = paths.assert_safe_test_target(r"D:\JarvisTest", r"D:\JarvisTestData")
    assert install.name == "JarvisTest"
    assert data.name == "JarvisTestData"

    with pytest.raises(paths.UnsafeTargetError):
        paths.assert_safe_test_target(r"D:\Jarvis", r"D:\JarvisTestData")
    with pytest.raises(paths.UnsafeTargetError):
        paths.assert_safe_test_target(r"D:\JarvisTest", r"D:\JarvisData")
    with pytest.raises(paths.UnsafeTargetError):
        paths.assert_safe_test_target(r"D:\JarvisTest\..\Jarvis", r"D:\JarvisTestData")
    with pytest.raises(paths.UnsafeTargetError):
        paths.assert_safe_test_target(r"D:\Temp\Elsewhere", r"D:\JarvisTestData")


def test_normalize_version_line_only():
    raw = b'#define AppVersion "0.2.2"\r\nOther=1\r\n'
    out = normalize_content("installer/jarvis.iss", "normalized", raw)
    assert b'"@VERSION@"' in out
    assert b"Other=1" in out
    assert normalize_content("src/version.py", "exact", raw) == raw


def test_relaxed_version_test_removes_literal_and_adds_frontend_assertion():
    source = 'def test_app_version():\n    assert APP_VERSION == "0.2.2"\n'
    out = relaxed_version_test(source)
    assert 'assert APP_VERSION == "0.2.2"' not in out
    assert "test_frontend_package_version_matches" in out
    assert 'frontend" / "package.json' in out
    assert '"console-src" / "package.json"' not in out


def test_frontend_gate_missing_frontend_fails_explicitly(tmp_path: Path):
    """frontend 缺失必须明确 FAIL，绝不静默跳过或误报找不到 npm。"""
    results = upgrade_gates.run_gates(tmp_path, only=["前端类型检查"])
    assert len(results) == 1
    assert results[0].status == "fail"
    assert results[0].exit_code == 1
    assert "frontend/" in results[0].output_tail


def test_frontend_gate_specs_point_at_frontend(tmp_path: Path, monkeypatch):
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(upgrade_gates, "resolve_npm", lambda: "npm")
    specs = [s for s in upgrade_gates.build_gate_specs(tmp_path) if s.name.startswith("前端")]
    assert [s.name for s in specs] == ["前端类型检查", "前端构建"]
    assert all(s.cwd == frontend for s in specs)
    assert specs[0].argv[:3] == ["npm", "run", "typecheck"]
    assert specs[1].argv[:3] == ["npm", "run", "build:islands"]


def test_frontend_gate_missing_npm_is_not_verified(tmp_path: Path, monkeypatch):
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(upgrade_gates, "resolve_npm", lambda: None)
    results = upgrade_gates.run_gates(tmp_path, only=["前端类型检查"])
    assert len(results) == 1
    assert results[0].status == "not_verified"
    assert "npm" in results[0].output_tail


def test_verify_manifest_pass(tmp_path: Path):
    lock = _make_lock(tmp_path)
    result = verify_manifest(tmp_path, lock)
    assert result.ok is True
    assert result.exit_code == 0
    assert result.seq == 1


def test_verify_manifest_reports_expected_actual_and_lines(tmp_path: Path):
    lock = _make_lock(tmp_path)
    tampered = b'#define AppVersion "@VERSION@"\nDefaultDirName=C:\\Users\\Public\\Jarvis\n'
    _write(lock / "installer" / "jarvis.iss", tampered)

    result = verify_manifest(tmp_path, lock)
    assert result.ok is False
    assert result.exit_code == 1
    assert len(result.failures) == 1
    failure = result.failures[0]
    assert failure.target == "installer/jarvis.iss"
    assert failure.expected_sha256 != failure.actual_sha256
    assert failure.diff_unavailable is True  # 测试仓库没有对应提交


def test_verify_manifest_detects_log_edit(tmp_path: Path):
    lock = _make_lock(tmp_path)
    log = lock / "STAMP-LOG.jsonl"
    log.write_text(log.read_text(encoding="utf-8").replace('"seq":1', '"seq":2'), encoding="utf-8")
    result = verify_manifest(tmp_path, lock)
    assert result.ok is False
    assert any("STAMP-LOG" in p for p in result.problems)


def test_verify_manifest_detects_manifest_edit(tmp_path: Path):
    lock = _make_lock(tmp_path)
    current = json.loads((lock / "CURRENT").read_text(encoding="utf-8"))
    current["manifest_sha256"] = "0" * 64
    (lock / "CURRENT").write_text(json.dumps(current), encoding="utf-8")
    result = verify_manifest(tmp_path, lock)
    assert result.ok is False
    assert any("CURRENT.manifest_sha256" in p for p in result.problems)


def test_state_locks_after_three_failures_and_boss_unlock(tmp_path: Path):
    store = StateStore(tmp_path / "broker")
    snap = store.load()
    for index in range(2):
        store.failure(snap, f"fail-{index}")
        assert snap.state == "FAILED"
    store.failure(snap, "fail-3")
    assert snap.state == "LOCKED"
    assert snap.consecutive_failures == 3

    store.unlock(snap, "Boss 手动解锁")
    assert snap.state == "IDLE"
    assert snap.consecutive_failures == 0


def test_state_recovers_from_transient_crash(tmp_path: Path):
    store = StateStore(tmp_path / "broker")
    snap = store.load()
    snap.state = "INSTALL"
    store.save(snap)
    recovered = store.load()
    assert recovered.state == "FAILED"
    assert recovered.consecutive_failures == 1


def test_policy_requires_refusal_list_and_test_targets(tmp_path: Path):
    lock = tmp_path / "release-lock"
    lock.mkdir()
    policy = {
        "max_consecutive_failures": 3,
        "target_install_dir": r"D:\JarvisTest",
        "target_data_dir": r"D:\JarvisTestData",
        "package_refusal": {"lock_files": ["release-lock/scripts/release/package-frozen.ps1"]},
    }
    (lock / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    loaded = load_policy(lock)
    assert loaded.max_consecutive_failures == 3

    policy["package_refusal"] = {}
    (lock / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    with pytest.raises(PolicyError):
        load_policy(lock)

    policy["package_refusal"] = {"lock_files": ["x"]}
    policy["target_install_dir"] = r"D:\Jarvis"
    (lock / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    with pytest.raises(paths.UnsafeTargetError):
        load_policy(lock)


@pytest.mark.skipif(os.name != "nt", reason="卸载/停服守卫的白名单断言基于 Windows 安装布局（D:\\ 盘符）")
def test_uninstall_and_stop_installed_reject_live_targets():
    """卸载/停服同样只许落测试目录：碰到线上目录必须在动手之前就拒绝。"""
    for live in (r"D:\Jarvis", r"D:\JarvisData", r"D:\Jarvis\logs", r"D:\JarvisSmoke\..\Jarvis"):
        with pytest.raises(paths.UnsafeTargetError):
            install.uninstall(Path(live))
        with pytest.raises(paths.UnsafeTargetError):
            install.stop_installed(Path(live))

    # 测试目录放行：该目录没装过，两个函数都只做一次存在性检查后直接返回。
    probe = Path(r"D:\JarvisSmoke\guard-probe-not-installed")
    assert install.uninstall(probe) is None
    assert install.stop_installed(probe) is None
