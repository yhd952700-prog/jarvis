"""连接中心后端统一数据面（S3-3 CONNCTR，后端先行，UI 排 A3 后）。

模型：{service_id, status(not_connected|connected|invalid), scopes,
credential_ref(只存 vault/secret-store 的 id，永不见明文),
visible_bots, connected_at, last_used}。
撤销 = 删凭据 + 置 invalid + 记审计（本模块自有审计表，与条目同库）。
Bot 取用强制校验可见名单，fail-closed：未连接/名单为空/不在名单一律拒。
Google 口径：google-drive 与既有 google_workspace 共用同一凭据链——
同一 vault id ``connctr/google``、同一组 scope 家族，绝不另起第二套
Google 凭据；google_workspace 的 env token 是该链的存量入口，本中心
连接成功后凭据进同一 id，状态聚合时两者互认。
Gmail 例外：scope 与 Drive 不同（gmail.readonly + gmail.send），凭据
单独存 ``connctr/gmail``，不与 Drive 共用一份 token；access token 过期
由本中心自动 refresh（见 ``valid_access_token``），refresh_token 随
回调 token 一并存 vault。
Secret 空间归属（B14 单权威）：条目可绑 space/company/agent
（仅 id、绝无明文），归属只写 DB 行，vault 只存凭证材料、
不再双写 ownership sidecar（存量 sidecar 在写路径清除）；旧无
归属条目标 ``global_legacy/isolated=False`` 全局可见但不冒充隔离。
给定 space_id（含 ""=无 Space 上下文）时跨 Space 条目不可见不可用；
space_id=None 为 Owner 不限域旧路径。重连/refresh 默认保留归属。
"""
from __future__ import annotations

from src.common.sqlite_connection import connect_sqlite
from src.common.credential_value import vault_name_or_empty
from src.common.policy_value import HTTP_SCHEME_PREFIXES
from src.common.integration_value import (
    audit_actor, connection_status, credential_or_none,
    credential_ref_or_none, detail_text, display_text_or,
    revoked_flag, service_id as _judged_service_id,
    service_id_or_none, state_ttl_seconds, status_moment_or_none,
    stored_string_list, string_list, string_list_or_none,
    token_text_or_none,
)
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    authorize_redirect_or_none, verifier_or_none)
from src.common.redirect_guard import credential_safe_urlopen

import base64
import json
import os
import secrets
import shutil
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from src.security.secret_store import (  # noqa: E402
    PRESERVE_OWNERSHIP as _PRESERVE,
    normalize_ownership as _normalize_ownership,
    ownership_view as _ownership_view,
    ownership_visible_to as _ownership_visible_to,
)

STATUSES = ("not_connected", "saved_unverified", "connected", "invalid")
#: 后端状态中文标签（前端只展示）。connected 只能由真实上游验证
#: 成功置位；凭据已存但未验证一律 saved_unverified。
STATUS_LABELS = {
    "not_connected": "未连接",
    "saved_unverified": "已保存待验证",
    "connected": "已连接（已验证）",
    "invalid": "凭证无效",
    # 聚合投影专用（env 已配置 / MCP 已启用，未做上游探活）
    "configured_unverified": "已配置未验证",
    "enabled_unverified": "已启用未验证",
}
GOOGLE_VAULT_ID = "connctr/google"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS connections (
  service_id TEXT PRIMARY KEY,
  status TEXT NOT NULL DEFAULT 'not_connected',
  scopes TEXT NOT NULL DEFAULT '[]',
  credential_ref TEXT,
  visible_bots TEXT NOT NULL DEFAULT '[]',
  connected_at REAL,
  last_used REAL,
  display_name TEXT NOT NULL DEFAULT '',
  auth_method TEXT NOT NULL DEFAULT '',
  updated_at REAL NOT NULL,
  env_fallback_revoked INTEGER NOT NULL DEFAULT 0,
  space_id TEXT, company_id TEXT, agent_id TEXT
);
CREATE TABLE IF NOT EXISTS connection_audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  service_id TEXT NOT NULL, action TEXT NOT NULL,
  actor TEXT NOT NULL DEFAULT '', detail TEXT NOT NULL DEFAULT '',
  at REAL NOT NULL
);
"""

# B28 连接器契约唯一权威：display/auth/scopes/oauth 端点/吊销路径
# 只在此登记；connect_apps、e11 CHANNEL_SERVICES/PROVIDER_REVOKE_URLS、
# 前端 oauth_available、skill_packages 清单均为派生/对账面，禁第二份字面表。
PROVIDERS: Dict[str, Dict[str, Any]] = {
    "github": {
        "display_name": "GitHub", "auth_method": "oauth_authorization_code",
        "authorize_url": "https://github.com/login/oauth/authorize",
        "token_url": "https://github.com/login/oauth/access_token",
        "default_scopes": ["repo", "read:org"],
        "client_id_env": "JARVIS_GITHUB_OAUTH_CLIENT_ID",
        "client_secret_env": "JARVIS_GITHUB_OAUTH_CLIENT_SECRET",
        # GitHub OAuth App 的 token 默认不过期、无 refresh_token：
        # valid_access_token 见此标志时，无 expires_at 即按“不过期”处理，
        # 不判过期、不置 invalid（Gmail/Google 路无此标志，行为不动）。
        "token_non_expiring": True,
        "revoke_url": "https://api.github.com/applications/{client_id}/grant",
    },
    "google-drive": {
        "display_name": "Google Drive", "auth_method": "oauth_authorization_code",
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "default_scopes": ["https://www.googleapis.com/auth/drive.readonly"],
        "client_id_env": "JARVIS_GOOGLE_OAUTH_CLIENT_ID",
        "client_secret_env": "JARVIS_GOOGLE_OAUTH_CLIENT_SECRET",
        "vault_id": GOOGLE_VAULT_ID,
        "revoke_url": "https://oauth2.googleapis.com/revoke",
    },
    "gmail": {
        "display_name": "Gmail", "auth_method": "oauth_authorization_code",
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "default_scopes": ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"],
        "client_id_env": "JARVIS_GOOGLE_OAUTH_CLIENT_ID",
        "client_secret_env": "JARVIS_GOOGLE_OAUTH_CLIENT_SECRET",
        "revoke_url": "https://oauth2.googleapis.com/revoke",
    },
    "wordpress": {
        "display_name": "WordPress", "auth_method": "application_password",
        "default_scopes": ["posts:read", "posts:write", "media:write"],
    },
    "notion": {
        "display_name": "Notion", "auth_method": "api_key",
        "default_scopes": ["search:read", "pages:read", "databases:read", "pages:write"],
        # Notion 内部 Integration 的 secret token 不走 OAuth、默认不过期
        # （只可撤销）：见此标志时，无 expires_at 即按“不过期”处理，
        # 不判过期、不置 invalid（与 GitHub 同款，Gmail 路无此标志）。
        "token_non_expiring": True,
    },
    "slack": {
        "display_name": "Slack", "auth_method": "bot_token",
        "default_scopes": [
            "channels:history",
            "channels:read",
            "chat:write",
            "users:read",
            "files:write",
            "app_mentions:read",
        ],
        # Slack Bot Token 不过期、无 refresh_token：与 GitHub 同款
        # token_non_expiring——valid_access_token 见此标志时无
        # expires_at 即按“不过期”处理，不判过期、不置 invalid。
        "token_non_expiring": True,
    },
    # E11 渠道连接中心（Wave 5）：WhatsApp/Telegram/X 进连接中心条目，
    # 未接入时状态 not_connected，不冒充已连接；撤销删本地凭据，
    # 服务商侧吊销需在其控制台操作（revoke_path 见本表，e11 派生）。
    "whatsapp": {
        "display_name": "WhatsApp（Twilio Business）", "auth_method": "api_key",
        "default_scopes": ["messages:send", "messages:receive"],
        "token_non_expiring": True,
        "channel": True,
        "revoke_path": "连接中心撤销删本地凭据；Twilio 侧请在 Twilio 控制台吊销 Auth Token",
        "provider_revoke_supported": False,
    },
    "telegram": {
        "display_name": "Telegram Bot", "auth_method": "bot_token",
        "default_scopes": ["messages:send", "messages:receive"],
        "token_non_expiring": True,
        "channel": True,
        "revoke_path": "连接中心撤销删本地凭据并停用渠道；Bot Token 请在 @BotFather 吊销",
        "provider_revoke_supported": False,
    },
    "x": {
        "display_name": "X（Twitter）", "auth_method": "oauth_authorization_code",
        "default_scopes": ["tweet.read", "tweet.write", "users.read"],
        "channel": True,
        "revoke_path": "连接中心撤销删本地凭据；X 侧请在 X 设置的已授权应用中撤销",
        "provider_revoke_supported": False,
    },
    # apps-ax（2026-12-27，Hughes 令补连接应用）：电商/客服/人事/
    # 法务/教育/健康/家居/财务官方接口入口。真账号 Hughes 安装后
    # 自己接；未接时 not_connected，填 Key 未上游验证只
    # saved_unverified，绝不假装已连。撤销删本地凭据，服务商侧
    # 吊销在其控制台（revoke_path 写明）。
    "woocommerce": {
        "display_name": "WooCommerce", "auth_method": "api_key",
        "default_scopes": ["orders:read", "products:read",
                           "customers:read"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；WooCommerce 侧请在站点后台 REST API 密钥页吊销",
        "provider_revoke_supported": False,
    },
    "freshdesk": {
        "display_name": "Freshdesk", "auth_method": "api_key",
        "default_scopes": ["tickets:read", "tickets:write",
                           "contacts:read"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；Freshdesk 侧请在个人资料页重置 API Key",
        "provider_revoke_supported": False,
    },
    "greenhouse": {
        "display_name": "Greenhouse", "auth_method": "api_key",
        "default_scopes": ["candidates:read", "jobs:read",
                           "applications:read"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；Greenhouse 侧请在开发中心吊销 API Key",
        "provider_revoke_supported": False,
    },
    "docusign": {
        "display_name": "DocuSign", "auth_method": "oauth_authorization_code",
        "authorize_url": "https://account.docusign.com/oauth/auth",
        "token_url": "https://account.docusign.com/oauth/token",
        "default_scopes": ["signature"],
        "client_id_env": "JARVIS_DOCUSIGN_OAUTH_CLIENT_ID",
        "client_secret_env": "JARVIS_DOCUSIGN_OAUTH_CLIENT_SECRET",
        "revoke_path": "连接中心撤销删本地凭据；DocuSign 侧请在账号已授权应用中撤销",
        "provider_revoke_supported": False,
    },
    "canvas": {
        "display_name": "Canvas LMS", "auth_method": "api_key",
        "default_scopes": ["courses:read", "assignments:read",
                           "grades:read"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；Canvas 侧请在账号设置页删除访问令牌",
        "provider_revoke_supported": False,
    },
    "fitbit": {
        "display_name": "Fitbit", "auth_method": "oauth_authorization_code",
        "authorize_url": "https://www.fitbit.com/oauth2/authorize",
        "token_url": "https://api.fitbit.com/oauth2/token",
        "default_scopes": ["activity", "heartrate", "sleep",
                           "profile"],
        "client_id_env": "JARVIS_FITBIT_OAUTH_CLIENT_ID",
        "client_secret_env": "JARVIS_FITBIT_OAUTH_CLIENT_SECRET",
        "revoke_path": "连接中心撤销删本地凭据；Fitbit 侧请在账号已授权应用中撤销",
        "provider_revoke_supported": False,
    },
    "homeassistant": {
        "display_name": "Home Assistant", "auth_method": "api_key",
        "default_scopes": ["states:read", "services:call"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；Home Assistant 侧请在个人资料安全页删除长期访问令牌",
        "provider_revoke_supported": False,
    },
    "mercury": {
        "display_name": "Mercury", "auth_method": "api_key",
        "default_scopes": ["accounts:read", "transactions:read"],
        "token_non_expiring": True,
        "revoke_path": "连接中心撤销删本地凭据；Mercury 侧请在设置 API 页吊销令牌",
        "provider_revoke_supported": False,
    },
}


def oauth_available(service_id: str) -> bool:
    """B28 单契约派生：OAuth 授权流是否真可用（有 authorize 端点
    与 client_id 配置位）。前端不再硬编码服务集，读 payload 的
    ``oauth_available``；X 虽是 oauth 形态但无端点配置，不冒充可用。"""
    sid = service_id_or_none(service_id)
    if sid is None:
        return False
    meta = PROVIDERS.get(sid, {})
    return bool(
        meta.get("auth_method") == "oauth_authorization_code"
        and meta.get("authorize_url")
        and meta.get("client_id_env")
    )


def vault_id_for(service_id: str) -> str:
    sid = service_id_or_none(service_id)
    if sid is None:
        return "connctr/invalid"
    return PROVIDERS.get(sid, {}).get("vault_id") or f"connctr/{sid}"


def _default_notion_validator(token: str) -> bool:
    """Notion token 实测：建适配器调 ``connect()``（GET users/me）。

    成功返 True；token 无效（401/403）或网络不通时抛错（由调用方
    按 400/502 映射）。只在 connect_notion 默认路径用；测试注入
    假 validator，不碰真网。
    """
    from .base_adapter import AuthType, IntegrationConfig
    from .notion_adapter import NotionAdapter

    adapter = NotionAdapter(
        IntegrationConfig(
            name="notion",
            base_url="https://api.notion.com/v1/",
            auth_type=AuthType.BEARER_TOKEN,
            access_token=token,
        )
    )
    return adapter.connect() is True


def _default_wordpress_validator(site_url: str, username: str,
                                 app_password: str) -> Optional[bool]:
    """WordPress 实测：GET {site}/wp-json/wp/v2/users/me（Basic
    应用密码）。True=上游确认，False=401/403 明确拒绝，
    None=无法确认（网络/非 WP 站点等），只能标已保存待验证。"""
    if not isinstance(site_url, str) or not isinstance(username, str) \
            or not isinstance(app_password, str):
        return None
    base = site_url.strip().rstrip("/")
    if len(base) > 2048 or not base.startswith(HTTP_SCHEME_PREFIXES) \
            or any(ch.isspace() for ch in base):
        return None
    cred = base64.b64encode(
        f"{username}:{app_password}".encode()).decode()
    req = urllib.request.Request(
        base + "/wp-json/wp/v2/users/me",
        headers={"Authorization": f"Basic {cred}"})
    try:
        with credential_safe_urlopen(req, timeout=8) as resp:
            return True if resp.status == 200 else None
    except urllib.error.HTTPError as exc:
        return False if exc.code in (401, 403) else None
    except Exception:
        return None


def _default_slack_validator(bot_token: str) -> Optional[bool]:
    """Slack 实测：POST auth.test。True/False/None 口径同上。"""
    req = urllib.request.Request(
        "https://slack.com/api/auth.test", data=b"",
        headers={"Authorization": f"Bearer {bot_token}"}, method="POST")
    try:
        with credential_safe_urlopen(req, timeout=8) as resp:
            if resp.status != 200:
                return None
            body = json.loads(resp.read(65536) or b"{}")
            return body.get("ok") is True if isinstance(body, dict) else None
    except urllib.error.HTTPError as exc:
        return False if exc.code in (401, 403) else None
    except Exception:
        return None


def _default_db_path() -> str:
    try:
        from src.common.data_paths import resolve_store_path
        root = Path(__file__).resolve().parents[2]
        return resolve_store_path("connection_center.db", root / "data" / "connection_center.db", env_var="JARVIS_CONNECTION_CENTER_DB")
    except Exception:
        return os.environ.get("JARVIS_CONNECTION_CENTER_DB") or str(Path(__file__).resolve().parents[2] / "data" / "connection_center.db")


class BotNotVisibleError(PermissionError):
    """Bot 不在连接可见名单内（fail-closed）。"""


class OAuthStateError(ValueError):
    pass


class TokenRefreshError(RuntimeError):
    """access token 过期且 refresh 换新失败：连接已置 invalid，绝不静默返回过期 token。"""


class ConnectionOtherSpaceError(LookupError):
    """给定 Space 上下文下条目属其他 Space：中性不可见（不泄漏存在性）。"""


#: upsert/connect ownership=PRESERVE_OWNERSHIP（默认）保留既有归属，
#: 重连/轮换不丢不造；dict 绑定、None 显式解绑回 global_legacy。


def _assert_ownership_space(meta, owners=None):
    """Space/员工真实存在校验：Space 不存在/不属于 owners、员工不存在/跨 Space -> LookupError
    （网关 404）；company 配对不一致 -> IsolationError（403）。"""
    if meta:
        from src.company_space import assert_ownership_space_exists
        assert_ownership_space_exists(meta, owners=owners)
    return meta


def _ownership_from_kwargs(space_id=None, company_id=None, agent_id=None,
                           owners=None, check_exists: bool = True):
    """三字段全 None -> PRESERVE；任一给出 -> 校验后 dict/None(解绑)。

    space_id="" 且 company/agent 皆空 = 显式解绑；company/agent 无
    space 由 normalize 拒绝（防假绑定）；绑定 Space 必须真实存在
    （owners 给定时须属于 owners），拒绝零落库。check_exists=False
    仅供 OAuth callback claimed 一致性核对。
    """
    if space_id is None and company_id is None and agent_id is None:
        return _PRESERVE
    meta = _normalize_ownership({"space_id": space_id,
                                 "company_id": company_id,
                                 "agent_id": agent_id})
    if check_exists:
        _assert_ownership_space(meta, owners=owners)
    return meta


class InMemoryCredentialVault:
    """测试/stub 用凭据库：接口与 SecretStore 对齐（get/set/delete/list）。"""

    def __init__(self) -> None:
        self._d: Dict[str, str] = {}
        self._ownership: Dict[str, Dict[str, str]] = {}

    def get(self, name: str, space_id: Any = None) -> Optional[str]:
        # space_id=None 不限域（与中心口径一致）；给定则跨 Space 不可用
        name = vault_name_or_empty(name)
        if not name:
            return None
        if space_id is not None and not _ownership_visible_to(
                self._ownership.get(name), space_id):
            return None
        return self._d.get(name)

    def set(self, name: str, value: str, ownership: Any = _PRESERVE) -> None:
        name = vault_name_or_empty(name)
        if not name or not isinstance(value, str) or len(value) > 1000000:
            raise ValueError("invalid credential name or value")
        meta = (None if ownership is _PRESERVE
                else _normalize_ownership(ownership))
        self._d[name] = value
        if ownership is not _PRESERVE:
            if meta is None:
                self._ownership.pop(name, None)
            else:
                self._ownership[name] = dict(meta)

    def delete(self, name: str) -> bool:
        name = vault_name_or_empty(name)
        if not name:
            return False
        self._ownership.pop(name, None)
        return self._d.pop(name, None) is not None

    def list(self, space_id: Any = None) -> List[str]:
        return [n for n in self._d if space_id is None
                or _ownership_visible_to(self._ownership.get(n), space_id)]

    def get_ownership(self, name: str) -> Dict[str, Any]:
        return _ownership_view(self._ownership.get(vault_name_or_empty(name)))

    def set_ownership(self, name: str, ownership: Any) -> Dict[str, Any]:
        name = vault_name_or_empty(name)
        if not name:
            raise ValueError("invalid credential name")
        meta = _normalize_ownership(ownership)
        if meta is None:
            self._ownership.pop(name, None)
        else:
            self._ownership[name] = dict(meta)
        return _ownership_view(meta)


def default_vault() -> Any:
    """生产默认走既有 fail-closed SecretStore（src.security.secret_store）。"""
    from src.security.secret_store import get_secret_store
    return get_secret_store()


class ConnectionCenter:
    def __init__(self, path: Optional[str] = None, vault: Any = None) -> None:
        self.path = path or _default_db_path()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._vault = vault
        self._states: Dict[str, Dict[str, Any]] = {}
        with self._conn() as c:
            c.executescript(_SCHEMA)
            # E11（2026-12-10）：老库补列 env_fallback_revoked（与
            # conversation_store 的 owner 列同 pattern）。该标志是“撤销
            # 即断开”的持久开关：显式撤销置 1，重新 OAuth 连接清 0；
            # refresh 失败置 invalid 时不置位（见 revoke/upsert_connected）。
            columns = {
                row[1]
                for row in c.execute(
                    "PRAGMA table_info(connections)"
                ).fetchall()
            }
            if "env_fallback_revoked" not in columns:
                c.execute(
                    "ALTER TABLE connections ADD COLUMN "
                    "env_fallback_revoked INTEGER NOT NULL DEFAULT 0"
                )
            # Secret 空间归属迁移（加法式、幂等、不删旧数据）：旧库
            # 增 space/company/agent 列，旧行 NULL=global_legacy。
            # 改列前备份 DB（已有备份不覆盖）；回滚=停服后备份覆盖
            # 原 DB，或仅忽略新列（旧代码 SELECT 指定列无害）。
            missing = [col for col in ("space_id", "company_id", "agent_id")
                       if col not in columns]
            if missing:
                if self.path != ":memory:" and os.path.exists(self.path):
                    backup = f"{self.path}.pre-secret-space-rest.bak"
                    if not os.path.exists(backup):
                        c.commit()
                        shutil.copyfile(self.path, backup)
                for col in missing:
                    c.execute(f"ALTER TABLE connections ADD COLUMN {col} TEXT")

    def _conn(self) -> sqlite3.Connection:
        conn = connect_sqlite(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        return conn

    @property
    def vault(self) -> Any:
        if self._vault is None:
            self._vault = default_vault()
        return self._vault

    def _audit(self, c: sqlite3.Connection, service_id: str, action: str, actor: str = "", detail: str = "") -> None:
        c.execute("INSERT INTO connection_audit(service_id,action,actor,detail,at) VALUES(?,?,?,?,?)", (_judged_service_id(service_id), display_text_or(action, "unknown"), audit_actor(actor), detail_text(detail), time.time()))

    def record_audit(self, service_id: str, action: str, actor: str = "", detail: str = "") -> None:
        """公开审计入口（测试场等）：只记服务/动作/运行 id，绝不记凭据或正文。"""
        with self._lock, self._conn() as c:
            self._audit(c, service_id, action, actor, detail)

    def audit_log(self, service_id: str = "") -> List[Dict[str, Any]]:
        if service_id != "" and service_id_or_none(service_id) is None:
            return []
        with self._conn() as c:
            rows = c.execute("SELECT * FROM connection_audit WHERE (?='' OR service_id=?) ORDER BY id", (service_id, service_id)).fetchall()
        return [{
            "id": r["id"] if isinstance(r["id"], int) else 0,
            "service_id": service_id_or_none(r["service_id"]) or "",
            "action": display_text_or(r["action"], "unknown"),
            "actor": audit_actor(r["actor"]),
            "detail": detail_text(r["detail"]),
            "at": status_moment_or_none(r["at"]) or 0.0,
        } for r in rows]

    @staticmethod
    def _row_ownership(row: sqlite3.Row) -> Optional[Dict[str, str]]:
        keys = row.keys()
        if "space_id" not in keys or not row["space_id"]:
            return None
        return _normalize_ownership({
            "space_id": row["space_id"],
            "company_id": row["company_id"] if "company_id" in keys else None,
            "agent_id": row["agent_id"] if "agent_id" in keys else None})

    @classmethod
    def _out(cls, row: sqlite3.Row) -> Dict[str, Any]:
        sid = service_id_or_none(row["service_id"]) or ""
        status = connection_status(row["status"])
        return {
            "service_id": sid, "status": status,
            "status_label": STATUS_LABELS.get(status, status),
            "verified": status == "connected",
            "scopes": stored_string_list(row["scopes"]),
            # 后端真实 scopes 枚举（q 批选择器真源）：PROVIDERS
            # default_scopes 原样暴露，前端只做子集勾选不发明；
            # scopes 为已授权范围，两者不混。未知服务为空表。
            "default_scopes": list(
                PROVIDERS.get(sid, {}).get(
                    "default_scopes") or []),
            "credential_ref": credential_ref_or_none(row["credential_ref"]),
            "visible_bots": stored_string_list(row["visible_bots"]),
            "connected_at": status_moment_or_none(row["connected_at"]),
            "last_used": status_moment_or_none(row["last_used"]),
            "display_name": display_text_or(row["display_name"], sid),
            "auth_method": display_text_or(row["auth_method"]),
            "oauth_available": oauth_available(sid),
            "updated_at": status_moment_or_none(row["updated_at"]) or 0.0,
            # 只回归属标签（id），永不回凭证明文
            "ownership": _ownership_view(cls._row_ownership(row)),
        }

    def _visible(self, entry: Optional[Dict[str, Any]],
                 space_id: Optional[str]) -> bool:
        if entry is None or space_id is None:
            return entry is not None
        own = entry.get("ownership") or {}
        meta = ({"space_id": own.get("space_id"),
                 "company_id": own.get("company_id"),
                 "agent_id": own.get("agent_id")}
                if own.get("scope") == "space" else None)
        return _ownership_visible_to(meta, space_id)

    def _require_visible(self, service_id: str,
                         space_id: Optional[str]) -> Dict[str, Any]:
        entry = self.get(service_id)
        if entry is None or not self._visible(entry, space_id):
            raise ConnectionOtherSpaceError(
                f"没有连接条目：{service_id_or_none(service_id) or 'invalid'}")
        return entry

    def _vault_set(self, ref: str, value: str, ownership: Any = _PRESERVE) -> None:
        # B14 单权威：ownership 参数只为兼容既有调用签名，归属事实
        # 只落 DB 行（upsert_connected/set_ownership）；vault 只存
        # 凭证材料。写后清除存量 sidecar 第二份，防旧归属残留否决。
        del ownership
        self.vault.set(ref, value)
        self._vault_clear_ownership(ref)

    def _vault_clear_ownership(self, ref: Optional[str]) -> None:
        """清除存量 vault ownership sidecar（第二份归属），不写新归属。"""
        if not ref:
            return
        try:
            self.vault.set_ownership(ref, None)
        except (AttributeError, TypeError):
            pass

    def upsert_connected(self, service_id: str, *, scopes: List[str], credential_ref: str, visible_bots: Optional[List[str]] = None, actor: str = "", ownership: Any = _PRESERVE, owners=None, status: str = "connected") -> Dict[str, Any]:
        """写入连接条目。默认 connected 仅供已真实验证的路径
        （OAuth 兑换/上游校验通过）调用；未验证保存必须显式传
        status="saved_unverified"。"""
        service_id = _judged_service_id(service_id)
        scopes = string_list(scopes, "scopes")
        if credential_ref_or_none(credential_ref) is None:
            raise ValueError("invalid credential_ref")
        if visible_bots is not None:
            visible_bots = string_list(visible_bots, "visible_bots")
        if status not in ("connected", "saved_unverified"):
            raise ValueError("invalid connection status")
        own = None if ownership is _PRESERVE else _normalize_ownership(ownership)
        if ownership is not _PRESERVE:
            # 显式归属写入：Space 不存在拒绝、零落库（PRESERVE 保留
            # 既有归属不复检，删 Space 不锁死重连）。
            _assert_ownership_space(own, owners=owners)
        now = time.time()
        with self._lock, self._conn() as c:
            existing = c.execute("SELECT visible_bots,space_id,company_id,agent_id FROM connections WHERE service_id=?", (service_id,)).fetchone()
            bots = visible_bots if visible_bots is not None else (stored_string_list(existing["visible_bots"]) if existing else [])
            if ownership is _PRESERVE and existing is not None:
                own = self._row_ownership(existing)
            meta = PROVIDERS.get(service_id, {})
            c.execute("INSERT INTO connections(service_id,status,scopes,credential_ref,visible_bots,connected_at,last_used,display_name,auth_method,updated_at,space_id,company_id,agent_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(service_id) DO UPDATE SET status=excluded.status,scopes=excluded.scopes,credential_ref=excluded.credential_ref,visible_bots=excluded.visible_bots,connected_at=excluded.connected_at,updated_at=excluded.updated_at,env_fallback_revoked=0,space_id=excluded.space_id,company_id=excluded.company_id,agent_id=excluded.agent_id",
                      (service_id, status, json.dumps(scopes), credential_ref, json.dumps(bots), now if status == "connected" else None, None, meta.get("display_name", service_id), meta.get("auth_method", ""), now, (own or {}).get("space_id"), (own or {}).get("company_id"), (own or {}).get("agent_id")))
            self._audit(c, service_id,
                        "connected" if status == "connected"
                        else "credential_saved_unverified", actor,
                        f"ownership_scope={'space' if own else 'global_legacy'}")
        self._vault_clear_ownership(credential_ref)
        return self.get(service_id)  # type: ignore[return-value]

    def set_ownership(self, service_id: str, *, space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None, actor: str = "", visible_space_id: Optional[str] = None, owners=None) -> Dict[str, Any]:
        """改绑/解绑归属（不触碰凭据值，幂等）；space_id 空即解绑。

        visible_space_id 给定时，条目属其他 Space 一律中性不可见，
        不得借改绑把他 Space 条目抢过来。目标 Space 必须真实存在
        （owners 给定时须属于 owners），校验在 ensure_entry 之前，
        拒绝零落库（不凭空建 not_connected 行）。
        """
        service_id = _judged_service_id(service_id)
        own = _normalize_ownership({"space_id": space_id,
                                    "company_id": company_id,
                                    "agent_id": agent_id})
        _assert_ownership_space(own, owners=owners)
        self.ensure_entry(service_id)
        self._require_visible(service_id, visible_space_id)
        with self._lock, self._conn() as c:
            c.execute("UPDATE connections SET space_id=?,company_id=?,agent_id=?,updated_at=? WHERE service_id=?",
                      ((own or {}).get("space_id"), (own or {}).get("company_id"),
                       (own or {}).get("agent_id"), time.time(), service_id))
            self._audit(c, service_id, "ownership_changed", actor,
                        f"ownership_scope={'space' if own else 'global_legacy'}")
        entry = self.get(service_id)
        self._vault_clear_ownership((entry or {}).get("credential_ref"))
        return entry  # type: ignore[return-value]

    def ensure_entry(self, service_id: str) -> Dict[str, Any]:
        service_id = _judged_service_id(service_id)
        got = self.get(service_id)
        if got:
            return got
        meta = PROVIDERS.get(service_id, {})
        now = time.time()
        with self._lock, self._conn() as c:
            c.execute("INSERT OR IGNORE INTO connections(service_id,status,scopes,credential_ref,visible_bots,connected_at,last_used,display_name,auth_method,updated_at) VALUES(?,'not_connected','[]',NULL,'[]',NULL,NULL,?,?,?)", (service_id, meta.get("display_name", service_id), meta.get("auth_method", ""), now))
        return self.get(service_id)  # type: ignore[return-value]

    def get(self, service_id: str, space_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if service_id_or_none(service_id) is None:
            return None
        with self._conn() as c:
            row = c.execute("SELECT * FROM connections WHERE service_id=?", (service_id,)).fetchone()
        entry = self._out(row) if row else None
        return entry if self._visible(entry, space_id) else None

    def list(self, space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM connections ORDER BY service_id").fetchall()
        return [e for e in (self._out(r) for r in rows)
                if self._visible(e, space_id)]

    def set_visible_bots(self, service_id: str, bots: List[str], actor: str = "", space_id: Optional[str] = None) -> Dict[str, Any]:
        bots = string_list(bots, "visible_bots")
        self.ensure_entry(service_id)
        self._require_visible(service_id, space_id)
        with self._lock, self._conn() as c:
            c.execute("UPDATE connections SET visible_bots=?,updated_at=? WHERE service_id=?", (json.dumps(list(bots)), time.time(), service_id))
            self._audit(c, service_id, "visible_bots_updated", actor, f"count={len(bots)}")
        return self.get(service_id)  # type: ignore[return-value]

    def revoke(self, service_id: str, actor: str = "", space_id: Optional[str] = None) -> Dict[str, Any]:
        """一键撤销：删凭据 + 清引用 + 置 invalid + 审计。

        E11（2026-12-10）：同时置 ``env_fallback_revoked=1``，杀死
        该服务的环境变量 token 后备路径——撤销后 ``_require_token``
        不再回退到 ``JARVIS_GOOGLE_ACCESS_TOKEN``，使用户“撤销即断
        开”成立。重新 OAuth 连接（upsert_connected）清 0，恢复后备。
        注意：refresh 失败只置 invalid（``_mark_invalid``），不置本
        标志——过期≠撤销，过期后备仍可用。
        """
        service_id = _judged_service_id(service_id)
        entry = self.ensure_entry(service_id)
        # 跨 Space 撤销中性拒绝且零副作用（不删他 Space 凭据）
        self._require_visible(service_id, space_id)
        ref = entry.get("credential_ref")
        if ref:
            try:
                self.vault.delete(ref)
            except Exception:
                pass
        with self._lock, self._conn() as c:
            c.execute("UPDATE connections SET status='invalid',credential_ref=NULL,env_fallback_revoked=1,updated_at=? WHERE service_id=?", (time.time(), service_id))
            self._audit(c, service_id, "revoked", actor, f"credential_ref_cleared={bool(ref)}")
        return self.get(service_id)  # type: ignore[return-value]

    def is_env_fallback_revoked(self, service_id: str) -> bool:
        """E11：该服务的环境变量 token 后备路径是否已被显式撤销杀死。

        中心不可用/无条目时返回 False（沿用既有“中心失败不阻断 env
        后备”的容错口径；撤销记录本身就在中心库里，中心不可用即无
        撤销记录可查）。
        """
        try:
            with self._conn() as c:
                row = c.execute(
                    "SELECT env_fallback_revoked FROM connections "
                    "WHERE service_id=?",
                    (service_id,),
                ).fetchone()
        except Exception:
            return False
        return bool(row and revoked_flag(row[0]))

    # ---- Bot 可见性（fail-closed） ----

    def assert_bot_can_use(self, service_id: str, bot_id: str, space_id: Optional[str] = None) -> Dict[str, Any]:
        sid = service_id_or_none(service_id) or "invalid"
        bot = service_id_or_none(bot_id)
        entry = self.get(service_id, space_id=space_id)
        if entry is None or entry["status"] != "connected":
            raise BotNotVisibleError(f"连接 {sid} 未处于已连接状态，Bot 不可用（fail-closed）")
        if bot is None or bot not in (entry.get("visible_bots") or []):
            raise BotNotVisibleError(f"Bot 不在连接 {sid} 的可见名单内（fail-closed）")
        with self._lock, self._conn() as c:
            c.execute("UPDATE connections SET last_used=? WHERE service_id=?", (time.time(), sid))
        return self.get(sid, space_id=space_id)  # type: ignore[return-value]

    def credential_for_bot(self, service_id: str, bot_id: str, space_id: Optional[str] = None) -> Optional[str]:
        """Bot 取凭据的唯一入口：先校验可见性（含 Space），再从 vault 取明文。"""
        entry = self.assert_bot_can_use(service_id, bot_id, space_id=space_id)
        ref = entry.get("credential_ref")
        if not ref:
            return None
        # B14 单权威：Space/可见名单已由 DB 行归属门校验，vault
        # 只存材料，存量 sidecar 不再作第二权威否决取用。
        return self.vault.get(ref)

    def access_token_for_bot(self, service_id: str, bot_id: str, space_id: Optional[str] = None) -> Optional[str]:
        """Bot 取裸 access token 的安全入口：先校验可见性，再解析 vault 里
        存的整段 token JSON 取 access_token。

        注意：vault 里存的是 ``json.dumps(token)`` 整段 JSON 字符串，绝不
        能直接当 Bearer 发（会认证失败）；接线方一律走本方法取裸 token。
        凭据缺失/损坏/无 access_token 时返回 None（不抛错，调用方按未接通处理）。
        """
        raw = self.credential_for_bot(service_id, bot_id, space_id=space_id)
        if not raw:
            return None
        try:
            token = json.loads(raw)
        except (TypeError, ValueError):
            return None
        if not isinstance(token, dict):
            return None
        return token_text_or_none(token.get("access_token"))

    def valid_access_token_for_bot(self, service_id: str, bot_id: str,
                                   space_id: Optional[str] = None,
                                   actor: str = "") -> str:
        """员工取有效 token 的生产入口（credential_for_bot 接线）。

        先过 visible_bots+Space fail-closed 校验（assert_bot_can_use），
        再走 valid_access_token 刷新过期 token，返回前再校验一次——
        撤销连接/移出名单后下一次调用即拒，绝不走 owner 路径绕过
        员工分配。凭据明文只经 credential_for_bot 同源 vault 读取。
        """
        self.assert_bot_can_use(service_id, bot_id, space_id=space_id)
        token = self.valid_access_token(
            service_id, actor=actor or bot_id, space_id=space_id)
        self.assert_bot_can_use(service_id, bot_id, space_id=space_id)
        return token

    # ---- token 有效期与 refresh（Google access token 约 1 小时过期） ----

    def _mark_invalid(self, service_id: str, action: str, actor: str = "", detail: str = "") -> None:
        """只改状态 + 记审计，不动 vault（refresh_token 留待人工重连/排查）。"""
        with self._lock, self._conn() as c:
            c.execute("UPDATE connections SET status='invalid',updated_at=? WHERE service_id=?", (time.time(), service_id))
            self._audit(c, service_id, action, actor, detail)

    def valid_access_token(self, service_id: str, *, token_exchange: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None, actor: str = "", space_id: Optional[str] = None) -> str:
        """取该连接当前有效的 access token；过期时用 refresh_token 自动换新。

        未过期（留 60 秒余量）直接返回；已过期或无 expires_at（旧存量一律
        按已过期处理）则向 provider token_url 换新（grant_type=refresh_token）。
        例外：provider 标 token_non_expiring（GitHub）且 token 无 expires_at
        又无 refresh_token 时按“不过期”处理，直接返回。
        Google 换新响应不含 refresh_token，须把旧 refresh_token 原样带回新
        JSON，丢了就断线。换新失败：状态置 invalid + 记审计 + 抛错，
        绝不静默返回过期 token。
        """
        service_id = service_id_or_none(service_id) or "invalid"
        entry = self.get(service_id, space_id=space_id)
        if entry is None or entry["status"] != "connected":
            raise TokenRefreshError(f"连接 {service_id} 未处于已连接状态，无有效 token")
        ref = entry.get("credential_ref")
        # B14 单权威：条目可见性已按 DB 行归属校验（get space_id），
        # vault 只存材料，存量 sidecar 不再否决。
        raw = self.vault.get(ref) if ref else None
        if not raw:
            self._mark_invalid(service_id, "refresh_failed", actor, "no_credential_in_vault")
            raise TokenRefreshError(f"连接 {service_id} 凭据缺失，无法取 token")
        try:
            token = json.loads(raw)
        except (TypeError, ValueError):
            self._mark_invalid(service_id, "refresh_failed", actor, "credential_not_json")
            raise TokenRefreshError(f"连接 {service_id} 凭据损坏，无法取 token")
        if not isinstance(token, dict):
            self._mark_invalid(service_id, "refresh_failed", actor, "credential_not_json")
            raise TokenRefreshError(f"连接 {service_id} 凭据损坏，无法取 token")
        access = token_text_or_none(token.get("access_token")) or ""
        expires_at = token.get("expires_at")
        # expiry-check-d: stored expiry judged within the
        # OAuth expires_in window (expiry_value sole
        # authority); huge finite / numeric-text epochs read
        # expired, never a never-expiring access token.
        from src.common.expiry_value import (
            MAX_EXPIRES_IN_SECONDS, expires_at_within_or_none)
        if expires_at is None:
            expires_at_f = None
        else:
            expires_at_f = expires_at_within_or_none(
                expires_at, time.time(), MAX_EXPIRES_IN_SECONDS)
            if expires_at_f is None:
                expires_at_f = 0.0  # 畸形过期按已过期，不走不过期口径
        meta = PROVIDERS.get(service_id, {})
        if access and expires_at_f is not None and expires_at_f > time.time() + 60:
            return access
        refresh = token_text_or_none(token.get("refresh_token")) or ""
        if access and expires_at_f is None and not refresh and meta.get("token_non_expiring"):
            # GitHub OAuth App 的 token 默认不过期、无 refresh_token：无
            # expires_at 即“不过期”，直接返回，不判过期、不置 invalid。
            # Gmail/Google 路无此标志，行为不动（无 expires_at 仍按过期处理）。
            return access
        if not refresh:
            self._mark_invalid(service_id, "refresh_failed", actor, "no_refresh_token")
            raise TokenRefreshError(f"连接 {service_id} access token 已过期且无 refresh_token，请重新授权")
        payload = {"grant_type": "refresh_token", "refresh_token": refresh, "client_id": os.environ.get(meta.get("client_id_env", ""), ""), "client_secret": os.environ.get(meta.get("client_secret_env", ""), "")}
        try:
            new_token = token_exchange(payload) if token_exchange else self._default_token_exchange(meta["token_url"], payload)
        except Exception:
            self._mark_invalid(service_id, "refresh_failed", actor, "exchange_error")
            raise TokenRefreshError(
                f"连接 {service_id} refresh 换新失败") from None
        if not isinstance(new_token, dict) or token_text_or_none(
                new_token.get("access_token")) is None:
            self._mark_invalid(service_id, "refresh_failed", actor, "exchange_no_access_token")
            raise TokenRefreshError(f"连接 {service_id} refresh 换新失败：响应无 access_token")
        merged = dict(new_token)
        merged["access_token"] = token_text_or_none(
            new_token.get("access_token"))
        if token_text_or_none(merged.get("refresh_token")) is None:
            merged["refresh_token"] = refresh
        from src.common.expiry_value import apply_expires_in
        apply_expires_in(merged, time.time())
        self._vault_set(ref, json.dumps(merged))  # refresh 保留归属
        return merged["access_token"]

    def owner_access_token(self, service_id: str, *, token_exchange: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None, actor: str = "owner", space_id: Optional[str] = None) -> str:
        """owner 上下文取 token 入口（供网关 /gmail/* 等端点用，非 Bot）。

        校验 status == connected → 调 valid_access_token 拿有效 token →
        记审计（只记服务与时间，不记 token 内容）。Bot 可见名单校验不动，
        Bot 仍走 credential_for_bot。
        """
        service_id = service_id_or_none(service_id) or "invalid"
        entry = self.get(service_id, space_id=space_id)
        if entry is None or entry["status"] != "connected":
            raise TokenRefreshError(f"连接 {service_id} 未处于已连接状态，无有效 token")
        token = self.valid_access_token(service_id, token_exchange=token_exchange, actor=actor, space_id=space_id)
        with self._lock, self._conn() as c:
            self._audit(c, service_id, "owner_token_used", actor, "")
        return token

    # ---- OAuth 授权码流（GitHub / Google，不收密码） ----

    def begin_oauth(self, service_id: str, *, redirect_uri: str, client_id: str = "", scopes: Optional[List[str]] = None, state_ttl: float = 600.0, space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None, owners=None) -> Dict[str, Any]:
        service_id = _judged_service_id(service_id)
        # pkce-check-b: exact judged redirect -- a subclass
        # startswith() lie rode javascript: into the URL.
        judged_redirect = authorize_redirect_or_none(redirect_uri)
        if judged_redirect is None:
            raise ValueError("invalid redirect_uri")
        redirect_uri = judged_redirect
        if scopes is not None:
            scopes = string_list(scopes, "scopes")
        meta = PROVIDERS.get(service_id)
        if not meta or meta.get("auth_method") != "oauth_authorization_code":
            raise ValueError(f"{service_id} 不是 OAuth 连接")
        # 96目录审计: x 条目缺 authorize_url/client_id_env 等 OAuth 配置,
        # 配置不完整如实拒绝(未接入),不得 KeyError 漏成 500 冒充可连接。
        if not meta.get("authorize_url") or not meta.get("client_id_env"):
            raise ValueError(f"{service_id} 的 OAuth 尚未接入（配置不完整），无法发起授权")
        from src.common.oauth_value import client_id_or_none
        if client_id and client_id_or_none(client_id) is None:
            raise ValueError("invalid client_id")
        cid = client_id_or_none(client_id) or client_id_or_none(
            os.environ.get(meta["client_id_env"], ""))
        if not cid:
            raise ValueError(f"未配置 {meta['client_id_env']}，无法发起 OAuth（不收密码、无后门）")
        # 归属在发起时绑定进 pending，callback 不得临时改绑
        ownership = _ownership_from_kwargs(space_id, company_id, agent_id, owners=owners)
        state = secrets.token_urlsafe(24)
        use_scopes = scopes or meta["default_scopes"]
        # pkce-check: PKCE S256 on every authorization-code flow;
        # verifier stays in memory pending, never returned/logged.
        verifier = generate_code_verifier()
        self._states[state] = {"service_id": service_id, "redirect_uri": redirect_uri, "scopes": list(use_scopes), "expires": time.time() + state_ttl_seconds(state_ttl), "ownership": ownership, "code_verifier": verifier}
        params = {"client_id": cid, "redirect_uri": redirect_uri, "state": state, "scope": " ".join(use_scopes), "response_type": "code", "access_type": "offline", "code_challenge": code_challenge_s256(verifier), "code_challenge_method": "S256"}
        # Google 只在首次授权或强制 re-consent 时才返 refresh_token：
        # accounts.google.com 一路强制 prompt=consent，否则用户此前授过权
        # 就拿不到 refresh_token，长期续期无从谈起。只改 Google 一路
        # （google-drive 同样受益），github 不动。
        if urllib.parse.urlparse(meta["authorize_url"]).hostname == "accounts.google.com":
            params["prompt"] = "consent"
        return {"authorize_url": meta["authorize_url"] + "?" + urllib.parse.urlencode(params), "state": state, "scopes": list(use_scopes)}

    def handle_oauth_callback(self, service_id: str, *, code: str, state: str, token_exchange: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None, visible_bots: Optional[List[str]] = None, actor: str = "", space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None) -> Dict[str, Any]:
        if service_id_or_none(service_id) is None \
                or token_text_or_none(code) is None \
                or token_text_or_none(state) is None:
            raise OAuthStateError("state 校验失败或已过期（fail-closed）")
        if visible_bots is not None:
            visible_bots = string_list(visible_bots, "visible_bots")
        pending = self._states.pop(state, None)
        if type(pending) is not dict:
            pending = None
        from src.common.expiry import epoch_expired

        # pkce-check-b: tampered pending (missing keys) fails
        # closed, never KeyError crash.
        if pending is None or pending.get("service_id") != service_id \
                or epoch_expired(pending.get("expires")):
            raise OAuthStateError("state 校验失败或已过期（fail-closed）")
        # 回调携带归属仅作一致性核对，与发起不一致即拒绝
        claimed = _ownership_from_kwargs(space_id, company_id, agent_id, check_exists=False)
        bound = pending.get("ownership", _PRESERVE)
        if claimed is not _PRESERVE and claimed != bound:
            raise OAuthStateError("回调归属与发起授权时不一致，已拒绝，请重新发起。")
        if bound is not _PRESERVE:
            # pending Space 发起后被删：换 token 前拒绝，零落库
            # （不先写 vault 再在 upsert 发现假绑定）。
            try:
                _assert_ownership_space(bound)
            except LookupError as exc:
                if str(exc) == "agent_not_found":
                    raise OAuthStateError(
                        "发起授权时绑定的员工已不存在或已迁出该 Space，连接未保存，请重新发起。") from None
                raise OAuthStateError(
                    "发起授权时绑定的 Space 已不存在，连接未保存，请重新发起。") from None
            except Exception as exc:
                from src.company_space import IsolationError
                if isinstance(exc, IsolationError):
                    raise OAuthStateError(
                        "发起授权时绑定的归属已不一致，连接未保存，请重新发起。") from None
                raise
        meta = PROVIDERS[service_id]
        verifier = verifier_or_none(pending.get("code_verifier"))
        if verifier is None:
            raise OAuthStateError("授权缺少 PKCE verifier，已拒绝降级兑换，请重新发起。")
        payload = {"code": code, "redirect_uri": authorize_redirect_or_none(pending.get("redirect_uri")) or "", "grant_type": "authorization_code", "client_id": os.environ.get(meta["client_id_env"], ""), "client_secret": os.environ.get(meta["client_secret_env"], ""), "code_verifier": verifier}
        token = token_exchange(payload) if token_exchange else self._default_token_exchange(meta["token_url"], payload)
        if not isinstance(token, dict) or token_text_or_none(
                token.get("access_token")) is None:
            raise OAuthStateError("换 token 失败：响应无 access_token")
        token = dict(token)
        token["access_token"] = token_text_or_none(token.get("access_token"))
        if "refresh_token" in token and token_text_or_none(
                token.get("refresh_token")) is None:
            token.pop("refresh_token", None)
        from src.common.expiry_value import apply_expires_in
        apply_expires_in(token, time.time())
        raw_scope = token.get("scope")
        scopes = (raw_scope.replace(",", " ").split()
                  if type(raw_scope) is str else [])
        scopes = string_list_or_none(scopes) or string_list_or_none(
            pending.get("scopes")) or []
        vault_id = vault_id_for(service_id)
        self._vault_set(vault_id, json.dumps(token), ownership=bound)
        return self.upsert_connected(service_id, scopes=scopes, credential_ref=vault_id, visible_bots=visible_bots, actor=actor, ownership=bound)

    @staticmethod
    def _default_token_exchange(token_url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        req = urllib.request.Request(token_url, data=urllib.parse.urlencode(payload).encode(), headers={"Accept": "application/json"}, method="POST")
        with credential_safe_urlopen(req, timeout=20, same_origin_only=True) as resp:  # noqa: S310 - provider token_url from static PROVIDERS
            return json.loads(resp.read(65536).decode())

    # ---- WordPress：应用密码/站点令牌（复用 wordpress_adapter 口径） ----

    def connect_wordpress(self, *, site_url: str, username: str, app_password: str, visible_bots: Optional[List[str]] = None, actor: str = "", validator: Optional[Callable[[str, str, str], Optional[bool]]] = None, space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None, owners=None) -> Dict[str, Any]:
        ownership = _ownership_from_kwargs(space_id, company_id, agent_id, owners=owners)
        if not isinstance(site_url, str) or len(site_url) > 2048 \
                or not site_url.strip().startswith(HTTP_SCHEME_PREFIXES) \
                or credential_or_none(username, space=True) is None \
                or credential_or_none(app_password) is None:
            raise ValueError("WordPress 连接参数无效")
        check = validator if validator is not None else _default_wordpress_validator
        verdict = check(site_url, username, app_password)
        if verdict is False:
            raise ValueError("WordPress 凭据校验失败（/wp-json/wp/v2/users/me 未通过）")
        vault_id = vault_id_for("wordpress")
        self._vault_set(vault_id, json.dumps({"site_url": site_url, "username": username, "app_password": app_password, "adapter": "WordPressAdapter/BasicAuth-application-password"}), ownership=ownership)
        return self.upsert_connected("wordpress", scopes=PROVIDERS["wordpress"]["default_scopes"], credential_ref=vault_id, visible_bots=visible_bots, actor=actor, ownership=ownership, status="connected" if verdict is True else "saved_unverified")

    # ---- Notion：内部 Integration secret token（API Key 型，不走 OAuth） ----

    def connect_notion(self, *, token: str, visible_bots: Optional[List[str]] = None, actor: str = "", validator: Optional[Callable[[str], bool]] = None, space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None, owners=None) -> Dict[str, Any]:
        """存 Notion Integration token 并置已连接。

        token 存 vault ``connctr/notion``，格式与 GitHub 同款
        ``{"access_token": token}`` JSON——``valid_access_token`` /
        ``access_token_for_bot`` 既有入口直接可用；Notion token 默认
        不过期（只可撤销），provider 标 ``token_non_expiring``。
        validator 默认走适配器 ``connect()``（GET users/me）实测；
        测试可注入假 validator。校验失败抛 ValueError，不存 token。
        """
        ownership = _ownership_from_kwargs(space_id, company_id, agent_id, owners=owners)
        token = token_text_or_none(token) or ""
        if not token:
            raise ValueError("Notion token 为空：请先在 Notion 里建一个内部 Integration，复制它的 secret token（ntn_…，只显示一次）。")
        check = validator if validator is not None else _default_notion_validator
        if check(token) is not True:
            raise ValueError("Notion token 校验失败（GET users/me 未通过）：请确认 token 复制完整、Integration 仍有效。")
        vault_id = vault_id_for("notion")
        self._vault_set(vault_id, json.dumps({"access_token": token, "adapter": "NotionAdapter/Bearer-internal-integration"}), ownership=ownership)
        return self.upsert_connected("notion", scopes=PROVIDERS["notion"]["default_scopes"], credential_ref=vault_id, visible_bots=visible_bots, actor=actor, ownership=ownership)
    # ---- Slack：Bot Token + Signing Secret（不走 OAuth、不走环境变量） ----

    def connect_slack(self, *, bot_token: str, signing_secret: str, visible_bots: Optional[List[str]] = None, actor: str = "", validator: Optional[Callable[[str], Optional[bool]]] = None, space_id: Optional[str] = None, company_id: Optional[str] = None, agent_id: Optional[str] = None, owners=None) -> Dict[str, Any]:
        ownership = _ownership_from_kwargs(space_id, company_id, agent_id, owners=owners)
        bot_token = token_text_or_none(bot_token) or ""
        signing_secret = token_text_or_none(signing_secret) or ""
        if not bot_token.startswith("xoxb-"):
            raise ValueError("Slack Bot Token 须以 xoxb- 开头（Slack App → OAuth & Permissions → Bot User OAuth Token）")
        if not signing_secret:
            raise ValueError("Slack Signing Secret 不能为空（Slack App → Basic Information → Signing Secret）")
        # 格式对（xoxb-）不等于已连接：auth.test 真验通过才
        # connected；明确拒绝不保存；无法确认标已保存待验证。
        check = validator if validator is not None else _default_slack_validator
        verdict = check(bot_token)
        if verdict is False:
            raise ValueError("Slack Bot Token 上游校验失败（auth.test 未通过），未保存")
        vault_id = vault_id_for("slack")
        self._vault_set(vault_id, json.dumps({"access_token": bot_token, "signing_secret": signing_secret, "adapter": "SlackAdapter/Bearer-bot-token"}), ownership=ownership)
        return self.upsert_connected("slack", scopes=PROVIDERS["slack"]["default_scopes"], credential_ref=vault_id, visible_bots=visible_bots, actor=actor, ownership=ownership, status="connected" if verdict is True else "saved_unverified")

    def slack_credentials(self, space_id: Optional[str] = None) -> Optional[Dict[str, str]]:
        """服务端取 Slack 双凭据（Bot Token + Signing Secret）：供网关发消息与
        入站验签用；未连接或 vault 损坏时返回 None，不抛错、不编数据。"""
        entry = self.get("slack", space_id=space_id)
        if entry is None or entry.get("status") != "connected":
            return None
        try:
            # B14 单权威：DB 行归属已校验，vault 只存材料。
            raw = self.vault.get(vault_id_for("slack"))
            stored = json.loads(raw or "")
        except Exception:
            return None
        if not isinstance(stored, dict):
            return None
        token = token_text_or_none(stored.get("access_token")) or ""
        secret = token_text_or_none(stored.get("signing_secret")) or ""
        if not token or not secret:
            return None
        return {"bot_token": token, "signing_secret": secret}
