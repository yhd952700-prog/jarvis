"""connect-apps OAuth 回调挂载回归（Step 1 GitHub 小建造，2026-12-02；
旧 connection-center 面 2026-12-23 已删，回调迁账号面）。

钉住 2026-12-02 核验出的断路：整个连接中心路由组曾挂在
``dependencies=[Depends(_require_human)]`` 下，GitHub/Google 授权完
把浏览器重定向到回调（不带 bearer 的裸 GET），先被挂载依赖挡成
401，state + code 换 token 没机会跑——GitHub、Google Drive、Gmail
三家全中。修复后只有回调小路由不挂全局人类鉴权，鉴权靠 state +
code 一次性交换；其余管理端点继续要求人类鉴权。

本文件用 ``get_app()`` 起整机（不是只挂回调路由的裸 FastAPI），
验挂载后的真实行为：

* GitHub 回调：无 bearer + 有效 state → 200（旧挂载下是 401）；
  坏 state → 400（不是 401，证明端点自己的 state 校验在跑）。
* Gmail 回调：同款，无 bearer + 有效 state → 200。
* 管理面：无 bearer → 401（挂载改动没有削弱管理面鉴权）；
  Owner bearer → 200（管理面仍对主人可用）。
* 摘要接线：PAT 未配时 GET /v1/connections/github/digest 落到
  中心 github token（适配器用的就是中心 token）。

全部 fake token exchange / fake 适配器 / 临时数据目录，不用真实
GitHub/Google 账号、不发真实请求。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_account_backup_endpoint_stream_r1 import PASSWORD
from test_account_backup_exportfix_r1 import _seed_full
from tests.auth_fixture import login_response

_FAKE_GH_CLIENT_ID = "fake-gh-oauth-client-id"
_FAKE_GH_CLIENT_SECRET = "fake-gh-oauth-client-secret"
_FAKE_GOOGLE_CLIENT_ID = "fake-google-oauth-client-id"
_FAKE_GOOGLE_CLIENT_SECRET = "fake-google-oauth-client-secret"

# ci35: http redirect_uri is loopback-only (pkce-check-d);
# testserver is not loopback, 127.0.0.1 is.
_CALLBACK_BASE = "http://127.0.0.1/v1/connect-apps/oauth/callback"


def _fake_token_exchange(token_url, payload):
    """按 provider 返回假 token：GitHub 响应无 expires_in（真实行为），
    Google 响应带 expires_in（真实行为）。"""
    if "github.com" in token_url:
        return {"access_token": "gho_fake-token", "scope": "repo read:org"}
    return {
        "access_token": "ya29.fake-token",
        "expires_in": 3600,
        "scope": "https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/gmail.send",
    }


@pytest.fixture
def _env(monkeypatch, tmp_path):
    """每个测试一套独立路径（沿用渠道挂载轮 _env 搭法）+ OAuth 假凭证。"""
    import src.ai.conversation_store as conversation_module
    import src.kernels.identity as identity_module

    def apply(prefix: str) -> dict:
        base = tmp_path / prefix
        base.mkdir(parents=True, exist_ok=True)
        values = {
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": f"{prefix}-integrity-key",
            "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
            "JARVIS_ACCOUNT_SETTINGS_FILE": str(base / "account_settings.json"),
            "JARVIS_ACCOUNT_BACKUP_DB": str(base / "account_backup.sqlite3"),
            "JARVIS_ACCOUNT_MEMORY_DB": str(base / "account_memory.sqlite3"),
            "JARVIS_ACCOUNT_USAGE_DB": str(base / "account_usage.sqlite3"),
            "CONVERSATION_DB_PATH": str(base / "conversation_store.db"),
            "JARVIS_WORKSPACE_ROOT": str(base / "workspace"),
            "JARVIS_MODEL_CONFIG_DB": str(base / "model_config.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(base / "model_config_key.bin"),
            "MEMORY_DB_PATH": str(base / "kernel_memory.db"),
            "PERSONAL_CONTEXT_DB_PATH": str(base / "personal_context.db"),
            "JARVIS_KNOWLEDGE_DB": str(base / "knowledge_vectors.sqlite3"),
            "JARVIS_WORKBENCH_DB": str(base / "workbench.sqlite3"),
            "JARVIS_KNOWLEDGE_ENTERPRISE_DB": str(
                base / "knowledge_enterprise.sqlite3"
            ),
            "JARVIS_KNOWLEDGE_MEMORY_DB": str(base / "knowledge_memory.sqlite3"),
            "JARVIS_KNOWLEDGE_FILES_DIR": str(base / "knowledge_files"),
            "JARVIS_DATA_DIR": str(base / "data"),
            "AUDIT_DB_PATH": str(base / "audit_store.db"),
            "AUDIT_DB_BACKUP_PATH": str(base / "audit_store.db.backup"),
            "JARVIS_ALERTS_STORE_PATH": str(base / "alerts.json"),
            "JARVIS_JWT_REVOCATION_DB": str(base / "jwt_revocation.db"),
            "JARVIS_ALLOW_REMOTE_BACKUP_EXPORT": "0",
            "JARVIS_GITHUB_OAUTH_CLIENT_ID": _FAKE_GH_CLIENT_ID,
            "JARVIS_GITHUB_OAUTH_CLIENT_SECRET": _FAKE_GH_CLIENT_SECRET,
            "JARVIS_GOOGLE_OAUTH_CLIENT_ID": _FAKE_GOOGLE_CLIENT_ID,
            "JARVIS_GOOGLE_OAUTH_CLIENT_SECRET": _FAKE_GOOGLE_CLIENT_SECRET,
            "JARVIS_CONNECTION_CENTER_DB": str(base / "connection_center.db"),
        }
        for key, value in values.items():
            monkeypatch.setenv(key, value)
        monkeypatch.delenv("JARVIS_GITHUB_TOKEN", raising=False)
        monkeypatch.setattr(identity_module, "_global_manager", None)
        monkeypatch.setattr(
            conversation_module,
            "_conversation_store",
            conversation_module.ConversationStore(values["CONVERSATION_DB_PATH"]),
        )
        return values

    return apply


@pytest.fixture(autouse=True)
def _reset_center_singleton():
    import src.gateway.connect_apps as cc_module

    cc_module.set_center(None)
    cc_module.set_service(None)
    yield
    cc_module.set_center(None)
    cc_module.set_service(None)


def _inject_center(monkeypatch, tmp_path, prefix="cc"):
    """注入 stub 中心（内存 vault + 假换 token），返回中心实例。"""
    import src.gateway.connect_apps as cc_module
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / f"{prefix}.db"), vault=InMemoryCredentialVault()
    )
    cc_module.set_center(center)
    cc_module.set_service(ConnectAppsService(center))
    monkeypatch.setattr(
        ConnectionCenter,
        "_default_token_exchange",
        staticmethod(_fake_token_exchange),
    )
    return center


def _owner_headers(_env):
    """Owner bearer（沿用备份轮种子 + 登录模式）。"""
    from src.gateway.auth import rotate_credential
    from src.gateway.main import get_app

    _seed_full(_env)
    assert rotate_credential("root1", PASSWORD) is True
    with TestClient(get_app()) as client:
        login = login_response(principal="root1", secret=PASSWORD)
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_github_callback_no_bearer_valid_state_returns_200(_env, monkeypatch, tmp_path):
    """断路回归：GitHub 回调无 bearer + 有效 state 必须 200（旧挂载下是 401）。"""
    from src.gateway.main import get_app

    _env("gh200")
    center = _inject_center(monkeypatch, tmp_path, "gh200")
    import src.gateway.connect_apps as cc_module
    svc = cc_module.get_service()
    account = svc.create_account(
        "github", label="gh", owner_principal="root1")
    start = svc.begin_oauth(
        account["account_id"],
        redirect_uri=f"{_CALLBACK_BASE}/github",
        client_id=_FAKE_GH_CLIENT_ID,
    )
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connect-apps/oauth/callback/github",
            params={"code": "fake-code", "state": start["state"]},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("status") == "connected"
    done = svc.get_account(account["account_id"], is_root=True)
    assert done["status"] == "connected"
    stored = json.loads(center.vault.get(done["credential_ref"]))
    assert stored["access_token"] == "gho_fake-token"
    # GitHub 真实换 token 响应无 expires_in：存量即无 expires_at。
    assert "expires_at" not in stored


def test_gmail_callback_no_bearer_valid_state_returns_200(_env, monkeypatch, tmp_path):
    """Gmail 回调同款：无 bearer + 有效 state 必须 200，expires_at 存盘。"""
    from src.gateway.main import get_app

    _env("gm200")
    center = _inject_center(monkeypatch, tmp_path, "gm200")
    import src.gateway.connect_apps as cc_module
    svc = cc_module.get_service()
    account = svc.create_account(
        "gmail", label="gm", owner_principal="root1")
    start = svc.begin_oauth(
        account["account_id"],
        redirect_uri=f"{_CALLBACK_BASE}/gmail",
        client_id=_FAKE_GOOGLE_CLIENT_ID,
    )
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connect-apps/oauth/callback/gmail",
            params={"code": "fake-code", "state": start["state"]},
        )
    assert resp.status_code == 200, resp.text
    assert resp.json().get("status") == "connected"
    done = svc.get_account(account["account_id"], is_root=True)
    stored = json.loads(center.vault.get(done["credential_ref"]))
    assert stored["access_token"] == "ya29.fake-token"
    assert stored["expires_at"] > 0


def test_callback_bad_state_returns_400_not_401(_env, monkeypatch, tmp_path):
    """坏 state → 400（不是 401）：端点自己的 state 校验在跑，挂载没挡路。"""
    from src.gateway.main import get_app

    _env("cb400")
    _inject_center(monkeypatch, tmp_path, "cb400")
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connect-apps/oauth/callback/github",
            params={"code": "fake-code", "state": "bogus-state"},
        )
    assert resp.status_code == 400, resp.text


def test_connect_apps_management_still_requires_human(_env, monkeypatch, tmp_path):
    """挂载改动没有削弱管理面：无 bearer 时管理端点仍拒绝。"""
    from src.gateway.main import get_app

    _env("mgmt401")
    _inject_center(monkeypatch, tmp_path, "mgmt401")
    with TestClient(get_app()) as client:
        assert client.get("/v1/connect-apps/accounts").status_code == 401
        assert (
            client.post(
                "/v1/connect-apps/accounts/x/oauth/start",
                json={"redirect_uri": f"{_CALLBACK_BASE}/github"},
            ).status_code
            == 401
        )
        # 旧面已删：无此路由
        assert client.get("/v1/connection-center").status_code == 404


def test_connect_apps_management_owner_bearer_still_works(_env, monkeypatch, tmp_path):
    """管理面仍对主人可用：Owner bearer → 200。"""
    from src.gateway.main import get_app

    headers = _owner_headers(_env)
    _inject_center(monkeypatch, tmp_path, "mgmt200")
    with TestClient(get_app()) as client:
        resp = client.get("/v1/connect-apps/accounts", headers=headers)
    assert resp.status_code == 200, resp.text
    assert "accounts" in resp.json()


def test_github_digest_falls_back_to_center_token(_env, monkeypatch, tmp_path):
    """PAT 未配时摘要落到中心 github token：适配器用的就是中心 token。"""
    from src.gateway.main import get_app
    from src.integrations.github_adapter import GitHubAdapter

    headers = _owner_headers(_env)
    center = _inject_center(monkeypatch, tmp_path, "dg200")
    center.upsert_connected(
        "github",
        scopes=["repo", "read:org"],
        credential_ref="connctr/github",
        visible_bots=[],
    )
    center.vault.set("connctr/github", json.dumps({"access_token": "gho_center-token"}))
    seen: dict = {}

    def _fake_list_issues(self, repo, state=None):
        seen["api_key"] = self.config.api_key
        return [
            SimpleNamespace(
                number=1,
                title="fake issue",
                html_url="https://github.com/octo/hello/issues/1",
            )
        ]

    def _fake_list_prs(self, repo, state=None):
        return [
            SimpleNamespace(
                number=2,
                title="fake pr",
                html_url="https://github.com/octo/hello/pull/2",
            )
        ]

    monkeypatch.setattr(GitHubAdapter, "list_issues", _fake_list_issues)
    monkeypatch.setattr(GitHubAdapter, "list_pull_requests", _fake_list_prs)
    with TestClient(get_app()) as client:
        resp = client.get(
            "/v1/connections/github/digest",
            params={"repos": "octo/hello"},
            headers=headers,
        )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "ok"
    assert resp.json()["repos"][0]["repo"] == "octo/hello"
    assert seen.get("api_key") == "gho_center-token"
