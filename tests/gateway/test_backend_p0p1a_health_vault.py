"""后端审计 P0/P1 片1 负测：保险箱全新安装默认可用 / build_info 注入 /
sidecar 故障时建 Bot 明示降级（503 可读错误，绝不 500、绝不伪造放行）。

health 依赖自检降级由 p0fix 线（dependency_probe）覆盖，本文件不重复。
"""

from __future__ import annotations

import subprocess
from types import SimpleNamespace

import pytest
from fastapi import HTTPException


def _clear_secret_env(monkeypatch):
    for var in (
        "JARVIS_SECRET_MASTER_PASSPHRASE",
        "LIUHAO_SECRET_MASTER_PASSPHRASE",
        "JARVIS_SECRET_KEY_FILE",
        "LIUHAO_SECRET_KEY_FILE",
        "JARVIS_SECRET_DEV_EPHEMERAL",
        "LIUHAO_SECRET_DEV_EPHEMERAL",
        "VAULT_ADDR",
        "VAULT_TOKEN",
    ):
        monkeypatch.delenv(var, raising=False)


def test_vault_fresh_install_default_usable_and_persists(monkeypatch, tmp_path):
    """全新安装（无口令/无密钥文件/无 Vault）：保险箱默认可用且重启可读。"""
    from src.security.secret_store import (
        LocalEncryptedSecretStore,
        require_secret_backend,
        reset_secret_store,
    )

    _clear_secret_env(monkeypatch)
    store_dir = tmp_path / "secrets"
    monkeypatch.setenv("JARVIS_SECRET_STORE_DIR", str(store_dir))
    monkeypatch.setenv("LIUHAO_SECRET_STORE_DIR", str(store_dir))
    reset_secret_store()
    try:
        store = require_secret_backend()
        assert isinstance(store, LocalEncryptedSecretStore)
        assert store.is_production_safe is True
        store.set("api/example", "fresh-value")
        assert store.get("api/example") == "fresh-value"
        # 重启（新实例、无口令）仍可读：生成型 KEK 已持久化。
        reset_secret_store()
        again = require_secret_backend()
        assert again.get("api/example") == "fresh-value"
    finally:
        reset_secret_store()


def test_vault_default_usable_in_production_posture(monkeypatch, tmp_path):
    """生产姿态下全新安装同样默认可用（本地加密库是生产安全后端，
    不是 dev 临时内存库）。"""
    from src.security.secret_store import (
        InMemorySecretStore,
        require_secret_backend,
        reset_secret_store,
    )

    _clear_secret_env(monkeypatch)
    store_dir = tmp_path / "secrets"
    monkeypatch.setenv("JARVIS_SECRET_STORE_DIR", str(store_dir))
    monkeypatch.setenv("JARVIS_ENV", "production")
    monkeypatch.setenv("LIUHAO_ENV", "production")
    reset_secret_store()
    try:
        store = require_secret_backend()
        assert not isinstance(store, InMemorySecretStore)
        store.set("k", "v")
        assert store.get("k") == "v"
    finally:
        reset_secret_store()


def test_vault_passphrase_protected_store_still_fail_closed(monkeypatch, tmp_path):
    """已有口令保护的库、无口令时绝不另造新库覆盖，仍 fail-closed。"""
    from src.security.secret_store import (
        LocalEncryptedSecretStore,
        SecretBackendUnavailable,
        require_secret_backend,
        reset_secret_store,
    )

    _clear_secret_env(monkeypatch)
    store_dir = tmp_path / "secrets"
    LocalEncryptedSecretStore(str(store_dir), passphrase="owner-pass").set("a", "1")
    monkeypatch.setenv("JARVIS_SECRET_STORE_DIR", str(store_dir))
    reset_secret_store()
    try:
        with pytest.raises(SecretBackendUnavailable):
            require_secret_backend()
    finally:
        reset_secret_store()


def test_build_info_git_checkout_fallback(monkeypatch, tmp_path):
    """源码运行（无 build-info.json、无 env 注入）时 health 的
    commit/build_time 不得为 null：回退 git checkout 并如实标注来源。"""
    from src import build_info as runtime

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "f.txt").write_text("x\n")
    for args in (
        ["init", "-q", "-b", "integration/jarvis-2.0"],
        ["config", "user.email", "test@example.com"],
        ["config", "user.name", "test"],
        ["add", "-A"],
        ["commit", "-qm", "init"],
    ):
        subprocess.run(["git", "-C", str(repo), *args], check=True,
                       capture_output=True, text=True)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True).stdout.strip()

    monkeypatch.setattr(runtime, "_app_root", lambda: repo)
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE", str(tmp_path / "missing.json"))
    for var in ("JARVIS_BUILD_COMMIT", "JARVIS_BUILD_TIME", "JARVIS_BUILD_BRANCH"):
        monkeypatch.delenv(var, raising=False)
    info = runtime.build_info(refresh=True)
    try:
        assert info["commit"] == head
        assert info["build_time"]
        assert info["branch"] == "integration/jarvis-2.0"
        assert info["source"] == "git_checkout"
    finally:
        runtime.build_info(refresh=True)


def test_build_info_no_git_no_stamp_stays_unknown(monkeypatch, tmp_path):
    """安装树（无 .git、无注入）仍如实 unknown，绝不编造 commit。"""
    from src import build_info as runtime

    monkeypatch.setattr(runtime, "_app_root", lambda: tmp_path)
    monkeypatch.setenv("JARVIS_BUILD_INFO_FILE", str(tmp_path / "missing.json"))
    for var in ("JARVIS_BUILD_COMMIT", "JARVIS_BUILD_TIME", "JARVIS_BUILD_BRANCH"):
        monkeypatch.delenv(var, raising=False)
    info = runtime.build_info(refresh=True)
    try:
        assert info["commit"] is None
        assert info["build_time"] is None
        assert info["source"] == "unknown"
    finally:
        runtime.build_info(refresh=True)


def test_create_bot_sidecar_down_is_503_not_500(monkeypatch):
    """sidecar 挂掉时建 Bot：503 sidecar_unavailable 可读错误，
    不是 500；且不伪造判定放行（Bot 不落库）。"""
    from src.dual_engine.computer import SidecarUnavailableError
    from src.gateway import workbench

    class _Store:
        def list_bots(self, principals):
            return []

        def create_bot(self, principal, fields):
            raise SidecarUnavailableError(
                "sidecar_failed: sidecar entry not found; manual restart required")

    monkeypatch.setattr(workbench, "get_workbench_store", lambda: _Store())
    monkeypatch.setattr(workbench, "_resolve_company_space",
                        lambda context, c, s: None)
    context = SimpleNamespace(principal="owner", subtree=(), is_root=True)
    with pytest.raises(HTTPException) as excinfo:
        workbench._create_bot(context, workbench.BotCreateRequest(name="CEO"))
    assert excinfo.value.status_code == 503
    detail = excinfo.value.detail
    assert isinstance(detail, dict)
    assert detail["code"] == "sidecar_unavailable"
    assert detail["message"]


def test_liveness_sidecar_failed_is_degraded_not_ok(monkeypatch):
    """sidecar 硬故障（failed）时 /v1/health 不得报 ok：status 降级
    degraded 并明示双引擎状态（HTTP 仍 200，存活语义不变）。"""
    import asyncio
    import json

    from src.dual_engine import computer
    from src.gateway import health

    monkeypatch.setattr(computer, "sidecar_health_check", lambda: {
        "status": "degraded",
        "state": "failed",
        "display_status": "双引擎已失败",
        "user_message": "双引擎启动失败，相关判定已暂停。",
        "needs_manual_restart": True,
        "emergency_stopped": False,
        "global_emergency_stop": False,
        "last_error": "sidecar entry not found: /secret/path/server.ts",
        "pid": 4242,
    })
    request = SimpleNamespace(
        headers={},
        app=SimpleNamespace(state=SimpleNamespace(default_entry=None)),
    )
    response = asyncio.run(health.liveness_probe(request))
    assert response.status_code == 200
    payload = json.loads(response.body)
    assert payload["status"] == "degraded"
    assert payload["dual_engine_sidecar"]["state"] == "failed"
    assert payload["dual_engine_sidecar"]["status"] == "degraded"
    # 未鉴权探针不泄漏部署细节（路径/pid）。
    assert "last_error" not in payload["dual_engine_sidecar"]
    assert "pid" not in payload["dual_engine_sidecar"]
    assert "/secret/path" not in response.body.decode()


def test_liveness_sidecar_not_started_stays_ok(monkeypatch):
    """sidecar 懒启动未首次使用（not_started）不是故障，health 不降级。"""
    import asyncio
    import json

    from src.dual_engine import computer
    from src.gateway import health

    monkeypatch.setattr(computer, "sidecar_health_check", lambda: {
        "status": "degraded",
        "state": "not_started",
        "display_status": "双引擎待首次启动",
        "user_message": "双引擎尚未启动，首次使用时自动启动。",
        "needs_manual_restart": False,
        "emergency_stopped": False,
        "global_emergency_stop": False,
    })
    request = SimpleNamespace(
        headers={},
        app=SimpleNamespace(state=SimpleNamespace(default_entry=None)),
    )
    response = asyncio.run(health.liveness_probe(request))
    payload = json.loads(response.body)
    # 依赖齐全时 ok；本机缺依赖时 degraded 也只许来自 dependencies，
    # sidecar 字段本身如实报 not_started。
    assert payload["dual_engine_sidecar"]["state"] == "not_started"
    if not payload["dependencies"]["missing"]:
        assert payload["status"] == "ok"
