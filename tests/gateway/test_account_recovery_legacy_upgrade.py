"""老数据升级后的恢复码缺口回归（0.1.0 → 当前版本）。

0.1.0 时代创建的根账号升级后 ``recovery_hash`` 是**空串**：忘记密码时
``/recovery/reset`` 恒 401、``/register`` 409、``/recovery/rotate`` 又需要先
登录 —— 等于没有任何 HTTP 自助出口。另外 ``/v1/auth/config`` 的
``recovery.available`` 只看"根是否存在"，与"实际没有恢复码"矛盾；恢复码响应
用 ``updated_at`` 冒充 ``expires_at``，而它根本没有 TTL。

这里用真实 HTTP（TestClient）复现"老根 = 已建根 + 恢复码已被清空"这一现场，
并覆盖补发入口、本机自救入口与文档错误码。
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tests.auth_fixture import create_member_response, login_response, register_response

PASSWORD = "initpass123"
NEW_PASSWORD = "resetpass456"
MEMBER_PASSWORD = "memberpass789"
WRONG_CODE = "RC-AAAA-AAAA-AAAA-AAAA-AAAA-AAAA"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "LIUHAO_HUMAN_IDENTITIES_BACKEND": "file",
        "LIUHAO_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "LIUHAO_HUMAN_IDENTITIES_INTEGRITY_KEY": "legacy-recovery-test-key",
        "LIUHAO_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "LIUHAO_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
        "LIUHAO_ALERTS_STORE_PATH": str(base / "alerts.json"),
        "AUDIT_DB_PATH": str(base / "audit_store.db"),
        "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
        "LIUHAO_WORKSPACE_ROOT": str(base / "workspace"),
        "LIUHAO_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
        "LIUHAO_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
        "LIUHAO_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
        "LIUHAO_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    yield values


@pytest.fixture(autouse=True)
def _reset_recovery_limits():
    """恢复码限次器是模块级状态，测前测后都清掉，避免互相污染。"""
    from src.kernels.identity import _accounts

    for key in ("recover:root", "recovery:local"):
        _accounts.limiter.reset(key)
    yield
    for key in ("recover:root", "recovery:local"):
        _accounts.limiter.reset(key)


# 旧头名是有意的：网关对 X-Liuhao-Local-Proof / X-Liuhao-Reset-Proof 保留回退，
# 本用例即覆盖旧桌面端仍可走恢复流程。
def _proof_headers(kind: str = "handoff") -> dict:
    """桌面端一次性证明的测试替身：直接向令牌库申请（等价于管道发放）。"""
    from src.gateway import local_proof

    if kind == "handoff":
        return {
            "X-LiuHao-Local-Proof": local_proof.issue_token(
                scope=local_proof.SCOPE_HANDOFF
            )
        }
    return {
        "X-LiuHao-Reset-Proof": local_proof.issue_token(scope=local_proof.SCOPE_RESET)
    }


def _register(client: TestClient, principal: str = "alice", password: str = PASSWORD):
    return register_response(principal=principal, password=password)


def _login(client: TestClient, principal: str, password: str):
    return login_response(principal=principal, secret=password)


def _token(client: TestClient, principal: str, password: str) -> str:
    response = _login(client, principal, password)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_legacy_root():
    """复现 0.1.0 现场：根已建、密码可用、但没有恢复码（hash 为空串）。"""
    from src.gateway.auth import rotate_credential
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    _node, code = manager.register_root_account("alice")
    manager.consume_recovery_code(code)  # 老版本：恢复码未被保存下来
    assert manager.account_root().recovery_hash == ""
    assert rotate_credential("alice", PASSWORD) is True
    return manager


def _local_recovery_file() -> Path:
    from src.kernels.identity import _persistence

    return _persistence.default_data_dir() / "config" / "recovery_code.txt"


def test_legacy_root_can_reissue_recovery_code_after_login(env):
    """rotate/config/reset HTTP 路由已删（批2）；内核补发恢复码仍可用。"""
    manager = _make_legacy_root()
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        assert client.get("/v1/auth/config").status_code == 404
        token = _token(client, "alice", PASSWORD)
        assert client.post(
            "/v1/accounts/recovery/rotate", headers=_bearer(token)
        ).status_code == 404
        assert client.post(
            "/v1/accounts/recovery/reset",
            headers=_proof_headers("reset"),
            json={"recovery_code": WRONG_CODE, "password": NEW_PASSWORD},
        ).status_code == 404
        # 内核补发：新码落哈希，明文只返回一次。
        code = manager.rotate_recovery_code("alice")
        assert code.startswith("RC-")
        assert manager.account_root().recovery_hash


def test_member_cannot_issue_root_recovery_code(env):
    """补发 HTTP 路由已删：成员（与根一样）只拿到 404，根恢复码不变。"""
    manager = _make_legacy_root()
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        created = create_member_response(principal="bob", password=MEMBER_PASSWORD)
        assert created.status_code == 200, created.text
        bob_token = _token(client, "bob", MEMBER_PASSWORD)
        denied = client.post(
            "/v1/accounts/recovery/rotate", headers=_bearer(bob_token)
        )
        assert denied.status_code == 404, denied.text
        assert manager.account_root().recovery_hash == ""


def test_local_recovery_handoff_for_forgotten_password(env):
    """忘记密码且没有恢复码：本机交接一次取出 → 重置成功 → 文件立即删除。"""
    manager = _make_legacy_root()
    from src.gateway.main import get_app

    with TestClient(get_app(), client=("127.0.0.1", 50000)) as client:
        response = client.post(
            "/v1/accounts/recovery/local", headers=_proof_headers()
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["written"] is True
        # 只给文件名，不回显任何绝对路径。
        assert body["file"] == "recovery_code.txt"
        assert "/" not in body["file"] and "\\" not in body["file"]

        code = body["recovery_code"]
        assert code.startswith("RC-")
        assert manager.account_root().recovery_hash

        # 一次性取用即焚：响应返回时交接文件已经不在了。
        assert not _local_recovery_file().exists()

        # reset HTTP 路由已删：交接码不能再经 HTTP 换密码。
        reset = client.post(
            "/v1/accounts/recovery/reset",
            headers=_proof_headers("reset"),
            json={"recovery_code": code, "password": NEW_PASSWORD},
        )
        assert reset.status_code == 404, reset.text
        assert not _local_recovery_file().exists()


def test_local_handoff_refuses_when_a_recovery_code_exists(env):
    """已有恢复码时禁止本机补发：否则任何人都能远程作废用户的码（DoS）。"""
    from src.gateway.main import get_app
    from src.kernels.identity import get_identity_manager

    with TestClient(get_app(), client=("127.0.0.1", 50000)) as client:
        registered = _register(client)
        assert registered.status_code == 200, registered.text
        code = registered.json()["recovery_code"]
        manager = get_identity_manager()
        before = manager.account_root().recovery_hash

        refused = client.post(
            "/v1/accounts/recovery/local", headers=_proof_headers()
        )
        assert refused.status_code == 403, refused.text
        assert refused.json()["code"] == "ACCOUNT_RECOVERY_UNAVAILABLE"
        assert manager.account_root().recovery_hash == before

        # 旧码没有被作废（哈希不变）；reset 路由已删，HTTP 换密 404。
        assert manager.account_root().recovery_hash == before
        reset = client.post(
            "/v1/accounts/recovery/reset",
            headers=_proof_headers("reset"),
            json={"recovery_code": code, "password": NEW_PASSWORD},
        )
        assert reset.status_code == 404, reset.text


def test_local_handoff_write_failure_leaves_account_recoverable(env, monkeypatch):
    """写盘失败必须撤掉刚生成的码，否则账号停在“有码但用户没有码”的死角。"""
    manager = _make_legacy_root()
    from src.gateway import recovery_handoff
    from src.gateway.main import get_app

    real_write = recovery_handoff.atomic_write_bytes

    def broken(*_args, **_kwargs):
        raise OSError("模拟磁盘不可写")

    monkeypatch.setattr(recovery_handoff, "atomic_write_bytes", broken)

    with TestClient(get_app(), client=("127.0.0.1", 50000)) as client:
        failed = client.post(
            "/v1/accounts/recovery/local", headers=_proof_headers()
        )
        assert failed.status_code == 500, failed.text
        assert failed.json()["code"] == "ACCOUNT_RECOVERY_WRITE_FAILED"
        assert manager.account_root().recovery_hash == ""

        monkeypatch.setattr(recovery_handoff, "atomic_write_bytes", real_write)
        retried = client.post(
            "/v1/accounts/recovery/local", headers=_proof_headers()
        )
        assert retried.status_code == 200, retried.text
        assert retried.json()["recovery_code"].startswith("RC-")
        assert not _local_recovery_file().exists()


def test_recovery_failure_codes_match_docs(env):
    """reset 路由已删：错码不再有 400/429 锁定面，一律 404。"""
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        registered = _register(client)
        assert registered.status_code == 200, registered.text
        for _ in range(6):
            failed = client.post(
                "/v1/accounts/recovery/reset",
                headers=_proof_headers("reset"),
                json={"recovery_code": WRONG_CODE, "password": NEW_PASSWORD},
            )
            assert failed.status_code == 404, failed.text
