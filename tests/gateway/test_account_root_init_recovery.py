"""首启初始化 HTTP 面已删除的回归（遗留清理批2）。

原文件测 register 半初始化补全 / recovery-reset 改密顺序（P0-1 / P1-6）。
register、login、auth/config、recovery/reset 路由已随注册/登录面删除：
本机与远程都只拿到 404、不建号、不回显口令/恢复码/根账号名。凭据包
导入（backup/import）保留，未初始化时远程仍被中性拒绝。
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PASSWORD = "initpass123"
NEW_PASSWORD = "resetpass456"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "root-init-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
        "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
        "AUDIT_DB_PATH": str(base / "audit_store.db"),
        "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
        "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
        "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
        "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    yield values


def _proof_headers(kind: str = "handoff") -> dict:
    """桌面端一次性证明的测试替身：直接向令牌库申请（等价于管道发放）。"""
    from src.gateway import local_proof

    if kind == "handoff":
        return {
            "X-Jarvis-Local-Proof": local_proof.issue_token(
                scope=local_proof.SCOPE_HANDOFF
            )
        }
    return {
        "X-Jarvis-Reset-Proof": local_proof.issue_token(scope=local_proof.SCOPE_RESET)
    }


REMOTE_CLIENT = ("203.0.113.9", 50000)


def test_initialization_routes_are_gone_and_create_nothing(env):
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    with TestClient(get_app()) as client:
        for method, path, payload in [
            ("POST", "/v1/accounts/register",
             {"principal": "alice", "password": "S3cret"}),
            ("POST", "/v1/auth/login",
             {"principal": "alice", "secret": PASSWORD}),
            ("POST", "/v1/accounts/recovery/reset",
             {"recovery_code": "RECOVERY-SECRET", "password": PASSWORD}),
        ]:
            refused = client.request(method, path, json=payload)
            # register 单段路径被 GET /{principal} 模式吞成 405。
            assert refused.status_code in (404, 405), (path, refused.text)
            assert "S3cret" not in refused.text
            assert "RECOVERY-SECRET" not in refused.text
        assert client.get("/v1/auth/config").status_code == 404
        assert get_identity_manager().account_root() is None

    with TestClient(get_app(), client=REMOTE_CLIENT) as client:
        refused = client.post(
            "/v1/accounts/register",
            json={"principal": "alice", "password": PASSWORD},
        )
        # 远程可能先被 Host 守卫 400；无论如何不建号、不回显。
        assert refused.status_code in (400, 404, 405), refused.text
        assert "alice" not in refused.text
        assert get_identity_manager().account_root() is None
        assert not Path(env["JARVIS_HUMAN_IDENTITIES_FILE"]).exists()


def test_half_initialized_root_cannot_be_completed_over_http(env):
    """旧半初始化根（有根无凭据）：HTTP 补全入口已删，名字不外泄。"""
    from src.gateway.auth import AuthError, authenticate
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account("alice", display_name="Alice")

    with TestClient(get_app()) as client:
        for name in ("alice", "bobby"):
            refused = client.post(
                "/v1/accounts/register",
                json={"principal": name, "password": PASSWORD},
                headers=_proof_headers(),
            )
            assert refused.status_code in (404, 405), refused.text
            assert "alice" not in refused.text
        assert client.get("/v1/auth/config").status_code == 404
    # 无凭据仍过不了 authenticate() 内部校验（锁屏方案 A）。
    with pytest.raises(AuthError):
        authenticate("alice", PASSWORD)


def test_remote_cannot_import_account_tree_into_uninitialized_instance(env):
    """导入凭据包等同于建树：未初始化时远程同样被中性拒绝（保留路由）。"""
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    with TestClient(get_app(), client=REMOTE_CLIENT) as client:
        refused = client.post(
            "/v1/accounts/backup/import",
            json={"bundle": {}, "passphrase": "passphrase123"},
        )
        assert refused.status_code == 403, refused.text
        assert refused.json()["code"] == "ACCOUNT_INITIALIZATION_LOCAL_ONLY"
        assert get_identity_manager().account_root() is None
