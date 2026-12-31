"""连接应用中心后端（2026-12-17 任务书后端线）。

在既有连接中心（``connection_center.ConnectionCenter``）之上补齐，
不重建、不建第二套 Secret Store / RBAC / Approval / Audit：

* 同一 DB 文件加表（账号/授权/健康/撤销指纹），审计复用
  ``connection_audit`` 表；凭据只进既有 vault（SecretStore），
  DB 永不见明文，只存 ``credential_ref`` 与不可逆指纹。
* 九种连接状态：not_connected / pending_authorization /
  saved_unverified（已保存待验证）/ connected / degraded / expired /
  invalid / revoked / disabled。connected 只能由真实上游验证成功
  置位（OAuth 换 token 成功、API Key 上游校验通过、健康检查
  upstream probe 成功）；任意非空 Key 只保存为 saved_unverified，
  本地健康检查不冒充上游探活、不升 connected。
* 多账号：同一 service 可有多个独立账号（各自 label/凭据/归属/
  授权/撤销），旧单账号条目（connections 表）原样保留不动。
* 撤销后旧凭证拒绝：撤销时记录凭据指纹（sha256，不可逆）；
  同一旧凭证重新连接被拒；vault 被手工塞回旧凭证时，取用路径
  指纹命中撤销表同样拒绝并记异常（防重放）。
* 三级权限后端执行（fail-closed，默认拒绝）：
  L1 用户账号（账号 owner_principal，他人不可见不可用，根账号除外）；
  L2 Space 授权（账号绑定 Space 或显式 space grant，含
  read/write 上限天花板；跨 Space 无授权即拒；员工须属该 Space）；
  L3 员工工具（tool grant：Read/Write 访问级 × 四种策略
  allow / ask_each_time / read_only / deny）。
  ask_each_time 与审批轴要求批准时经既有 permission_center
  建/复用 Hughes 审批单，批准后同参重试消费一次性批准放行；
  注入 permission_service 时叠加其 evaluate（权限轴/审批档位/
  敏感恒问/保留边界），require_permission_center 的执行面
  （Activepieces piece）未注入即拒绝，不许绕过授权直执行。
* 健康检查与异常中心：本地凭据探活（存在/过期/撤销指纹，不冒充
  上游网络探活；可注入真实 probe），失败转 degraded/expired/invalid
  并开异常单，恢复自动关单；异常中心聚合待处理账号+未关异常单。
* 员工不读 Token：HTTP 面只回授权裁定，永不回凭证明文；
  ``credential_for_tool`` 仅供服务端 Runtime 内部取用。
"""
from __future__ import annotations

from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    authorize_redirect_or_none, verifier_or_none)
from src.common.redirect_guard import credential_safe_urlopen

import hashlib
import json
import os
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional

from .connection_center import (
    PROVIDERS, ConnectionCenter, OAuthStateError, oauth_available)
from src.common.grant_value import (
    actor_or_none, enum_or_none, grant_id_or_none,
    grant_ids_or_none, stored_enabled, true_flag)
from src.common.integration_value import (
    approval_request_out, credential_doc_or_none, credential_or_none,
    credential_ref_or_none, detail_text, display_text_or,
    incident_id_or_none, permission_verdict_or_none,
    probe_result_or_none, service_id_or_none, status_count,
    status_moment_or_none, stored_string_list, string_list,
    string_list_or_none, token_text_or_none)
from src.common.sqlite_store import SqlitePathConnectMixin

#: 九种连接状态（顺序即 UI 三区归类参考）
ACCOUNT_STATUSES = (
    "not_connected",        # 未连接
    "pending_authorization",  # 待授权（OAuth 已发起未完成）
    "saved_unverified",     # 已保存待验证（凭据已存，未经上游验证）
    "connected",            # 已连接（上游验证成功）
    "degraded",             # 异常降级（健康检查失败，凭据仍在）
    "expired",              # 已过期
    "invalid",              # 凭证无效
    "revoked",              # 已撤销
    "disabled",             # 已停用（凭据保留，取用拒绝）
)
#: 后端状态中文标签（前端只展示，不自创口径）
ACCOUNT_STATUS_LABELS = {
    "not_connected": "未连接",
    "pending_authorization": "待授权",
    "saved_unverified": "已保存待验证",
    "connected": "已连接（已验证）",
    "degraded": "异常降级",
    "expired": "已过期",
    "invalid": "凭证无效",
    "revoked": "已撤销",
    "disabled": "已停用",
}
#: 有已知上游验证端点的服务（API Key 路径可真验后 connected）。
#: 其余服务（wordpress 需站点+用户名、whatsapp 需 Twilio
#: SID+Token 成对、目录内未知服务等）无单 Key 验证能力，
#: 一律 saved_unverified，如实标注待验证。
UPSTREAM_VERIFIABLE_SERVICES = (
    "notion", "slack", "github", "telegram", "x",
    "google-drive", "gmail",
)
# needs-attention 状态集判定唯一权威 TS 核心
# sidecar/src/connect-apps-summary.ts（dual127 A），此处不留副本。
#: 无凭据本地运行时连接（Activepieces piece 等本机子进程面）：
#: connected 只由运行时探活（版本锁/可执行）置位，不存假凭据。
LOCAL_RUNTIME_AUTH = "local_runtime"
ACCESS_LEVELS = ("read", "write")
SPACE_MAX_ACCESS = ("none", "read", "write")
#: 工具级四种策略
TOOL_POLICIES = ("allow", "ask_each_time", "read_only", "deny")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS connection_accounts (
  account_id TEXT PRIMARY KEY,
  service_id TEXT NOT NULL,
  label TEXT NOT NULL DEFAULT '',
  owner_principal TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'not_connected',
  auth_method TEXT NOT NULL DEFAULT '',
  credential_ref TEXT,
  credential_fingerprint TEXT,
  scopes TEXT NOT NULL DEFAULT '[]',
  space_id TEXT, company_id TEXT,
  generation INTEGER NOT NULL DEFAULT 1,
  created_at REAL NOT NULL, updated_at REAL NOT NULL,
  connected_at REAL, last_used_at REAL,
  last_health_at REAL, health_detail TEXT NOT NULL DEFAULT '',
  revoked_at REAL, pre_disabled_status TEXT
);
CREATE INDEX IF NOT EXISTS idx_conn_accounts_service
  ON connection_accounts(service_id);
CREATE INDEX IF NOT EXISTS idx_conn_accounts_owner
  ON connection_accounts(owner_principal);
CREATE INDEX IF NOT EXISTS idx_conn_accounts_space
  ON connection_accounts(space_id);
CREATE TABLE IF NOT EXISTS connection_space_grants (
  account_id TEXT NOT NULL, space_id TEXT NOT NULL,
  company_id TEXT, max_access TEXT NOT NULL DEFAULT 'read',
  enabled INTEGER NOT NULL DEFAULT 1,
  granted_by TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL,
  PRIMARY KEY (account_id, space_id)
);
CREATE TABLE IF NOT EXISTS connection_tool_grants (
  account_id TEXT NOT NULL, agent_id TEXT NOT NULL,
  tool_id TEXT NOT NULL,
  access TEXT NOT NULL DEFAULT 'read',
  policy TEXT NOT NULL DEFAULT 'allow',
  granted_by TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL,
  PRIMARY KEY (account_id, agent_id, tool_id)
);
CREATE TABLE IF NOT EXISTS connection_revoked_credentials (
  fingerprint TEXT PRIMARY KEY,
  service_id TEXT NOT NULL, account_id TEXT NOT NULL DEFAULT '',
  revoked_at REAL NOT NULL, actor TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS connection_health_incidents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id TEXT NOT NULL, kind TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open',
  opened_at REAL NOT NULL, resolved_at REAL,
  ack_by TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS connection_oauth_pending (
  state_hash TEXT PRIMARY KEY,
  account_id TEXT NOT NULL, service_id TEXT NOT NULL,
  redirect_uri TEXT NOT NULL, scopes TEXT NOT NULL DEFAULT '[]',
  expires_at REAL NOT NULL, created_at REAL NOT NULL
);
"""


def _pkce_vault_key(state_hash: str) -> str:
    """Pending PKCE verifier lives in the vault, never DB plaintext.

    64-bit prefix only: a 32-hex tail still randomly reads
    secret-shaped to the vault-name judge (~0.15% measured,
    CI 53033426177), which made begin_oauth fail at random;
    16 hex measured 0/2000 and pending-state collision risk
    at 64 bits is negligible.
    """
    return f"connctr/oauth-pkce/{state_hash[:16]}"


class ConnectAppsError(Exception):
    code = "connect_apps_error"


class AccountNotFoundError(ConnectAppsError, LookupError):
    code = "account_not_found"


class RevokedCredentialError(ConnectAppsError, PermissionError):
    code = "revoked_credential_rejected"


class ToolNotAuthorizedError(ConnectAppsError, PermissionError):
    code = "tool_not_authorized"

    def __init__(self, decision: Dict[str, Any]):
        super().__init__(decision.get("reason") or "工具未获授权")
        self.decision = decision


def credential_fingerprint(service_id: str, material: str) -> str:
    """不可逆指纹：只用于撤销后拒绝同一旧凭证，不可还原明文。"""
    if type(service_id) is not str or type(material) is not str:
        raise ValueError("invalid credential material")
    return hashlib.sha256(
        f"{service_id}\x00{material}".encode("utf-8")).hexdigest()


def _material_from_stored(raw: str) -> str:
    if type(raw) is not str:
        return ""
    from src.common.atomic_value import strict_json_loads
    ok, doc = strict_json_loads(raw)
    if ok and type(doc) is dict:
        parts = [doc.get(k) for k in
                 ("access_token", "refresh_token", "api_key",
                  "app_password", "bot_token", "account_sid",
                  "auth_token")]
        joined = "\x00".join(
            p for p in parts if type(p) is str and p)
        return joined
    return raw


def verify_api_key_upstream(service_id: str,
                            api_key: str) -> Optional[bool]:
    """真实上游校验单 Key：True=上游确认有效，False=上游明确拒绝
    （401/403 类），None=无验证能力或网络/上游异常无法确认
    （只能标已保存待验证，绝不冒充 connected）。"""
    if service_id_or_none(service_id) is None \
            or credential_or_none(api_key, space=True) is None:
        return None
    bearer = {"Authorization": f"Bearer {api_key}"}
    if service_id == "notion":
        req = urllib.request.Request(
            "https://api.notion.com/v1/users/me",
            headers={**bearer, "Notion-Version": "2022-06-28"})
    elif service_id == "slack":
        req = urllib.request.Request(
            "https://slack.com/api/auth.test", data=b"",
            headers=bearer, method="POST")
    elif service_id == "github":
        req = urllib.request.Request(
            "https://api.github.com/user",
            headers={**bearer, "Accept": "application/vnd.github+json"})
    elif service_id == "telegram":
        req = urllib.request.Request(
            "https://api.telegram.org/bot"
            + urllib.parse.quote(api_key, safe="") + "/getMe")
    elif service_id == "x":
        req = urllib.request.Request(
            "https://api.twitter.com/2/users/me", headers=bearer)
    elif service_id in ("google-drive", "gmail"):
        req = urllib.request.Request(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers=bearer)
    else:
        return None  # 无单 Key 上游验证能力
    try:
        with credential_safe_urlopen(req, timeout=8) as resp:
            body = resp.read(65536)
            if resp.status != 200:
                return None
    except urllib.error.HTTPError as exc:
        return False if exc.code in (400, 401, 403, 404) else None
    except Exception:
        return None  # 网络不通无法确认，不判无效也不冒充已连接
    if service_id in ("slack", "telegram"):
        from src.common.atomic_value import strict_json_loads
        try:
            text = (body or b"{}").decode("utf-8")
        except UnicodeDecodeError:
            return None
        ok, doc = strict_json_loads(text)
        if not ok or type(doc) is not dict:
            return None
        return doc.get("ok") is True
    return True


def _default_space_validator(meta: Dict[str, Any], owners=None) -> None:
    from src.company_space import assert_ownership_space_exists
    assert_ownership_space_exists(meta, owners=owners)


def _default_agent_in_space(agent_id: str, space_id: str) -> bool:
    try:
        from src.company_space import JARVIS_AGENT_ID, resolve_bot_space
        if str(agent_id or "").strip() == JARVIS_AGENT_ID:
            return True  # 本体归属全部空间（与 space_guard 同口径）
        return resolve_bot_space(agent_id) == space_id
    except Exception:
        return False


class ConnectAppsService(SqlitePathConnectMixin):
    """多账号连接 + 三级权限 + 健康/异常。复用 ConnectionCenter 的
    DB 路径、vault 与审计表；旧单账号 API 完全不动。"""

    def __init__(self, center: ConnectionCenter, *,
                 space_validator: Optional[Callable] = None,
                 agent_in_space: Optional[Callable[[str, str], bool]] = None,
                 permission_service: Any = None,
                 upstream_verifier: Optional[Callable] = None) -> None:
        self.center = center
        self.path = center.path
        self._space_validator = space_validator or _default_space_validator
        self._agent_in_space = agent_in_space or _default_agent_in_space
        self._permission_service = permission_service
        # 上游验证注入点（测试假上游）；默认走真实端点校验。
        self._upstream_verifier = upstream_verifier or verify_api_key_upstream
        with self._conn() as c:
            c.executescript(_SCHEMA)
            cols = {r[1] for r in c.execute(
                "PRAGMA table_info(connection_accounts)")}
            if "pre_disabled_status" not in cols:
                c.execute(
                    "ALTER TABLE connection_accounts"
                    " ADD COLUMN pre_disabled_status TEXT")

    # -- 基础 ---------------------------------------------------------

    @property
    def vault(self) -> Any:
        return self.center.vault

    def _audit(self, c, account_id, action, actor="", detail=""):
        # 复用既有 connection_audit（service_id 列存 account 坐标，
        # detail 带 service 前缀可检索；不建第二套审计）
        c.execute(
            "INSERT INTO connection_audit(service_id,action,actor,detail,at)"
            " VALUES(?,?,?,?,?)",
            (f"account:{display_text_or(account_id)}",
             display_text_or(action), display_text_or(actor),
             detail_text(detail), time.time()))

    def audit_log(self, account_id: str = "") -> List[Dict[str, Any]]:
        judged = display_text_or(account_id)
        key = f"account:{judged}" if judged else ""
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM connection_audit WHERE service_id LIKE"
                " 'account:%' AND (?='' OR service_id=?)"
                " ORDER BY id DESC LIMIT 1000",
                (key, key)).fetchall()
        return [{
            "id": status_count(r["id"]) if "id" in r.keys() else 0,
            "service_id": display_text_or(r["service_id"]),
            "action": display_text_or(r["action"]),
            "actor": display_text_or(r["actor"]),
            "detail": detail_text(r["detail"]),
            "at": status_moment_or_none(r["at"]),
        } for r in rows]

    @staticmethod
    def _out(row) -> Dict[str, Any]:
        def get(k):
            try:
                return row[k]
            except Exception:
                return None
        service = service_id_or_none(get("service_id")) or ""
        status = get("status")
        if type(status) is not str or status not in ACCOUNT_STATUSES:
            status = "invalid"
        ref = credential_ref_or_none(get("credential_ref"))
        return {
            "account_id": display_text_or(get("account_id")),
            "service_id": service,
            "display_name": PROVIDERS.get(
                service, {}).get("display_name", service),
            "label": display_text_or(get("label"), service),
            "owner_principal": display_text_or(get("owner_principal")),
            "status": status,
            "status_label": ACCOUNT_STATUS_LABELS.get(status, status),
            "verified": status == "connected",
            "upstream_verifiable": service in UPSTREAM_VERIFIABLE_SERVICES,
            "oauth_available": oauth_available(service) if service else False,
            "connect_kind": (
                service if service in ("wordpress", "slack", "whatsapp")
                else "oauth" if service and oauth_available(service)
                else "key"),
            "auth_method": display_text_or(get("auth_method")),
            "credential_ref": ref,
            "has_credential": ref is not None,
            "scopes": stored_string_list(get("scopes")),
            "default_scopes": string_list_or_none(list(PROVIDERS.get(
                service, {}).get("default_scopes") or [])) or [],
            "space_id": display_text_or(get("space_id")) or None,
            "company_id": display_text_or(get("company_id")) or None,
            "generation": status_count(get("generation")) or 1,
            "created_at": status_moment_or_none(get("created_at")),
            "updated_at": status_moment_or_none(get("updated_at")),
            "connected_at": status_moment_or_none(get("connected_at")),
            "last_used_at": status_moment_or_none(get("last_used_at")),
            "last_health_at": status_moment_or_none(get("last_health_at")),
            "health_detail": detail_text(get("health_detail")),
            "revoked_at": status_moment_or_none(get("revoked_at")),
        }

    def _row(self, account_id: str) -> Optional[sqlite3.Row]:
        with self._conn() as c:
            return c.execute(
                "SELECT * FROM connection_accounts WHERE account_id=?",
                (account_id,)).fetchone()

    def _require(self, account_id: str) -> Dict[str, Any]:
        row = self._row(account_id)
        if row is None:
            raise AccountNotFoundError("没有连接账号")
        return self._out(row)

    def _set_status(self, c, account_id, status, **fields):
        assert status in ACCOUNT_STATUSES, status
        sets = ["status=?", "updated_at=?"]
        vals: List[Any] = [status, time.time()]
        for k, v in fields.items():
            sets.append(f"{k}=?")
            vals.append(v)
        vals.append(account_id)
        c.execute(
            f"UPDATE connection_accounts SET {','.join(sets)}"
            " WHERE account_id=?", vals)

    def _validate_space(self, space_id, company_id, owners=None):
        if space_id:
            self._space_validator(
                {"space_id": space_id, "company_id": company_id},
                owners=owners)
        elif company_id:
            raise ValueError("company_id 必须与 space_id 一起绑定")

    def _is_revoked_fingerprint(self, fingerprint: str) -> bool:
        if not fingerprint:
            return False
        with self._conn() as c:
            row = c.execute(
                "SELECT 1 FROM connection_revoked_credentials"
                " WHERE fingerprint=?", (fingerprint,)).fetchone()
        return row is not None

    # -- 账号 CRUD / 多账号 -------------------------------------------
    def create_account(self, service_id: str, *, label: str = "",
                       owner_principal: str = "",
                       space_id: Optional[str] = None,
                       company_id: Optional[str] = None,
                       auth_method: str = "", actor: str = "",
                       owners=None) -> Dict[str, Any]:
        judged_service = service_id_or_none(service_id)
        if judged_service is None:
            raise ValueError("service_id 不能为空")
        service_id = judged_service
        for _v in (space_id, company_id):
            if _v is not None and display_text_or(_v) != _v:
                raise ValueError("invalid space/company id")
        if display_text_or(owner_principal) != (owner_principal or ""):
            raise ValueError("invalid owner_principal")
        if auth_method and display_text_or(auth_method) != auth_method:
            raise ValueError("invalid auth_method")
        self._validate_space(space_id, company_id, owners=owners)
        label = display_text_or(label) or service_id
        if type(label) is not str:
            raise ValueError("invalid label")
        with self._conn() as c:
            dup = c.execute(
                "SELECT account_id FROM connection_accounts"
                " WHERE service_id=? AND owner_principal=? AND label=?"
                " AND COALESCE(space_id,'')=COALESCE(?,'')"
                " AND status!='revoked'",
                (service_id, owner_principal, label, space_id)).fetchone()
            if dup:
                raise ValueError(
                    f"同服务同归属下已有同名账号「{label}」，请换个名称")
            account_id = uuid.uuid4().hex
            now = time.time()
            meta = PROVIDERS.get(service_id, {})
            c.execute(
                "INSERT INTO connection_accounts(account_id,service_id,"
                "label,owner_principal,status,auth_method,space_id,"
                "company_id,created_at,updated_at)"
                " VALUES(?,?,?,?,'not_connected',?,?,?,?,?)",
                (account_id, service_id, label, owner_principal,
                 auth_method or meta.get("auth_method", ""),
                 space_id, company_id, now, now))
            self._audit(c, account_id, "account_created", actor or owner_principal,
                        f"service={service_id} space={space_id or 'global'}")
        return self._require(account_id)

    def get_account(self, account_id: str, *,
                    owner_principal: Optional[str] = None,
                    is_root: bool = False) -> Optional[Dict[str, Any]]:
        row = self._row(account_id)
        if row is None:
            return None
        out = self._out(row)
        # L1：他人账号不可见（中性 None，不泄漏存在性）
        if (owner_principal is not None and is_root is not True
                and out["owner_principal"] != owner_principal):
            return None
        return out

    def list_accounts(self, *, service_id: Optional[str] = None,
                      status: Optional[str] = None,
                      owner_principal: Optional[str] = None,
                      is_root: bool = False,
                      space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if space_id is not None:
            space_id = grant_id_or_none(space_id)
            if space_id is None:
                return []
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM connection_accounts ORDER BY created_at,"
                " account_id LIMIT 10000").fetchall()
            grants = {}
            if space_id:
                # Only a live grant (enabled, read/write ceiling)
                # makes an account visible in another Space; a
                # disabled / none / tampered grant row must not
                # leak it across Spaces (grant-check-e 20261227).
                grants = {
                    r["account_id"]: dict(r) for r in c.execute(
                        "SELECT * FROM connection_space_grants"
                        " WHERE space_id=? LIMIT 10000",
                        (space_id,)).fetchall()
                    if stored_enabled(r["enabled"])
                    and enum_or_none(r["max_access"],
                                     SPACE_MAX_ACCESS)
                    in ("read", "write")}
        out = []
        for row in rows:
            item = self._out(row)
            if service_id and item["service_id"] != service_id:
                continue
            if status and item["status"] != status:
                continue
            if (owner_principal is not None and is_root is not True
                    and item["owner_principal"] != owner_principal):
                continue
            if space_id:
                # 多公司 Space 隔离：本 Space 绑定或有显式授权才可见；
                # 他 Space 账号不可见（global 未绑账号亦不可见，
                # 须显式 space grant 才进该 Space）
                if item["space_id"] != space_id \
                        and item["account_id"] not in grants:
                    continue
            out.append(item)
        return out

    def status_counts(self, **filters) -> Dict[str, int]:
        # 计数判定唯一权威 TS 核心（dual127 A）：九状态零填充+
        # 未知状态首现序追加全归 TS，Python 只抽状态串 facts；
        # 核心不可用 fail-closed 不编造计数。
        from src.dual_engine import connect_apps_summary as _core

        accounts = self.list_accounts(**filters)
        verdict = _core.judge_or_python_error("summary", {
            "statuses": [_core.status_fact(a["status"])
                         for a in accounts]})
        return _core.counts_from_entries(verdict["count_entries"])

    # -- B14 旧单条目迁移 -------------------------------------------
    def migrate_legacy_entries(self, *, actor: str = "migration"
                               ) -> Dict[str, Any]:
        """旧 connections 单条目 -> connection_accounts 多账号。

        等价迁移：凭证材料从旧 ref 复制到账号 ref 并读回校验、
        归属 space/company 原样、visible_bots -> tool grant '*'
        (allow/write，旧可见=可用语义)、status 原样映射
        (connected/saved_unverified；invalid/not_connected 不迁
        不冒充)。幂等：同 service+space 的 legacy 账号已存在即
        跳过。旧条目保留（ui2 旧面未迁前只读投影，不删数据）；
        撤销指纹命中的凭证拒绝迁移并如实计数。
        """
        migrated = skipped = blocked = 0
        details: List[Dict[str, Any]] = []
        with self._conn() as c:
            try:
                rows = c.execute(
                    "SELECT * FROM connections ORDER BY service_id"
                ).fetchall()
            except Exception:
                return {"migrated": 0, "skipped": 0, "blocked": 0,
                        "details": []}
        for row in rows:
            service_id = service_id_or_none(row["service_id"]) or ""
            status = row["status"] if type(row["status"]) is str else ""
            if status not in ("connected", "saved_unverified"):
                skipped += 1
                continue
            label = f"legacy-{service_id}"
            existing = [a for a in self.list_accounts(
                service_id=service_id)
                if a["label"] == label
                and (a["space_id"] or None) == (row["space_id"] or None)
                and a["status"] != "revoked"]
            if existing:
                skipped += 1
                continue
            legacy_ref = row["credential_ref"]
            legacy_ref = credential_ref_or_none(legacy_ref)
            material = self.vault.get(legacy_ref) if legacy_ref else None
            if type(material) is not str or not material:
                blocked += 1
                details.append({"service_id": service_id,
                                "reason": "credential_missing"})
                continue
            fingerprint = credential_fingerprint(
                service_id, _material_from_stored(material))
            if self._is_revoked_fingerprint(fingerprint):
                blocked += 1
                details.append({"service_id": service_id,
                                "reason": "revoked_fingerprint"})
                continue
            account = self.create_account(
                service_id, label=label,
                owner_principal=display_text_or(row["agent_id"]),
                space_id=row["space_id"], company_id=row["company_id"],
                auth_method=display_text_or(row["auth_method"]), actor=actor)
            ref = f"connctr/{service_id}/{account['account_id']}"
            self.vault.set(ref, material)
            if self.vault.get(ref) != material:
                blocked += 1
                details.append({"service_id": service_id,
                                "reason": "vault_verify_failed"})
                continue
            try:
                self.vault.set_ownership(ref, None)
            except (AttributeError, TypeError):
                pass
            with self._conn() as c:
                self._set_status(
                    c, account["account_id"], status,
                    credential_ref=ref,
                    credential_fingerprint=fingerprint,
                    scopes=json.dumps(stored_string_list(row["scopes"])),
                    connected_at=row["connected_at"],
                    health_detail="" if status == "connected"
                    else "saved_unverified_upstream_not_verified")
                self._audit(c, account["account_id"],
                            "legacy_entry_migrated", actor,
                            f"service={service_id} from=connections")
            for bot in stored_string_list(row["visible_bots"]):
                if bot:
                    self.set_tool_grant(
                        account["account_id"], agent_id=bot,
                        tool_id="*", access="write", policy="allow",
                        actor=actor)
            migrated += 1
            details.append({"service_id": service_id,
                            "account_id": account["account_id"]})
        return {"migrated": migrated, "skipped": skipped,
                "blocked": blocked, "details": details}

    def _account_for_service(self, service_id: str,
                             space_id: Optional[str] = None
                             ) -> Optional[Dict[str, Any]]:
        """服务级账号解析（执行面）：connected 优先；给定 space 时
        只认本 Space 绑定或显式 space grant，跨 Space 不可见；
        space_id=None 为 owner 不限域（旧 owner 路径语义）。"""
        candidates = [a for a in self.list_accounts(
            service_id=service_id) if a["status"] == "connected"]
        if space_id is not None:
            scoped = []
            for a in candidates:
                if a["space_id"] == space_id:
                    scoped.append(a)
                else:
                    grant = self._space_grant(a["account_id"], space_id)
                    if grant and stored_enabled(grant["enabled"]) \
                            and enum_or_none(
                                grant["max_access"],
                                SPACE_MAX_ACCESS) in ("read", "write"):
                        scoped.append(a)
            candidates = scoped
        return candidates[0] if candidates else None

    def credential_material_for_service(
            self, service_id: str,
            space_id: Optional[str] = None) -> Optional[str]:
        account = self._account_for_service(service_id, space_id)
        if account is None or not account["credential_ref"]:
            return None
        raw = self.vault.get(account["credential_ref"])
        if type(raw) is not str or not raw:
            return None
        if self._is_revoked_fingerprint(credential_fingerprint(
                account["service_id"], _material_from_stored(raw))):
            return None
        return raw

    def valid_access_token_for_service(
            self, service_id: str, *,
            space_id: Optional[str] = None, actor: str = "owner",
            token_exchange: Optional[Callable] = None) -> str:
        """账号面有效 token（旧 owner_access_token 等价）：过期用
        refresh_token 换新并写回账号 ref；失败置账号 invalid 并
        抛错，绝不静默返回过期 token。"""
        from src.integrations.connection_center import TokenRefreshError
        account = self._account_for_service(service_id, space_id)
        if account is None:
            raise TokenRefreshError(
                f"连接 {service_id} 未处于已连接状态，无有效 token")
        ref = account["credential_ref"]
        raw = self.vault.get(ref) if ref else None
        if not raw:
            raise TokenRefreshError(
                f"连接 {service_id} 凭据缺失，无法取 token")
        try:
            token = json.loads(raw)
        except (TypeError, ValueError):
            token = {"access_token": raw}
        if not isinstance(token, dict):
            raise TokenRefreshError(
                f"连接 {service_id} 凭据损坏，无法取 token")
        access = next((v for k in ("access_token", "api_key", "bot_token")
                       if (v := credential_or_none(token.get(k), space=True))), "")
        expires_at = token.get("expires_at")
        # expiry-check-d: stored expiry judged within the
        # OAuth expires_in window (expiry_value sole
        # authority); huge finite / numeric-text epochs read
        # corrupt, never a never-expiring access token.
        from src.common.expiry_value import (
            MAX_EXPIRES_IN_SECONDS, expires_at_within_or_none)
        expires_f = None
        if expires_at is not None:
            expires_f = expires_at_within_or_none(
                expires_at, time.time(), MAX_EXPIRES_IN_SECONDS)
        if expires_at is not None and expires_f is None:
            self._mark_account_invalid(account, actor,
                                       "corrupt_expires_at")
            raise TokenRefreshError(
                f"连接 {service_id} 凭据过期时间损坏，拒绝取 token，"
                "请重新授权")
        meta = PROVIDERS.get(service_id, {})
        if access and expires_f is not None \
                and expires_f > time.time() + 60:
            return access
        refresh = credential_or_none(token.get("refresh_token"), space=True) or ""
        if access and expires_f is None and not refresh \
                and meta.get("token_non_expiring"):
            return access
        if access and expires_f is None and not refresh \
                and not meta.get("token_url"):
            return access
        if not refresh:
            self._mark_account_invalid(account, actor, "no_refresh_token")
            raise TokenRefreshError(
                f"连接 {service_id} access token 已过期且无 "
                "refresh_token，请重新授权")
        import os as _os
        payload = {"grant_type": "refresh_token",
                   "refresh_token": refresh,
                   "client_id": _os.environ.get(
                       meta.get("client_id_env", ""), ""),
                   "client_secret": _os.environ.get(
                       meta.get("client_secret_env", ""), "")}
        try:
            new_token = token_exchange(payload) if token_exchange \
                else self.center._default_token_exchange(
                    meta["token_url"], payload)
        except Exception as exc:
            self._mark_account_invalid(account, actor, "exchange_error")
            raise TokenRefreshError(
                f"连接 {service_id} refresh 换新失败：{exc}") from exc
        if type(new_token) is not dict \
                or not credential_or_none(new_token.get("access_token"), space=True):
            self._mark_account_invalid(
                account, actor, "exchange_no_access_token")
            raise TokenRefreshError(
                f"连接 {service_id} refresh 换新失败：响应无 access_token")
        merged = dict(new_token)
        merged.setdefault("refresh_token", refresh)
        from src.common.expiry_value import apply_expires_in
        apply_expires_in(merged, time.time())
        self.vault.set(ref, json.dumps(merged))
        return credential_or_none(merged["access_token"], space=True) or ""

    def _mark_account_invalid(self, account, actor, detail):
        with self._conn() as c:
            self._set_status(c, account["account_id"], "invalid",
                             health_detail=detail)
            self._audit(c, account["account_id"], "refresh_failed",
                        actor, detail)

    # -- 连接：API Key / OAuth ----------------------------------------
    def _store_credential(self, account: Dict[str, Any], stored: str,
                          material: str, scopes: List[str],
                          actor: str, *, verified: bool) -> Dict[str, Any]:
        """保存凭据。verified=True（真实上游验证成功）才 connected；
        否则 saved_unverified（已保存待验证），不冒充已连接。"""
        verified = verified is True
        judged_scopes = string_list_or_none(list(scopes)) \
            if type(scopes) in (list, tuple) else None
        if judged_scopes is None or type(stored) is not str \
                or type(material) is not str:
            raise ValueError("invalid credential payload")
        scopes = judged_scopes
        fingerprint = credential_fingerprint(
            account["service_id"], material)
        if self._is_revoked_fingerprint(fingerprint):
            with self._conn() as c:
                self._audit(c, account["account_id"],
                            "revoked_credential_rejected", actor,
                            f"service={account['service_id']}")
            raise RevokedCredentialError(
                "该凭证已被撤销，旧凭证不可重新连接；请在服务商处"
                "生成新凭证后再连。")
        ref = f"connctr/{account['service_id']}/{account['account_id']}"
        # B14 单权威：归属只在 connection_accounts DB 行，vault
        # 只存凭证材料，不再双写 ownership sidecar；清除存量第二份。
        self.vault.set(ref, stored)
        try:
            self.vault.set_ownership(ref, None)
        except (AttributeError, TypeError):
            pass
        now = time.time()
        status = "connected" if verified else "saved_unverified"
        with self._conn() as c:
            self._set_status(
                c, account["account_id"], status,
                credential_ref=ref, credential_fingerprint=fingerprint,
                scopes=json.dumps(list(scopes)),
                connected_at=now if verified else None,
                revoked_at=None,
                health_detail="" if verified
                else "saved_unverified_upstream_not_verified")
            self._audit(c, account["account_id"],
                        "connected" if verified
                        else "credential_saved_unverified", actor,
                        f"service={account['service_id']}")
        return self._require(account["account_id"])

    def connect_api_key(self, account_id: str, *, api_key: str,
                        scopes: Optional[List[str]] = None,
                        actor: str = "",
                        validator: Optional[Callable[[str], bool]] = None
                        ) -> Dict[str, Any]:
        account = self._require(account_id)
        api_key = credential_or_none(api_key, space=True) or ""
        if not api_key:
            raise ValueError("API Key 不能为空")
        # 上游验证：显式 validator 优先，其次真实端点校验。
        # True=上游确认 -> connected；False=上游明确拒绝 -> invalid
        # 不保存；None=无验证能力/无法确认 -> 已保存待验证。
        if validator is not None:
            verdict = validator(api_key)
            verdict = verdict if verdict is True or verdict is False or verdict is None else None
        else:
            verdict = self._upstream_verifier(
                account["service_id"], api_key)
            verdict = verdict if verdict is True or verdict is False or verdict is None else None
        if verdict is False:
            with self._conn() as c:
                self._set_status(c, account_id, "invalid",
                                 health_detail="api_key_validation_failed")
                self._audit(c, account_id, "connect_invalid", actor, "")
            raise ValueError("API Key 上游校验失败，未保存")
        if scopes is not None:
            use_scopes = string_list_or_none(scopes)
            if use_scopes is None:
                raise ValueError("invalid scopes")
        else:
            use_scopes = string_list_or_none(list(PROVIDERS.get(
                account["service_id"], {}).get("default_scopes")
                or [])) or []
        stored = json.dumps({"access_token": api_key,
                             "auth_method": "api_key"})
        return self._store_credential(
            account, stored, api_key, use_scopes, actor,
            verified=verdict is True)

    # -- B28 多字段凭据账号面等价（旧 connection-center 专用连接） ----
    def connect_wordpress(self, account_id: str, *, site_url: str,
                          username: str, app_password: str,
                          actor: str = "",
                          validator: Optional[Callable] = None
                          ) -> Dict[str, Any]:
        """WordPress 应用密码连接（账号面）：站点+用户名+应用密码
        成对保存，格式与旧中心条目同键，运行面读取不分叉。上游
        真验通过才 connected，明确拒绝不保存，无法确认
        saved_unverified。"""
        account = self._require(account_id)
        if account["service_id"] != "wordpress":
            raise ValueError("该账号不是 WordPress 服务，不能走此连接")
        site_url = display_text_or(site_url) if type(site_url) is str and len(site_url) <= 2048 else ""
        username = display_text_or(username)
        app_password = credential_or_none(app_password) or ""
        if not site_url or not username or not app_password:
            raise ValueError("WordPress 站点地址、用户名、应用密码不能为空")
        check = validator or getattr(self, "_wordpress_validator", None)
        if check is None:
            from .connection_center import _default_wordpress_validator
            check = _default_wordpress_validator
        verdict = check(site_url, username, app_password)
        if verdict is False:
            raise ValueError(
                "WordPress 凭据校验失败（/wp-json/wp/v2/users/me 未通过）")
        stored = json.dumps({
            "site_url": site_url, "username": username,
            "app_password": app_password,
            "adapter": "WordPressAdapter/BasicAuth-application-password"})
        material = json.dumps(
            [site_url, username, app_password], ensure_ascii=False)
        return self._store_credential(
            account, stored, material,
            list(PROVIDERS["wordpress"]["default_scopes"]), actor,
            verified=verdict is True)

    def connect_slack(self, account_id: str, *, bot_token: str,
                      signing_secret: str, actor: str = "",
                      validator: Optional[Callable] = None
                      ) -> Dict[str, Any]:
        """Slack Bot Token + Signing Secret 连接（账号面）：双凭据
        成对保存，slack_account_credentials 同格式读取。"""
        account = self._require(account_id)
        if account["service_id"] != "slack":
            raise ValueError("该账号不是 Slack 服务，不能走此连接")
        bot_token = credential_or_none(bot_token, space=True) or ""
        if not bot_token.startswith("xoxb-"):
            raise ValueError(
                "Slack Bot Token 须以 xoxb- 开头（Slack App → "
                "OAuth & Permissions → Bot User OAuth Token）")
        signing_secret = credential_or_none(signing_secret, space=True) or ""
        if not signing_secret:
            raise ValueError(
                "Slack Signing Secret 不能为空（Slack App → "
                "Basic Information → Signing Secret）")
        check = validator or getattr(self, "_slack_validator", None)
        if check is None:
            from .connection_center import _default_slack_validator
            check = _default_slack_validator
        verdict = check(bot_token)
        if verdict is False:
            raise ValueError("Slack Bot Token 上游校验失败（auth.test 未通过），未保存")
        stored = json.dumps({
            "access_token": bot_token,
            "signing_secret": signing_secret,
            "adapter": "SlackAdapter/Bearer-bot-token"})
        material = json.dumps([bot_token, signing_secret])
        return self._store_credential(
            account, stored, material,
            list(PROVIDERS["slack"]["default_scopes"]), actor,
            verified=verdict is True)

    def connect_whatsapp(self, account_id: str, *, account_sid: str,
                         auth_token: str, actor: str = "",
                         validator: Optional[Callable] = None
                         ) -> Dict[str, Any]:
        """WhatsApp（Twilio）SID+Token 成对连接（B28 缺口处置）。

        成对保存、材料指纹含双字段；validator 注入真验（Twilio
        账号探活）通过才 connected，明确拒绝不保存，无验证能力
        saved_unverified 如实标注，绝不单 Token 冒充成对连接。
        """
        account = self._require(account_id)
        if account["service_id"] != "whatsapp":
            raise ValueError("该账号不是 WhatsApp 服务，不能走此连接")
        account_sid = display_text_or(account_sid)
        auth_token = credential_or_none(auth_token, space=True) or ""
        if not account_sid or not auth_token:
            raise ValueError(
                "WhatsApp 需 Twilio Account SID 与 Auth Token 成对填写")
        verdict = validator(account_sid, auth_token) \
            if validator is not None else None
        if verdict is False:
            raise ValueError("Twilio 凭据校验失败，未保存")
        stored = json.dumps({
            "account_sid": account_sid, "auth_token": auth_token,
            "adapter": "WhatsAppAdapter/Twilio-basic-auth"})
        # 材料口径与 _material_from_stored 一致，撤销指纹可重算检出
        material = f"{account_sid}\x00{auth_token}"
        return self._store_credential(
            account, stored, material,
            list(PROVIDERS.get("whatsapp", {}).get(
                "default_scopes") or []), actor,
            verified=verdict is True)

    def connect_local_runtime(self, account_id: str, *,
                              probe: Callable[[], bool],
                              actor: str = "") -> Dict[str, Any]:
        """无凭据本地运行时连接：probe 真验运行时（装包/版本锁）
        成功才 connected；失败如实 degraded 并开异常单。绝不为了
        凑 connected 存假 API Key 进 vault。撤销/停用账号不可借
        此路复活（须新建账号）。"""
        account = self._require(account_id)
        if account["status"] in ("revoked", "disabled",
                                 "pending_authorization"):
            raise ValueError(
                f"状态 {account['status']} 不可连接本地运行时")
        if account["credential_ref"]:
            raise ValueError("已有凭据的账号不走本地运行时连接")
        ok = probe() is True
        now = time.time()
        with self._conn() as c:
            self._set_status(
                c, account_id, "connected" if ok else "degraded",
                auth_method=LOCAL_RUNTIME_AUTH,
                connected_at=now if ok else None,
                last_health_at=now,
                health_detail="" if ok else "local_runtime_probe_failed")
            self._audit(c, account_id,
                        "connected" if ok else "health_failed", actor,
                        f"service={account['service_id']} "
                        f"auth={LOCAL_RUNTIME_AUTH}")
        if ok:
            self._resolve_incidents(account_id)
        else:
            self._open_incident(account_id, "local_runtime_probe_failed",
                                account["service_id"])
        return self._require(account_id)

    def begin_oauth(self, account_id: str, *, redirect_uri: str,
                    scopes: Optional[List[str]] = None,
                    client_id: str = "", state_ttl: float = 600.0,
                    actor: str = "") -> Dict[str, Any]:
        account = self._require(account_id)
        meta = PROVIDERS.get(account["service_id"])
        if not meta or meta.get("auth_method") != "oauth_authorization_code":
            raise ValueError(f"{account['service_id']} 不是 OAuth 连接")
        # pkce-check-b: judge like the connection-center face --
        # bare-string/secret scopes, container/secret redirect
        # or client_id rode the authorize URL unjudged here.
        from src.common.oauth_value import client_id_or_none
        judged_redirect = authorize_redirect_or_none(redirect_uri)
        if judged_redirect is None:
            raise ValueError("invalid redirect_uri")
        redirect_uri = judged_redirect
        if scopes is not None:
            scopes = string_list(scopes, "scopes")
        if client_id and client_id_or_none(client_id) is None:
            raise ValueError("invalid client_id")
        if actor and actor_or_none(actor) is None:
            raise ValueError("invalid actor")
        actor = actor_or_none(actor) or ""
        cid = client_id_or_none(client_id) or client_id_or_none(
            os.environ.get(meta["client_id_env"], ""))
        if not cid:
            raise ValueError(
                f"未配置 {meta['client_id_env']}，无法发起 OAuth"
                "（外部凭证阻塞：需 Hughes 提供 Client ID/Secret）")
        state = secrets.token_urlsafe(24)
        # expiry-check-d: state TTL judged like the connection-
        # center face (state_ttl_seconds sole authority) --
        # inf/NaN minted a never-expiring OAuth state, garbage
        # crashed begin_oauth after the verifier was stored.
        from src.common.integration_value import state_ttl_seconds
        judged_state_ttl = state_ttl_seconds(state_ttl)
        use_scopes = list(scopes or string_list(
            list(meta["default_scopes"]), "scopes"))
        # pkce-check: PKCE S256; verifier in vault keyed by the
        # state hash, DB keeps only the hash (never plaintext).
        verifier = generate_code_verifier()
        state_hash = hashlib.sha256(state.encode()).hexdigest()
        self.vault.set(_pkce_vault_key(state_hash), verifier)
        try:
            with self._conn() as c:
                c.execute(
                    "INSERT INTO connection_oauth_pending(state_hash,"
                    "account_id,service_id,redirect_uri,scopes,expires_at,"
                    "created_at) VALUES(?,?,?,?,?,?,?)",
                    (state_hash, account_id,
                     account["service_id"], redirect_uri,
                     json.dumps(use_scopes), time.time() + judged_state_ttl,
                     time.time()))
                self._set_status(c, account_id, "pending_authorization")
                self._audit(c, account_id, "oauth_started", actor, "")
        except Exception:
            self.vault.delete(_pkce_vault_key(state_hash))
            raise
        params = {"client_id": cid, "redirect_uri": redirect_uri,
                  "state": state, "scope": " ".join(use_scopes),
                  "response_type": "code", "access_type": "offline",
                  "code_challenge": code_challenge_s256(verifier),
                  "code_challenge_method": "S256"}
        if urllib.parse.urlparse(
                meta["authorize_url"]).hostname == "accounts.google.com":
            params["prompt"] = "consent"
        return {"authorize_url": meta["authorize_url"] + "?"
                + urllib.parse.urlencode(params),
                "state": state, "scopes": use_scopes,
                "account_id": account_id}

    def handle_oauth_callback(self, service_id: str, *, code: str,
                              state: str,
                              token_exchange: Optional[Callable] = None,
                              actor: str = "") -> Dict[str, Any]:
        # pkce-check-b: exact code/state/service before hashing;
        # evil encode/container never rides the exchange.
        if service_id_or_none(service_id) is None \
                or token_text_or_none(code) is None \
                or token_text_or_none(state) is None:
            raise OAuthStateError("state 校验失败或已过期（fail-closed）")
        code = token_text_or_none(code)
        state = token_text_or_none(state)
        actor = actor_or_none(actor) or ""
        state_hash = hashlib.sha256(state.encode()).hexdigest()
        with self._conn() as c:
            pending = c.execute(
                "SELECT * FROM connection_oauth_pending"
                " WHERE state_hash=?", (state_hash,)).fetchone()
            if pending is not None:
                c.execute("DELETE FROM connection_oauth_pending"
                          " WHERE state_hash=?", (state_hash,))
        from src.common.expiry import epoch_expired

        if (pending is None or pending["service_id"] != service_id
                or epoch_expired(pending["expires_at"])):
            raise OAuthStateError("state 校验失败或已过期（fail-closed）")
        account = self._require(pending["account_id"])
        meta = PROVIDERS[service_id]
        judged_redirect = authorize_redirect_or_none(
            pending["redirect_uri"])
        if judged_redirect is None:
            raise OAuthStateError(
                "授权记录不合法，已拒绝兑换，请重新发起。")
        # One-time verifier: consumed before exchange; a pending
        # row minted before PKCE (no verifier) is refused, never
        # downgraded to a verifier-less exchange.
        verifier = verifier_or_none(
            self.vault.get(_pkce_vault_key(state_hash)))
        self.vault.delete(_pkce_vault_key(state_hash))
        if verifier is None:
            raise OAuthStateError(
                "授权缺少 PKCE verifier，已拒绝降级兑换，请重新发起。")
        payload = {"code": code, "redirect_uri": judged_redirect,
                   "grant_type": "authorization_code",
                   "client_id": os.environ.get(meta["client_id_env"], ""),
                   "client_secret": os.environ.get(
                       meta["client_secret_env"], ""),
                   "code_verifier": verifier}
        try:
            token = (token_exchange(payload) if token_exchange
                     else ConnectionCenter._default_token_exchange(
                         meta["token_url"], payload))
        except Exception as exc:
            with self._conn() as c:
                self._set_status(c, account["account_id"], "invalid",
                                 health_detail="oauth_exchange_failed")
                self._audit(c, account["account_id"],
                            "oauth_exchange_failed", actor, str(exc)[:200])
            raise OAuthStateError(f"换 token 失败：{exc}") from exc
        if not isinstance(token, dict) or not token.get("access_token"):
            with self._conn() as c:
                self._set_status(c, account["account_id"], "invalid",
                                 health_detail="oauth_no_access_token")
            raise OAuthStateError("换 token 失败：响应无 access_token")
        token = dict(token)
        from src.common.expiry_value import apply_expires_in
        apply_expires_in(token, time.time())
        raw_scope = token.get("scope")
        scopes = (string_list_or_none(
            raw_scope.replace(",", " ").split())
            if type(raw_scope) is str else None) \
            or stored_string_list(pending["scopes"])
        stored = json.dumps(token)
        # 与上游 token 端点真实兑换成功，即验证证据。
        return self._store_credential(
            account, stored, _material_from_stored(stored), scopes, actor,
            verified=True)

    # -- 撤销 / 停用 ----------------------------------------------------
    def revoke_account(self, account_id: str, actor: str = ""
                       ) -> Dict[str, Any]:
        actor = actor_or_none(actor) or ""
        account = self._require(account_id)
        row = self._row(account_id)
        fingerprint = row["credential_fingerprint"] if row else None
        if type(fingerprint) is not str or len(fingerprint) != 64 \
                or any(ch not in "0123456789abcdef"
                       for ch in fingerprint):
            fingerprint = None
        ref = account["credential_ref"]
        if ref:
            try:
                self.vault.delete(ref)
            except Exception:
                pass
        with self._conn() as c:
            if fingerprint:
                c.execute(
                    "INSERT OR IGNORE INTO"
                    " connection_revoked_credentials(fingerprint,"
                    "service_id,account_id,revoked_at,actor)"
                    " VALUES(?,?,?,?,?)",
                    (fingerprint, account["service_id"], account_id,
                     time.time(), actor))
            for row in c.execute(
                    "SELECT state_hash FROM connection_oauth_pending"
                    " WHERE account_id=? LIMIT 1000",
                    (account_id,)).fetchall():
                state_hash = display_text_or(row[0])
                if state_hash:
                    try:
                        self.vault.delete(_pkce_vault_key(state_hash))
                    except Exception:
                        pass
            c.execute("DELETE FROM connection_oauth_pending"
                      " WHERE account_id=?", (account_id,))
            self._set_status(
                c, account_id, "revoked", credential_ref=None,
                credential_fingerprint=None, revoked_at=time.time(),
                generation=status_count(account["generation"]) + 1,
                health_detail="")
            self._audit(c, account_id, "revoked", actor,
                        f"service={account['service_id']}")
        return self._require(account_id)

    def set_disabled(self, account_id: str, disabled: bool,
                     actor: str = "") -> Dict[str, Any]:
        if not isinstance(disabled, bool):
            raise ValueError("disabled 必须是布尔值")
        actor = actor_or_none(actor)
        if actor is None:
            raise ValueError("actor 无效")
        account = self._require(account_id)
        if disabled:
            if account["status"] not in (
                    "connected", "degraded", "saved_unverified"):
                raise ValueError(
                    f"状态 {account['status']} 不可停用"
                    "（仅已连接/降级/已保存待验证可停用）")
            target = "disabled"
            extra = {"pre_disabled_status": account["status"]}
        else:
            if account["status"] != "disabled":
                raise ValueError("仅已停用账号可恢复")
            # 恢复回停用前状态：未验证的恢复后仍是未验证，
            # 绝不借停用/恢复升格 connected。旧行无记录时按
            # 未验证处理（凭据在但验证结论未知）。
            row = self._row(account_id)
            prior = (row["pre_disabled_status"] if row is not None
                     and "pre_disabled_status" in row.keys() else None)
            target = prior if prior in (
                "connected", "degraded", "saved_unverified") \
                else "saved_unverified"
            extra = {"pre_disabled_status": None}
        with self._conn() as c:
            self._set_status(c, account_id, target, **extra)
            self._audit(c, account_id,
                        "disabled" if disabled else "enabled", actor, "")
        return self._require(account_id)

    # -- L2 Space 授权 / L3 员工工具授权 --------------------------------
    def set_space_grant(self, account_id: str, *, space_id: str,
                        company_id: Optional[str] = None,
                        max_access: str = "read", enabled: bool = True,
                        actor: str = "", owners=None) -> Dict[str, Any]:
        account_id = grant_id_or_none(account_id)
        space_id = grant_id_or_none(space_id)
        if company_id is not None:
            company_id = grant_id_or_none(company_id)
            if company_id is None:
                raise ValueError("company_id 无效")
        actor = actor_or_none(actor)
        if account_id is None or space_id is None or actor is None:
            raise ValueError("space grant 参数无效")
        if type(enabled) is not bool:
            raise ValueError("enabled 必须是布尔值")
        self._require(account_id)
        judged_access = enum_or_none(max_access, SPACE_MAX_ACCESS)
        if judged_access is None:
            raise ValueError(f"max_access 只能 {'|'.join(SPACE_MAX_ACCESS)}")
        max_access = judged_access
        self._validate_space(space_id, company_id, owners=owners)
        with self._conn() as c:
            c.execute(
                "INSERT INTO connection_space_grants(account_id,space_id,"
                "company_id,max_access,enabled,granted_by,updated_at)"
                " VALUES(?,?,?,?,?,?,?) ON CONFLICT(account_id,space_id)"
                " DO UPDATE SET company_id=excluded.company_id,"
                "max_access=excluded.max_access,enabled=excluded.enabled,"
                "granted_by=excluded.granted_by,"
                "updated_at=excluded.updated_at",
                (account_id, space_id, company_id, max_access,
                 1 if enabled else 0, actor, time.time()))
            self._audit(c, account_id, "space_grant_set", actor,
                        f"space={space_id} max={max_access}"
                        f" enabled={bool(enabled)}")
        return {
            "account_id": account_id, "space_id": space_id,
            "company_id": company_id, "max_access": max_access,
            "enabled": bool(enabled)}

    def space_grants(self, account_id: str) -> List[Dict[str, Any]]:
        account_id = grant_id_or_none(account_id)
        if account_id is None:
            return []
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM connection_space_grants"
                " WHERE account_id=? ORDER BY space_id LIMIT 1000",
                (account_id,)).fetchall()
        return [{
            "account_id": display_text_or(r["account_id"]),
            "space_id": display_text_or(r["space_id"]),
            "company_id": display_text_or(r["company_id"]) or None,
            "enabled": stored_enabled(r["enabled"]),
            "max_access": enum_or_none(
                r["max_access"], SPACE_MAX_ACCESS) or "none",
            "granted_by": display_text_or(r["granted_by"]),
            "updated_at": status_moment_or_none(r["updated_at"]),
        } for r in rows]

    def set_tool_grant(self, account_id: str, *, agent_id: str,
                       tool_id: str, access: str = "read",
                       policy: str = "allow", actor: str = ""
                       ) -> Dict[str, Any]:
        account_id = grant_id_or_none(account_id)
        agent_id = grant_id_or_none(agent_id)
        tool_id = grant_id_or_none(tool_id)
        actor = actor_or_none(actor)
        if account_id is None or agent_id is None or tool_id is None \
                or actor is None:
            raise ValueError("agent_id 与 tool_id 不能为空")
        self._require(account_id)
        judged_access = enum_or_none(access, ACCESS_LEVELS)
        if judged_access is None:
            raise ValueError(f"access 只能 {'|'.join(ACCESS_LEVELS)}")
        judged_policy = enum_or_none(policy, TOOL_POLICIES)
        if judged_policy is None:
            raise ValueError(f"policy 只能 {'|'.join(TOOL_POLICIES)}")
        access, policy = judged_access, judged_policy
        with self._conn() as c:
            c.execute(
                "INSERT INTO connection_tool_grants(account_id,agent_id,"
                "tool_id,access,policy,granted_by,updated_at)"
                " VALUES(?,?,?,?,?,?,?)"
                " ON CONFLICT(account_id,agent_id,tool_id) DO UPDATE SET"
                " access=excluded.access,policy=excluded.policy,"
                "granted_by=excluded.granted_by,"
                "updated_at=excluded.updated_at",
                (account_id, agent_id, tool_id, access, policy, actor,
                 time.time()))
            self._audit(c, account_id, "tool_grant_set", actor,
                        f"agent={agent_id} tool={tool_id}"
                        f" access={access} policy={policy}")
        return {"account_id": account_id, "agent_id": agent_id,
                "tool_id": tool_id, "access": access, "policy": policy}

    def tool_grants(self, account_id: str,
                    agent_id: Optional[str] = None) -> List[Dict[str, Any]]:
        account_id = grant_id_or_none(account_id)
        if account_id is None:
            return []
        if agent_id is not None:
            agent_id = grant_id_or_none(agent_id)
            if agent_id is None:
                return []
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM connection_tool_grants WHERE account_id=?"
                " AND (? IS NULL OR agent_id=?)"
                " ORDER BY agent_id, tool_id LIMIT 1000",
                (account_id, agent_id, agent_id)).fetchall()
        return [{
            "account_id": display_text_or(r["account_id"]),
            "agent_id": display_text_or(r["agent_id"]),
            "tool_id": display_text_or(r["tool_id"]),
            "access": enum_or_none(r["access"], ACCESS_LEVELS)
            or "read",
            "policy": enum_or_none(r["policy"], TOOL_POLICIES)
            or "deny",
            "granted_by": display_text_or(r["granted_by"]),
            "updated_at": status_moment_or_none(r["updated_at"]),
        } for r in rows]

    # -- B28 界面迁移缺口处置（旧 ownership/visible-bots/
    #    revoke-with-provider 账号面等价，界面迁后删旧路由） ----
    def set_account_ownership(self, account_id: str, *,
                              space_id: Optional[str] = None,
                              company_id: Optional[str] = None,
                              actor: str = "",
                              owners=None) -> Dict[str, Any]:
        """账号改绑/解绑归属 Space（旧 PUT ownership 等价）。

        目标 Space 须真实存在且属调用者子树（validator 裁定）；
        解绑回全局由网关限根账号。改绑不触碰凭据；同服务同主人
        同名同归属已有活账号时拒绝，避免改绑造重复账号。
        """
        account = self._require(account_id)
        actor = actor_or_none(actor) or ""
        for _v in (space_id, company_id):
            if _v is not None and display_text_or(_v) != _v:
                raise ValueError("invalid space/company id")
        space_id = space_id or None
        company_id = company_id or None
        self._validate_space(space_id, company_id, owners=owners)
        with self._conn() as c:
            dup = c.execute(
                "SELECT account_id FROM connection_accounts"
                " WHERE service_id=? AND owner_principal=? AND label=?"
                " AND COALESCE(space_id,'')=COALESCE(?,'')"
                " AND status!='revoked' AND account_id!=?",
                (account["service_id"], account["owner_principal"],
                 account["label"], space_id, account_id)).fetchone()
            if dup:
                raise ValueError(
                    "目标归属下已有同名账号，改绑会造重复，请先处理")
            c.execute(
                "UPDATE connection_accounts SET space_id=?,"
                "company_id=?,updated_at=? WHERE account_id=?",
                (space_id, company_id, time.time(), account_id))
            self._audit(c, account_id, "ownership_changed", actor,
                        f"space={space_id or 'global'}")
        return self._require(account_id)

    def set_visible_bots(self, account_id: str, bots: List[str],
                         actor: str = "") -> Dict[str, Any]:
        """可见员工名单整表替换（旧 PUT visible-bots 等价）。

        名单内员工获 '*' 工具 read/allow 授权；名单外员工该账号
        全部工具授权删除（fail-closed，旧名单语义：不在名单即
        不可用）。逐工具精细授权仍走 set_tool_grant。
        """
        account_id = grant_id_or_none(account_id)
        actor = actor_or_none(actor)
        clean = grant_ids_or_none(bots)
        if account_id is None or actor is None or clean is None:
            raise ValueError("visible bots 参数无效")
        self._require(account_id)
        with self._conn() as c:
            if clean:
                marks = ",".join("?" * len(clean))
                c.execute(
                    "DELETE FROM connection_tool_grants"
                    f" WHERE account_id=? AND agent_id NOT IN ({marks})",
                    (account_id, *clean))
            else:
                c.execute(
                    "DELETE FROM connection_tool_grants"
                    " WHERE account_id=?", (account_id,))
            for agent_id in clean:
                c.execute(
                    "INSERT INTO connection_tool_grants(account_id,"
                    "agent_id,tool_id,access,policy,granted_by,"
                    "updated_at) VALUES(?,?,'*','read','allow',?,?)"
                    " ON CONFLICT(account_id,agent_id,tool_id)"
                    " DO UPDATE SET access='read',policy='allow',"
                    "granted_by=excluded.granted_by,"
                    "updated_at=excluded.updated_at",
                    (account_id, agent_id, actor, time.time()))
            self._audit(c, account_id, "visible_bots_updated", actor,
                        ",".join(clean))
        return {"account_id": account_id, "visible_bots": clean}

    def revoke_account_with_provider(
            self, account_id: str, actor: str = "",
            transport: Optional[Callable[..., int]] = None
    ) -> Dict[str, Any]:
        """先尝试服务商侧吊销，再删本地凭据（旧 e11 等价）。

        两段结果分别如实返回；无官方端点/无凭据/失败不假装
        成功，本地撤销照常执行。吊销 URL 派生自 PROVIDERS
        契约 revoke_url，不另登记第二份。
        """
        actor = actor_or_none(actor) or ""
        account = self._require(account_id)
        service_id = account["service_id"]
        revoke_url = (PROVIDERS.get(service_id) or {}).get("revoke_url")
        if type(revoke_url) is not str or not revoke_url.startswith(
                "https://") or "#" in revoke_url:
            revoke_url = None
        if account["status"] != "connected":
            provider = {"service_id": service_id,
                        "provider_revoke": "not_connected",
                        "detail": "本地无已连接凭据，未调用服务商吊销"}
        elif not revoke_url:
            provider = {"service_id": service_id,
                        "provider_revoke": "unsupported",
                        "detail": "该服务商无可用官方吊销端点或需在其"
                                  "控制台手动吊销；本地撤销只删本地凭据"}
        else:
            raw = None
            if account["credential_ref"]:
                try:
                    raw = self.vault.get(account["credential_ref"])
                except Exception:  # noqa: BLE001
                    raw = None
            material = _material_from_stored(raw or "")
            token_value = material.split("\x00")[0] if material else ""
            if not token_value:
                provider = {"service_id": service_id,
                            "provider_revoke": "no_credential",
                            "detail": "本地凭据不可读，未调用服务商吊销"}
            else:
                if transport is None:
                    def transport(url, value):  # noqa: F811
                        import urllib.error
                        import urllib.parse
                        import urllib.request
                        data = urllib.parse.urlencode(
                            {"token": value}).encode()
                        request = urllib.request.Request(
                            url, data=data, method="POST")
                        try:
                            with credential_safe_urlopen(
                                    request, timeout=10,
                                    same_origin_only=True) as resp:
                                return int(resp.status)
                        except urllib.error.HTTPError as exc:
                            return int(exc.code)
                try:
                    _raw_status = transport(revoke_url, token_value)
                    status = _raw_status if type(_raw_status) is int \
                        and 100 <= _raw_status <= 599 else 0
                    provider = {
                        "service_id": service_id,
                        "provider_revoke": "succeeded"
                        if 200 <= status < 300 else "failed",
                        "provider_status": status}
                except Exception as exc:  # noqa: BLE001
                    provider = {"service_id": service_id,
                                "provider_revoke": "failed",
                                "detail": "服务商吊销调用失败："
                                          f"{type(exc).__name__}"}
        local = self.revoke_account(account_id, actor=actor)
        with self._conn() as c:
            self._audit(c, account_id, "revoke_with_provider", actor,
                        f"provider={provider['provider_revoke']}")
        return {"ok": True, "provider": provider, "local": local,
                "notice": "本地撤销不保证服务商侧已失效；"
                          "以 provider 结果为准。"}

    def _tool_grant(self, account_id, agent_id, tool_id):
        with self._conn() as c:
            row = c.execute(
                "SELECT * FROM connection_tool_grants WHERE account_id=?"
                " AND agent_id=? AND tool_id IN (?, '*')"
                " ORDER BY (tool_id='*') LIMIT 1",
                (account_id, agent_id, tool_id)).fetchone()
        return dict(row) if row else None

    def _space_grant(self, account_id, space_id):
        with self._conn() as c:
            row = c.execute(
                "SELECT * FROM connection_space_grants"
                " WHERE account_id=? AND space_id=?",
                (account_id, space_id)).fetchone()
        return dict(row) if row else None

    # -- 三级权限执行 ---------------------------------------------------
    def authorize(self, account_id: str, *, agent_id: str, tool_id: str,
                  operation: str = "read",
                  space_id: Optional[str] = None,
                  principal: Optional[str] = None,
                  is_root: bool = False,
                  create_approval: bool = False,
                  actor: str = "runtime",
                  operation_type: Optional[str] = None,
                  approval_args: Optional[Dict[str, Any]] = None,
                  require_permission_center: bool = False,
                  ) -> Dict[str, Any]:
        """三级权限裁定（fail-closed）。只回裁定，永不回凭证。

        L1 用户 -> L2 Space（天花板+员工归属）-> L3 员工工具
        （Read/Write × 四策略）-> permission_center 员工工具
        授权面（权限轴 + 审批档位 + 敏感恒问，唯一审批权威）。
        ask_each_time / 审批轴要求批准时：先消费一条已批准、
        绑同一 resource+Space+参数指纹的一次性批准放行重试，
        无批准则（create_approval 时）建/复用待批单并拒绝，
        未批前 allowed=False、零执行。operation_type 由调用面
        按动作语义声明（如对外发送 external_send 敏感恒问），
        缺省 connected_app_{operation}。require_permission_center
        时未注入 permission_service 一律拒绝——不许绕过员工
        工具授权面直执行（如 Activepieces piece 执行面）。
        """
        judged_operation = enum_or_none(operation, ACCESS_LEVELS)
        if judged_operation is None:
            raise ValueError(f"operation 只能 {'|'.join(ACCESS_LEVELS)}")
        operation = judged_operation
        # Grant-shape judgement: only real True opens root/approval
        # paths; garbage identities deny, never bind-crash or repr.
        is_root = true_flag(is_root)
        create_approval = true_flag(create_approval)
        require_permission_center = true_flag(require_permission_center)
        actor = actor_or_none(actor) or "runtime"
        judged_account = grant_id_or_none(account_id)
        judged_agent = grant_id_or_none(agent_id)
        judged_tool = grant_id_or_none(tool_id)
        judged_space = (grant_id_or_none(space_id)
                        if space_id is not None else None)
        judged_principal = (grant_id_or_none(principal)
                            if principal is not None else None)
        shape_ok = (judged_account is not None
                    and judged_agent is not None
                    and judged_tool is not None
                    and (space_id is None or judged_space is not None)
                    and (principal is None
                         or judged_principal is not None))
        if shape_ok:
            account_id, agent_id, tool_id = (
                judged_account, judged_agent, judged_tool)
            space_id, principal = judged_space, judged_principal
        decision: Dict[str, Any] = {
            "account_id": account_id, "agent_id": agent_id,
            "tool_id": tool_id, "operation": operation,
            "space_id": space_id, "allowed": False,
            "requires_approval": False, "approver": None,
            "level": None, "reason": None, "status": None,
        }

        def deny(level, reason):
            decision.update(level=level, reason=reason)
            with self._conn() as c:
                self._audit(c, account_id, "tool_authorize_denied", actor,
                            json.dumps({"agent": agent_id, "tool": tool_id,
                                        "op": operation, "level": level,
                                        "reason": reason},
                                       ensure_ascii=False)[:400])
            return decision

        if not shape_ok:
            # Audit under a fixed key: garbage ids never reach SQL.
            decision.update(level="grant", reason="授权参数无效")
            with self._conn() as c:
                self._audit(c, "invalid", "tool_authorize_denied",
                            actor, "invalid grant shape")
            return decision
        row = self._row(account_id)
        if row is None:
            return deny("account", "连接账号不存在")
        account = self._out(row)
        decision["status"] = account["status"]
        decision["service_id"] = account["service_id"]
        # 状态门：撤销/停用/过期/无效/未连接一律拒；degraded 只读
        if account["status"] == "revoked":
            return deny("status", "连接已撤销，旧凭证不可调用")
        if account["status"] != "connected":
            if not (account["status"] == "degraded"
                    and operation == "read"):
                return deny("status",
                            f"连接状态 {account['status']} 不可调用")
        # L1 用户账号
        if (principal is not None and not is_root
                and account["owner_principal"] != principal):
            return deny("user", "该连接属于其他用户账号")
        # L2 Space
        effective_space = space_id or account["space_id"]
        decision["space_id"] = effective_space
        if effective_space:
            grant = self._space_grant(account_id, effective_space)
            if account["space_id"] == effective_space and grant is None:
                max_access = "write"  # 本 Space 绑定账号默认天花板
            elif grant is not None:
                max_access = enum_or_none(
                    grant["max_access"], SPACE_MAX_ACCESS)
                if not stored_enabled(grant["enabled"]) \
                        or max_access in (None, "none"):
                    return deny("space", "该 Space 未获授权使用此连接")
            else:
                return deny("space",
                            "该连接未授权给此 Space（跨 Space 隔离）")
            if operation == "write" and max_access != "write":
                return deny("space", "Space 授权上限为只读，不可写")
            if agent_id and self._agent_in_space(
                    agent_id, effective_space) is not True:
                return deny("space", "员工不属于该 Space")
        # L3 员工工具
        tool_grant = self._tool_grant(account_id, agent_id, tool_id)
        if tool_grant is None:
            return deny("tool", "员工未获该工具授权（默认拒绝）")
        if enum_or_none(tool_grant["access"], ACCESS_LEVELS) is None \
                or enum_or_none(tool_grant["policy"],
                                TOOL_POLICIES) is None:
            return deny("tool", "工具授权记录无效（默认拒绝）")
        decision["grant"] = {
            "access": enum_or_none(tool_grant["access"],
                                   ACCESS_LEVELS),
            "policy": enum_or_none(tool_grant["policy"],
                                   TOOL_POLICIES),
            "tool_id": grant_id_or_none(tool_grant["tool_id"]) or "",
        }
        if tool_grant["policy"] == "deny":
            return deny("tool", "工具策略为禁止")
        if operation == "write" and (
                tool_grant["access"] != "write"
                or tool_grant["policy"] == "read_only"):
            return deny("tool", "工具授权为只读，不可写")
        # 员工工具授权面（permission_center：权限轴 + 审批档位
        # + 敏感恒问）。要求接入而未注入 = 绕过授权面，拒绝。
        if require_permission_center \
                and self._permission_service is None:
            return deny("permission_center",
                        "未接员工工具授权面（permission_center），"
                        "拒绝绕过授权直执行")
        pc_action = ("call_tool" if operation == "write"
                     else "use_authorized_account")
        pc_operation = display_text_or(operation_type) \
            or f"connected_app_{operation}"
        approval_reason = None
        if self._permission_service is not None:
            try:
                ev = self._permission_service.evaluate(
                    agent_id, "external_mcp", pc_action,
                    operation_type=pc_operation,
                    resource=f"{account['service_id']}/{tool_id}",
                    actor=actor)
            except Exception:  # noqa: BLE001 授权面异常 fail-closed
                return deny("permission_center",
                            "员工工具授权面异常，拒绝执行")
            judged_ev = permission_verdict_or_none(ev)
            if judged_ev is None:
                return deny("permission_center",
                            "员工工具授权面裁定无效，拒绝执行")
            decision["permission_center"] = judged_ev
            if judged_ev["allowed"] is not True:
                return deny("permission_center",
                            judged_ev.get("reason") or "权限中心拒绝")
            if judged_ev["requires_approval"] is True:
                approval_reason = judged_ev.get("approval_reason") \
                    or "审批策略要求请示"
        if tool_grant["policy"] == "ask_each_time" \
                and approval_reason is None:
            approval_reason = "工具策略为每次询问，须 Hughes 审批"
        if approval_reason is not None:
            consumed = self._consume_approval(
                decision, pc_action, pc_operation, approval_args,
                actor)
            if consumed is None:
                decision.update(requires_approval=True,
                                approver="hughes", level="approval",
                                reason=approval_reason)
                return self._maybe_create_approval(
                    decision, account, create_approval, actor,
                    pc_action, pc_operation, approval_args)
            decision["approval_request"] = consumed
            decision["approval_consumed"] = True
        decision.update(allowed=True, level="tool", reason=None)
        with self._conn() as c:
            c.execute("UPDATE connection_accounts SET last_used_at=?"
                      " WHERE account_id=?", (time.time(), account_id))
            self._audit(c, account_id, "tool_authorize_allowed", actor,
                        json.dumps({"agent": agent_id, "tool": tool_id,
                                    "op": operation,
                                    "operation_type": pc_operation,
                                    "approval_consumed": bool(
                                        decision.get(
                                            "approval_consumed"))},
                                   ensure_ascii=False)[:400])
        return decision

    def _approval_resource(self, decision) -> str:
        return (f"connect-app:{decision['account_id']}:"
                f"{decision['tool_id']}")

    def _consume_approval(self, decision, action, operation_type,
                          approval_args, actor):
        """消费已批准的一次性批准（绑 resource+Space+参数指纹）。

        无 permission_service / 无消费面 / 无匹配批准一律 None，
        调用方据此建单拒绝；批准只能放行同参重试一次。"""
        pc = self._permission_service
        consume = getattr(pc, "consume_approved_request", None)
        if pc is None or not callable(consume):
            return None
        try:
            consumed = consume(
                decision["agent_id"], "external_mcp", action,
                operation_type,
                resource=self._approval_resource(decision),
                space_id=decision.get("space_id") or "",
                args=approval_args, actor=actor)
        except Exception:
            return None
        return approval_request_out(consumed)

    def _pending_approval(self, decision, action, operation_type,
                          approval_args):
        """复用同类待批单（同参重试不刷重复审批卡）。"""
        pc = self._permission_service
        list_reqs = getattr(pc, "list_approval_requests", None)
        if pc is None or list_reqs is None:
            return None
        fingerprint = None
        if approval_args is not None:
            from src.permission_center.store import args_fingerprint
            fingerprint = args_fingerprint(approval_args)
        try:
            rows = list_reqs(agent_id=decision["agent_id"],
                             status="pending")
        except Exception:  # noqa: BLE001 - 查不到按无处理，建单兜底
            return None
        if type(rows) not in (list, tuple):
            return None
        for req in list(rows)[:1000]:
            if type(req) is not dict:
                continue
            if req.get("category") != "external_mcp" \
                    or req.get("action") != action \
                    or req.get("operation_type") != operation_type \
                    or req.get("resource") \
                    != self._approval_resource(decision) \
                    or (req.get("space_id") or "") \
                    != (decision.get("space_id") or "") \
                    or (req.get("args_fingerprint") or None) \
                    != fingerprint \
                    or req.get("consumed_at"):
                continue
            return req if approval_request_out(req) else None
        return None

    def _maybe_create_approval(self, decision, account,
                               create_approval, actor, action,
                               operation_type, approval_args):
        if create_approval and self._permission_service is not None:
            req = self._pending_approval(
                decision, action, operation_type, approval_args)
            if req is None:
                req = self._permission_service.create_approval_request(
                    agent_id=decision["agent_id"],
                    title=(f"连接应用 {account['display_name']}"
                           f"（{account['label']}）工具"
                           f" {decision['tool_id']} "
                           f"{decision['operation']} 待审批"),
                    category="external_mcp", action=action,
                    operation_type=operation_type,
                    detail=decision.get("reason") or "", actor=actor,
                    resource=self._approval_resource(decision),
                    # 显式 "" = 无 Space 绑定，不让审批面按 bot
                    # 归属回填出与消费面不一致的 Space。
                    space_id=decision.get("space_id") or "",
                    args=approval_args)
            judged_req = approval_request_out(req)
            if judged_req is not None:
                decision["approval_request"] = judged_req
        with self._conn() as c:
            self._audit(c, decision["account_id"],
                        "tool_authorize_approval_required", actor,
                        json.dumps({"agent": decision["agent_id"],
                                    "tool": decision["tool_id"],
                                    "op": decision["operation"],
                                    "operation_type": operation_type},
                                   ensure_ascii=False)[:400])
        return decision

    def credential_for_tool(self, account_id: str, *, agent_id: str,
                            tool_id: str, operation: str = "read",
                            space_id: Optional[str] = None,
                            principal: Optional[str] = None,
                            is_root: bool = False) -> str:
        """服务端 Runtime 内部取用（无 HTTP 入口，员工不读 Token）。

        先三级授权，再查撤销指纹与过期；任一不过抛错，绝不回旧凭证。
        """
        decision = self.authorize(
            account_id, agent_id=agent_id, tool_id=tool_id,
            operation=operation, space_id=space_id, principal=principal,
            is_root=is_root)
        if not decision["allowed"]:
            raise ToolNotAuthorizedError(decision)
        account = self._require(account_id)
        ref = account["credential_ref"]
        # B14 单权威：三级授权已按 DB 行归属裁定，vault 只存材料。
        raw = self.vault.get(ref) if ref else None
        if not raw:
            self._open_incident(account_id, "credential_missing",
                                "vault 中无凭据")
            with self._conn() as c:
                self._set_status(c, account_id, "invalid",
                                 health_detail="credential_missing")
            raise ToolNotAuthorizedError(
                {**decision, "allowed": False, "level": "credential",
                 "reason": "凭据缺失"})
        fingerprint = credential_fingerprint(
            account["service_id"], _material_from_stored(raw))
        if self._is_revoked_fingerprint(fingerprint):
            self._open_incident(account_id, "revoked_credential_replay",
                                "vault 中检出已撤销旧凭证")
            with self._conn() as c:
                self._audit(c, account_id,
                            "revoked_credential_rejected", "runtime", "")
            raise RevokedCredentialError(
                "检出已撤销的旧凭证，拒绝调用")
        doc = credential_doc_or_none(raw) or {}
        if doc.get("expires_at"):
            try:
                from src.common.expiry import epoch_expired

                if epoch_expired(doc["expires_at"]):
                    with self._conn() as c:
                        self._set_status(c, account_id, "expired",
                                         health_detail="token_expired")
                    self._open_incident(account_id, "token_expired",
                                        "access token 已过期")
                    raise ToolNotAuthorizedError(
                        {**decision, "allowed": False, "level": "status",
                         "reason": "连接已过期，请重新授权"})
            except (TypeError, ValueError):
                with self._conn() as c:
                    self._set_status(c, account_id, "invalid",
                                     health_detail="corrupt_expires_at")
                self._open_incident(account_id, "corrupt_expires_at",
                                    "凭据过期时间损坏")
                raise ToolNotAuthorizedError(
                    {**decision, "allowed": False, "level": "status",
                     "reason": "凭据过期时间损坏，请重新授权"})
        token = credential_or_none(doc.get("access_token"), space=True)
        if token:
            return token
        if doc:
            raise ToolNotAuthorizedError(
                {**decision, "allowed": False, "level": "credential",
                 "reason": "凭据材料无效"})
        material = credential_or_none(raw, space=True)
        if material is None:
            raise ToolNotAuthorizedError(
                {**decision, "allowed": False, "level": "credential",
                 "reason": "凭据材料无效"})
        return material

    # -- 健康检查 / 异常中心 --------------------------------------------
    def _open_incident(self, account_id, kind, detail=""):
        account_id = display_text_or(account_id)
        kind = display_text_or(kind) or "probe_failed"
        detail = detail_text(detail)
        with self._conn() as c:
            existing = c.execute(
                "SELECT id FROM connection_health_incidents"
                " WHERE account_id=? AND kind=? AND status='open'",
                (account_id, kind)).fetchone()
            if existing:
                return int(existing["id"])
            cur = c.execute(
                "INSERT INTO connection_health_incidents(account_id,kind,"
                "detail,status,opened_at) VALUES(?,?,?,'open',?)",
                (account_id, kind, detail, time.time()))
            return int(cur.lastrowid)

    def _resolve_incidents(self, account_id):
        with self._conn() as c:
            c.execute(
                "UPDATE connection_health_incidents SET status='resolved',"
                "resolved_at=? WHERE account_id=? AND status IN"
                " ('open','acknowledged')",
                (time.time(), account_id))

    def health_check(self, account_id: str, *,
                     probe: Optional[Callable] = None,
                     actor: str = "health") -> Dict[str, Any]:
        """健康检查，严格区分本地与上游：

        * 本地检查（默认）：凭据存在/未过期/非撤销指纹。只证明
          本地凭据在位，scope="local"，不冒充上游探活，本地 ok
          绝不把 saved_unverified/degraded/expired/invalid 升为
          connected（已 connected 的保持不变）。
        * 上游检查（注入 probe(account, raw)）：真实上游校验，
          scope="upstream"；成功才置 connected 并关异常单，
          失败转 degraded/expired/invalid 并开异常单。
        本地明确失败（凭据缺失/撤销重放/过期）无论有无 probe
        都如实降级。
        """
        actor = actor_or_none(actor) or "health"
        account = self._require(account_id)
        if account["status"] in ("not_connected", "revoked", "disabled",
                                 "pending_authorization"):
            return {**account, "health": {
                "ok": False, "checked": False, "scope": "none",
                "upstream_checked": False, "local_ok": None,
                "detail": f"status_{account['status']}_not_checked"}}
        ref = account["credential_ref"]
        # B14 单权威：三级授权已按 DB 行归属裁定，vault 只存材料。
        raw = self.vault.get(ref) if ref else None
        local_ok, detail, kind = True, "local_credential_ok", ""
        if not raw and account["auth_method"] == LOCAL_RUNTIME_AUTH:
            # 无凭据本地运行时：本地面无凭据可查，健康只看注入的
            # 运行时 probe（无 probe 时如实标未探活、不降级）。
            detail = "local_runtime_no_credential"
        elif not raw:
            local_ok, detail, kind = False, "credential_missing", "credential_missing"
        else:
            fingerprint = credential_fingerprint(
                account["service_id"], _material_from_stored(raw))
            if self._is_revoked_fingerprint(fingerprint):
                local_ok, detail, kind = (False, "revoked_credential_present",
                                          "revoked_credential_replay")
            else:
                doc = credential_doc_or_none(raw) or {}
                if doc.get("expires_at"):
                    try:
                        from src.common.expiry import epoch_expired

                        if epoch_expired(doc["expires_at"]):
                            local_ok, detail, kind = (False, "token_expired",
                                                      "token_expired")
                    except (TypeError, ValueError):
                        local_ok, detail, kind = (
                            False, "corrupt_expires_at",
                            "corrupt_expires_at")
        ok = local_ok
        upstream_checked = bool(local_ok and probe is not None)
        if upstream_checked:
            try:
                result = probe(account, raw)
            except Exception:
                result = (False, "probe_failed", "probe_failed")
            if result is None:
                # probe 无法确认（无验证能力/网络不通）：按本地
                # 检查口径，不升格也不降级。
                upstream_checked = False
            else:
                judged_probe = probe_result_or_none(result)
                if judged_probe is None:
                    ok, detail, kind = False, "probe_failed", \
                        "probe_failed"
                else:
                    ok, detail, kind = judged_probe
        now = time.time()
        if ok and upstream_checked:
            with self._conn() as c:
                self._set_status(c, account_id, "connected",
                                 connected_at=now,
                                 last_health_at=now, health_detail=detail)
                self._audit(c, account_id, "health_ok", actor, detail)
            self._resolve_incidents(account_id)
        elif ok:
            # 本地 ok：状态原样保留，只记本地检查时间与口径。
            detail = ("local_runtime_probe_not_run"
                      if account["auth_method"] == LOCAL_RUNTIME_AUTH
                      else "local_credential_ok_upstream_not_checked")
            with self._conn() as c:
                self._set_status(c, account_id, account["status"],
                                 last_health_at=now, health_detail=detail)
                self._audit(c, account_id, "health_local_ok", actor, detail)
        else:
            target = ("expired" if kind == "token_expired"
                      else "invalid" if kind in (
                          "credential_missing",
                          "revoked_credential_replay")
                      else "degraded")
            with self._conn() as c:
                self._set_status(c, account_id, target,
                                 last_health_at=now, health_detail=detail)
                self._audit(c, account_id, "health_failed", actor,
                            f"{kind}:{detail}"[:400])
            self._open_incident(account_id, kind or "probe_failed", detail)
        out = self._require(account_id)
        out["health"] = {
            "ok": ok, "checked": True,
            "scope": "upstream" if upstream_checked else "local",
            "upstream_checked": upstream_checked,
            "local_ok": local_ok,
            "detail": detail, "kind": kind or None}
        return out

    def health_check_all(self, *, probe: Optional[Callable] = None,
                         actor: str = "health", **filters
                         ) -> List[Dict[str, Any]]:
        return [self.health_check(a["account_id"], probe=probe,
                                  actor=actor)
                for a in self.list_accounts(**filters)
                if a["status"] in ("connected", "degraded", "expired",
                                   "invalid", "saved_unverified")]

    @staticmethod
    def _incident_out(r) -> Dict[str, Any]:
        status = r["status"] if type(r["status"]) is str and r[
            "status"] in ("open", "acknowledged", "resolved") \
            else "open"
        return {
            "id": status_count(r["id"]),
            "account_id": display_text_or(r["account_id"]),
            "kind": display_text_or(r["kind"]) or "probe_failed",
            "detail": detail_text(r["detail"]),
            "status": status,
            "opened_at": status_moment_or_none(r["opened_at"]),
            "resolved_at": status_moment_or_none(r["resolved_at"]),
            "ack_by": display_text_or(r["ack_by"]),
        }

    def incidents(self, *, status: Optional[str] = "open",
                  account_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if status is not None and status not in (
                "open", "acknowledged", "resolved"):
            return []
        if account_id is not None \
                and display_text_or(account_id) != account_id:
            return []
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM connection_health_incidents"
                " WHERE (? IS NULL OR status=?)"
                " AND (? IS NULL OR account_id=?)"
                " ORDER BY id DESC LIMIT 1000",
                (status, status, account_id, account_id)).fetchall()
        return [self._incident_out(r) for r in rows]

    def ack_incident(self, incident_id: int, actor: str = ""
                     ) -> Dict[str, Any]:
        judged_id = incident_id_or_none(incident_id)
        if judged_id is None:
            raise AccountNotFoundError("没有待处理异常单")
        incident_id = judged_id
        actor = actor_or_none(actor) or ""
        with self._conn() as c:
            cur = c.execute(
                "UPDATE connection_health_incidents"
                " SET status='acknowledged', ack_by=?"
                " WHERE id=? AND status='open'", (actor, incident_id))
            if cur.rowcount == 0:
                raise AccountNotFoundError(
                    f"没有待处理异常单：{incident_id}")
            row = c.execute(
                "SELECT * FROM connection_health_incidents WHERE id=?",
                (incident_id,)).fetchone()
        return self._incident_out(row)

    def resolve_incident(self, incident_id: int, actor: str = ""
                         ) -> Dict[str, Any]:
        judged_id = incident_id_or_none(incident_id)
        if judged_id is None:
            raise AccountNotFoundError("没有待处理异常单")
        incident_id = judged_id
        actor = actor_or_none(actor) or ""
        with self._conn() as c:
            cur = c.execute(
                "UPDATE connection_health_incidents SET status='resolved',"
                "resolved_at=?, ack_by=? WHERE id=?"
                " AND status IN ('open','acknowledged')",
                (time.time(), actor, incident_id))
            if cur.rowcount == 0:
                raise AccountNotFoundError(
                    f"没有待处理异常单：{incident_id}")
            row = c.execute(
                "SELECT * FROM connection_health_incidents WHERE id=?",
                (incident_id,)).fetchone()
        return self._incident_out(row)

    def exception_center(self, **filters) -> Dict[str, Any]:
        """异常中心：待处理账号（降级/过期/无效/待授权）+ 未关异常单
        + 九状态动态计数。撤销/停用是人为状态，不进异常。"""
        # 选取/计数判定唯一权威 TS 核心（dual127 A）：attention
        # 状态集、open/acknowledged 且账号可见的 incident 选取、
        # 九状态计数全归 TS；账号/incident 行不进 IPC，Python
        # 只送状态串+可见布尔并按索引回填。核心不可用
        # fail-closed 不编造异常结论。
        from src.dual_engine import connect_apps_summary as _core

        accounts = self.list_accounts(**filters)
        visible_ids = {a["account_id"] for a in accounts}
        incidents = self.incidents(status=None)
        from src.common.summary_value import (
            connect_exceptions_verdict_or_none)
        verdict = connect_exceptions_verdict_or_none(
            _core.judge_or_python_error("exceptions", {
                "statuses": [_core.status_fact(a["status"])
                             for a in accounts],
                "incidents": [{
                    "status": _core.status_fact(i["status"]),
                    "visible": i["account_id"] in visible_ids,
                } for i in incidents]}), len(accounts), len(incidents))
        if verdict is None:
            raise _core.ConnectAppsSummaryContractError(
                "connect apps summary core refused: "
                "malformed verdict")
        return {
            "attention_accounts": [accounts[i] for i in
                                   verdict["attention_indices"]],
            "open_incidents": [incidents[i] for i in
                               verdict["open_incident_indices"]],
            "status_counts": _core.counts_from_entries(
                verdict["count_entries"]),
            "needs_attention": verdict["needs_attention"],
            "open_incident_count": verdict["open_incident_count"]}


def service_from_center(center: Any) -> ConnectAppsService:
    """执行面入口：旧条目先等价迁入账号，再走账号面取用。"""
    svc = ConnectAppsService(center)
    try:
        svc.migrate_legacy_entries(actor="execution-migration")
    except Exception:  # noqa: BLE001 - 迁移失败账号面如实无连接
        pass
    return svc


def account_token(center: Any, service_id: str,
                  space_id: Optional[str] = None) -> str:
    return service_from_center(center).valid_access_token_for_service(
        service_id, space_id=space_id)


def account_connected(center: Any, service_id: str,
                      space_id: Optional[str] = None) -> bool:
    svc = service_from_center(center)
    return svc._account_for_service(service_id, space_id) is not None


def slack_account_credentials(
        center: Any, space_id: Optional[str] = None
) -> Optional[Dict[str, str]]:
    svc = service_from_center(center)
    raw = svc.credential_material_for_service("slack", space_id)
    if not raw:
        return None
    from src.common.atomic_value import strict_json_loads
    _ok, stored = strict_json_loads(raw)
    if not _ok or type(stored) is not dict:
        return None
    token = credential_or_none(stored.get("access_token"), space=True) or credential_or_none(stored.get("bot_token"), space=True) or ""
    secret = credential_or_none(stored.get("signing_secret"), space=True) or ""
    if not token or not secret:
        return None
    return {"bot_token": token, "signing_secret": secret}
