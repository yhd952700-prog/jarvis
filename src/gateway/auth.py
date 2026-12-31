"""Console authentication: exchange a credential for a bearer token.

Why this is a separate module, with a separate secret store
-----------------------------------------------------------
The Identity Kernel is the single authority on *who is human*
(:func:`src.kernels.identity.is_human_identity`: ``metadata["kind"] ==
"human"`` **and** status ``ACTIVE``). This module does not duplicate that
authority -- it *asks* the kernel. What it adds is the transport concern the
console needs and the kernel must not grow: turning a presented credential
into a short-lived signed token, and taking it away again.

Secrets therefore live in their own store rather than in the identity store
for two concrete reasons:

* the kernel's persistence layer records *registration facts* (who, which
  scope, registered since when). Putting password material there would make
  every identity consumer a holder of secrets;
* it keeps the identity store's on-disk schema unchanged, so no existing
  deployment needs a migration.

Endpoints
---------
``POST /v1/auth/login``    credential -> access token
``GET  /v1/auth/me``       token -> the identity behind it
``POST /v1/auth/logout``   revoke the presented token (idempotent)
``GET  /v1/auth/config``   what the login page needs to explain itself

The same token then unlocks the Policy endpoints, because
``require_human_principal`` resolves the principal from ``Authorization:
Bearer`` -- and this module issues tokens it accepts.

Fail-closed (OD-010)
--------------------
With no secret store, or no credential for a principal, **login is
impossible**. ``GET /v1/auth/config`` reports that state plainly so the login
page can explain it instead of failing opaquely. Booting the server never
creates a store, and no code path ever falls back to a machine identity.

Three clients, one session
--------------------------
The console ships as desktop / web / mobile presentations of one app. That is
a *presentation* difference, not an authentication one: all three call the
same endpoint and carry the same bearer token. ``LoginRequest.client`` records
which one signed in, so a token in the audit log is attributable to a device
class.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import secrets as _secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Tuple

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from src.common.sqlite_connection import connect_sqlite
from src.common.base64_codec import b64_decode as _unb64, b64_encode as _b64
from src.common.ttl_value import env_ttl_seconds
from src.common.retry_value import retry_after_seconds_or_default
from src.common.throttle_value import (
    judged_failure_stamps, judged_rowid, judged_throttle_key,
    judged_throttle_keys, judged_throttle_limit)
from src.common.credential_value import (
    clean_credential_record, iterations_or_none, principal_or_empty,
    salt_or_none, secret_or_empty,
)
from src.common.atomic_write import (
    atomic_write_bytes,
    atomic_write_text,
    exclusive_file_lock,
    read_bounded_bytes,
    read_text_with_retry,
)

from .account_context import AccountContext, require_account_principal
from .policy import extract_bearer_token, require_bearer_payload

# proof37/43: formal auth ops not deprecated; refresh formal at /v1/me/session/refresh.
router = APIRouter(prefix="/v1", tags=["auth"])
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

#: Path to the credential file. Unset (or missing) means nobody can log in.
AUTH_SECRETS_FILE_ENV = "JARVIS_AUTH_SECRETS_FILE"

#: Access-token lifetime in seconds.
AUTH_TTL_ENV = "JARVIS_AUTH_TTL_SECONDS"

#: Refresh-token lifetime in seconds.
AUTH_REFRESH_TTL_ENV = "JARVIS_AUTH_REFRESH_TTL_SECONDS"

#: 0.4.6 统一口径（见 docs/jwt-token-policy.md）：access 15 分钟 +
#: refresh 7 天轮换，与 ``src/security/jwt_handler.py`` 的默认值一致。
#: 旧的网关 12 小时单令牌退役：12 小时无刷新、无轮换，令牌泄露后有效
#: 期太长；15 分钟 access + 可吊销、可轮换的 refresh 是更短的暴露窗口。
#: 已签发的旧 12 小时令牌按其自身 exp 继续有效到过期，不会被提前作废。
DEFAULT_TTL_SECONDS = 15 * 60
DEFAULT_REFRESH_TTL_SECONDS = 7 * 24 * 3600
MIN_TTL_SECONDS = 60
MAX_TTL_SECONDS = 7 * 24 * 3600
MIN_REFRESH_TTL_SECONDS = 3600
MAX_REFRESH_TTL_SECONDS = 30 * 24 * 3600

PBKDF2_ALGO = "pbkdf2_hmac_sha256"

#: Matches ``src.security.encryption``'s PBKDF2 default. The cost is paid once
#: per login, not per request.
PBKDF2_ITERATIONS = 600_000
SALT_BYTES = 16

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SECRETS_PATH = _REPO_ROOT / "config" / "auth_secrets.json"

#: Client classes the console ships. Recorded on the token, never used to
#: grant or deny -- all three are equally authenticated.
CLIENT_MODES = ("desktop", "web", "mobile")

#: 登录请求级预算（秒），环境变量 ``JARVIS_LOGIN_TIMEOUT_SECONDS`` 可覆盖。
#: 凭据校验（PBKDF2 600k 次 + SQLite 读 + 审计写）是同步阻塞工作，FastAPI
#: 把它放在线程池里跑；满载（CPU 打满/线程池排队）时没有预算，登录请求会
#: 无限挂起、界面一直转圈，只能重启（P0，见 RELEASE-RUNBOOK.md §8 已知
#: 问题 5）。30 秒是"平时一次登录远不到 1 秒，满载时也不该让人无限等"
#: 的折中：超时后回 504「登录超时，请重试」，用户可重试，而不是重启。
#: 注意：``asyncio.wait_for`` 取消的是等待，不是底下的线程 —— 超时后那
#: 次校验仍可能在后台跑完（令牌已签发、审计已写），重试会再签一个新令牌；
#: 旧令牌有效但客户端不知道它存在，与"超时后重试"的常规语义一致。
LOGIN_TIMEOUT_ENV = "JARVIS_LOGIN_TIMEOUT_SECONDS"
DEFAULT_LOGIN_TIMEOUT_SECONDS = 30.0
MIN_LOGIN_TIMEOUT_SECONDS = 1.0
MAX_LOGIN_TIMEOUT_SECONDS = 300.0


def login_timeout_seconds() -> float:
    """读取登录请求级预算；非法/越界值退回默认 30 秒（每次调用都重读）。"""
    raw = (os.environ.get(LOGIN_TIMEOUT_ENV) or "").strip()
    if raw:
        try:
            value = float(raw)
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            return max(
                MIN_LOGIN_TIMEOUT_SECONDS,
                min(MAX_LOGIN_TIMEOUT_SECONDS, value),
            )
    return DEFAULT_LOGIN_TIMEOUT_SECONDS


# Brute-force throttle. Counters live in SQLite (``login_throttle.sqlite3``,
# next to the audit DB but a separate file), so a restart does **not** reset
# the 5-in-300s window -- an attacker can no longer clear a lockout by
# crashing/restarting the server.
#
# 检测面（2026-11-13 核实）：旧 ``audit_trail.py`` 删掉后，暴力登录的“看见”
# 并没有丢——每次失败登录都写主线审计（``_audit("login_denied", ...)`` →
# ``src/kernels/audit``，action=login、结果 denied），在「操作记录」页按
# 操作类型 login + 结果 denied 就能筛出谁在撞密码；防锁（5 次/300 秒）与
# Owner 解锁（``POST /auth/throttle/unlock``）都在。所以不重做检测器，
# 只在这里写清去向，免得后人以为能力丢了又造一套。
#
# Timestamps are wall-clock epoch seconds: ``time.monotonic()`` is meaningless
# across restarts. A system-clock rollback can only shorten the window, and
# only for someone able to move the machine clock.
#
# If the throttle DB is ever unusable (permissions, disk full), the counter
# falls back to the in-process dict so login itself never breaks -- the
# fallback is logged, and the window then behaves like the old in-memory one
# until the DB is writable again.
MAX_FAILURES = 5
#: 同一来源 IP 在窗口内的尝试上限（跨账号喷洒的闸）。比单账号宽，
#: 给共享出口（办公室 NAT）留余量；成功登录会释放自己那条预留，
#: 只有失败尝试留在计数里。
MAX_FAILURES_PER_IP = 20
FAILURE_WINDOW_SECONDS = 300

#: Explicit override for the throttle DB (tests / operators).
THROTTLE_DB_ENV = "JARVIS_LOGIN_THROTTLE_DB"

_failures: Dict[str, List[float]] = {}
_failures_lock = threading.Lock()


def _throttle_db_path() -> Path:
    """Resolve ``login_throttle.sqlite3`` next to the audit DB.

    Priority: ``JARVIS_LOGIN_THROTTLE_DB`` env, then the data dir
    (``JARVIS_DATA_DIR``), then the shared store-path fallback.
    """
    explicit = (os.environ.get(THROTTLE_DB_ENV) or "").strip()
    if explicit:
        return Path(explicit)
    from src.common.data_paths import data_root, resolve_store_path

    root = data_root()
    if root is not None:
        return root / "login_throttle.sqlite3"
    return Path(
        resolve_store_path(
            "login_throttle.sqlite3",
            Path.home() / ".jarvis" / "login_throttle.sqlite3",
            env_var=THROTTLE_DB_ENV,
        )
    )


def _throttle_connect() -> sqlite3.Connection:
    path = _throttle_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect_sqlite(str(path), timeout=5.0, check_same_thread=False)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS login_failures ("
        " principal TEXT NOT NULL, failed_at REAL NOT NULL)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_login_failures_principal"
        " ON login_failures (principal, failed_at)"
    )
    conn.commit()
    return conn


class AuthError(Exception):
    """A login failure carrying the HTTP status the endpoint should report."""

    def __init__(self, status_code: int, detail: Any, headers: Optional[Dict[str, str]] = None):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.headers = headers


# ---------------------------------------------------------------------------
# Credential hashing (stdlib only -- the kernel line stays dependency-free)
# ---------------------------------------------------------------------------


def hash_credential(
    secret: str,
    *,
    salt: Optional[bytes] = None,
    iterations: int = PBKDF2_ITERATIONS,
) -> Dict[str, Any]:
    """Derive a storable credential record. Never returns the plaintext."""
    secret = secret_or_empty(secret)
    if not secret:
        raise ValueError("secret must not be empty")
    judged = iterations_or_none(iterations)
    if judged is None:
        raise ValueError("iterations must be a bounded positive integer")
    iterations = judged
    if salt is None:
        salt = _secrets.token_bytes(SALT_BYTES)
    else:
        salt = salt_or_none(salt)
        if salt is None:
            raise ValueError("salt must be 8..64 bytes")
    digest = hashlib.pbkdf2_hmac("sha256", secret.encode("utf-8"), salt, iterations)
    return {
        "algo": PBKDF2_ALGO,
        "iterations": iterations,
        "salt": _b64(salt),
        "hash": _b64(digest),
    }


def verify_credential(secret: str, record: Optional[Dict[str, Any]]) -> bool:
    """Constant-time credential check. Any malformed record is a refusal."""
    if not isinstance(record, dict):
        return False
    secret = secret_or_empty(secret)
    if not secret:
        return False
    try:
        if record.get("algo") != PBKDF2_ALGO:
            return False
        iterations = iterations_or_none(record.get("iterations"))
        if iterations is None:
            return False
        raw_salt, raw_hash = record.get("salt"), record.get("hash")
        if not isinstance(raw_salt, str) or not isinstance(raw_hash, str):
            return False
        salt = _unb64(raw_salt)
        expected = _unb64(raw_hash)
        if not salt or len(salt) > 64 or len(expected) != 32:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", secret.encode("utf-8"), salt, iterations
        )
    except Exception:  # noqa: BLE001 - a broken record is a denial, not a crash
        return False
    return hmac.compare_digest(digest, expected)


#: Burned when the principal has no credential, so an unknown principal costs
#: the same wall-clock time as a known one. Without this, response latency
#: enumerates which principals exist.
_DUMMY_SALT = b"jarvis-auth-timing-pad"


def _burn_equivalent_time(secret: str) -> bool:
    hashlib.pbkdf2_hmac(
        "sha256", (secret or "").encode("utf-8"), _DUMMY_SALT, PBKDF2_ITERATIONS
    )
    return False


def credential_ownership(record: Optional[Dict[str, Any]]):
    """记录内归属 dict/None；损坏归属按未知 Space 绑定 fail-closed。

    旧记录无 ownership = global_legacy（全局可见、标注未隔离）。
    损坏值绝不放宽成 legacy：返回哨兵 space，任何真实 Space 都
    不匹配（Owner 不限域仍可改绑修复）。
    """
    if not isinstance(record, dict):
        return None
    raw = record.get("ownership")
    if raw is None:
        return None
    from src.security.secret_store import normalize_ownership
    try:
        return normalize_ownership(raw)
    except Exception:  # noqa: BLE001 - 损坏归属 fail-closed
        return {"space_id": "\x00corrupt-ownership"}


def _assert_ownership_space(meta) -> None:
    """归属写入 Space/员工存在校验：不存在/员工跨 Space LookupError、company 配对
    不一致 IsolationError；meta 空（global_legacy）放行。调用方
    须在写事务/备份前调用，拒绝零落库。"""
    if meta:
        from src.company_space import assert_ownership_space_exists
        assert_ownership_space_exists(meta)


def describe_credential(record: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Safe-to-display view. Never leaks salt/hash/plaintext; ownership
    is ids only, legacy labelled global_legacy/isolated=False."""
    from src.security.secret_store import ownership_view
    if not isinstance(record, dict) or not record:
        return {"configured": False}
    algo = record.get("algo")
    return {
        "configured": True,
        "algo": algo if isinstance(algo, str) and len(algo) <= 64 else None,
        "iterations": iterations_or_none(record.get("iterations")),
        "ownership": ownership_view(credential_ownership(record))
        if not str((credential_ownership(record) or {}).get("space_id", ""))
        .startswith("\x00") else {
            "scope": "space", "space_id": None, "company_id": None,
            "agent_id": None, "isolated": True, "corrupt": True},
    }


# ---------------------------------------------------------------------------
# Secret store
# ---------------------------------------------------------------------------


class CredentialStoreError(RuntimeError):
    """凭据库写入事务失败。

    调用方必须把这条异常当成"本次修改没有落盘"，不能像以前那样拿到
    ``False`` 后继续宣称注册/恢复成功 —— 那正是"多账号注册后互相覆盖、
    甚至把文件写坏"的来源。
    """


#: 同进程内所有 ``CredentialFileStore`` 实例共享的写锁。实例级锁挡不住"每个脚本/请求
#: new 一个 store"的真实路径；Windows ``msvcrt`` 的 region lock 又是进程级的，
#: 同进程内二次加锁会直接失败，所以进程内必须先串行。
_PROCESS_WRITE_LOCK = threading.Lock()


class CredentialFileStore:
    """Read/write access to the credential file.

    Deliberately **not** cached: rotating a credential takes effect on the
    next login, and a stale in-memory copy of password material is exactly the
    kind of state worth not having.

    写入事务：进程锁 → OS 文件锁 → 锁内**重读磁盘** → 合并本次修改 → 唯一
    临时文件 + fsync + 重试 replace。任何一步失败都抛
    :class:`CredentialStoreError`，绝不把"没写进去"吞成 ``True``。
    """

    def __init__(self, path: str):
        self.path = str(path or "")

    # ---- reading -------------------------------------------------------

    def available(self) -> bool:
        return bool(self.path) and os.path.isfile(self.path)

    def _read_entries(self, *, strict: bool) -> Dict[str, Dict[str, Any]]:
        """读回 ``{principal: record}``。

        ``strict=False``（登录读路径）遇到任何问题返回 ``{}``（fail-closed）；
        ``strict=True``（写事务内）必须抛错 —— 把损坏文件当成空库再整份覆盖，
        会让所有账号的凭据一起消失。
        """
        if not self.available():
            return {}
        try:
            document = json.loads(read_text_with_retry(self.path))
        except Exception as exc:  # noqa: BLE001 - config problem, not a crash
            if strict:
                raise CredentialStoreError(
                    f"读取凭据库失败（{self.path}）：{type(exc).__name__}: {exc}；"
                    "为避免用空快照覆盖已有凭据，本次写入已拒绝"
                ) from exc
            logger.error(
                "could not read %s (%r): %s -- NOBODY can log in",
                AUTH_SECRETS_FILE_ENV, self.path, exc,
            )
            return {}

        # Accept {"credentials": {...}} (canonical) or a bare mapping (handy
        # for one-line operator edits). Anything else is a refusal.
        if isinstance(document, dict) and isinstance(document.get("credentials"), dict):
            entries = document["credentials"]
        elif isinstance(document, dict):
            entries = document
        else:
            if strict:
                raise CredentialStoreError(
                    f"凭据库结构不合法（{self.path}）：期望 JSON 对象，"
                    f"实际 {type(document).__name__}；本次写入已拒绝"
                )
            logger.error(
                "%s (%r) must be an object -- got %s",
                AUTH_SECRETS_FILE_ENV, self.path, type(document).__name__,
            )
            return {}

        return {
            str(principal): record
            for principal, record in entries.items()
            if isinstance(record, dict)
        }

    def load(self) -> Dict[str, Dict[str, Any]]:
        """Return ``{principal: record}``. Any problem yields ``{}`` (fail-closed)."""
        return self._read_entries(strict=False)

    def credential_for(self, principal: str,
                       space_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """取记录；space_id=None 不限域（登录/Owner 旧路径），给定
        Space（含 ""）时他 Space 记录不可见（中性 None）；legacy
        记录仍可见（标注见 describe/list_metadata）。"""
        pid = principal_or_empty(principal)
        if not pid:
            return None
        record = self.load().get(pid)
        if record is None or space_id is None:
            return record
        from src.security.secret_store import ownership_visible_to
        return record if ownership_visible_to(
            credential_ownership(record), space_id) else None

    def list_metadata(self, space_id: Optional[str] = None) -> list:
        """主体+归属标签列表，永不含 salt/hash/明文。"""
        out = []
        for principal in sorted(self.load()):
            record = self.credential_for(principal, space_id=space_id)
            if record is not None:
                out.append({"principal": principal,
                            **describe_credential(record)})
        return out

    def set_ownership(self, principal: str, ownership: Any) -> bool:
        """改绑/解绑归属（不触碰口令哈希，幂等）；主体不存在 False。

        迁移/回滚：归属只是记录内加法字段，删字段即回 global_legacy；
        旧代码读记录忽略多余字段。写前备份见 set_credential 同事务
        原子写（整文件替换，失败抛错不半截）。
        """
        pid = principal_or_empty(principal)
        if not pid or not self.path:
            return False
        from src.security.secret_store import normalize_ownership
        meta = normalize_ownership(ownership)
        _assert_ownership_space(meta)
        with self._write_transaction():
            entries = self._read_entries(strict=True)
            if pid not in entries:
                return False
            self._backup_once_before_ownership()
            if meta is None:
                entries[pid].pop("ownership", None)
            else:
                entries[pid]["ownership"] = meta
            self._write(entries)
        return True

    # ---- writing (used by scripts/register_human_identity.py) ----------

    @contextmanager
    def _write_transaction(self) -> Iterator[None]:
        """进程锁 → OS 文件锁；整个「读全量 → 改 → 覆盖写」都在锁内。"""
        with _PROCESS_WRITE_LOCK:
            with exclusive_file_lock(f"{self.path}.lock", description="凭据库"):
                yield

    def _backup_once_before_ownership(self) -> None:
        """首次写归属前备份原凭据文件（已有备份不覆盖，幂等）。

        回滚=停服后备份覆盖原文件，或删记录 ownership 字段回
        global_legacy；口令哈希本身从不因归属迁移而改动/删除。
        调用方须在写事务锁内。
        """
        if not self.path or not os.path.isfile(self.path):
            return
        backup = f"{self.path}.pre-secret-space-rest.bak"
        if os.path.exists(backup):
            return
        import shutil
        shutil.copyfile(self.path, backup)
        try:
            os.chmod(backup, 0o600)
        except OSError:
            pass

    def _write(self, entries: Dict[str, Dict[str, Any]]) -> None:
        """原子替换文件；失败抛错，绝不留下半截凭据库。"""
        document = {"version": 1, "credentials": entries}
        text = json.dumps(
            document, ensure_ascii=False, indent=2, sort_keys=True
        ) + "\n"
        try:
            atomic_write_text(self.path, text)
        except Exception as exc:  # noqa: BLE001
            logger.error("could not write %r: %s", self.path, exc)
            raise CredentialStoreError(
                f"凭据库写入失败（{self.path}）：{type(exc).__name__}: {exc}；"
                "已重试仍无法原子替换，本次修改未落盘"
            ) from exc
        self._restrict_permissions()

    def _restrict_permissions(self) -> None:
        """创建/覆盖后立即把凭据库收紧为“仅当前用户 + 去继承”。

        为什么必须在写入之后就做，而不是等启动器事后补：``atomic_write_text``
        是“同目录临时文件 + 原子替换”，新文件的 ACE 继承自父目录。安装副本的
        ``%LOCALAPPDATA%\\Jarvis\\data\\config`` 会继承 ``CodexSandboxUsers`` /
        ``Administrators``，凭据库（口令 PBKDF2 材料）因此对同机其它沙箱用户
        可读——0.1.1 装出来的 ``auth_secrets.json`` 正是这个状态。

        收紧失败只告警、不打断注册/改密（可用性优先），但告警必须带路径，
        不允许静默放过。
        """
        from ..common.windows_acl import (
            acl_is_current_user_only,
            tighten_current_user_only,
        )

        path = Path(self.path)
        try:
            tightened = tighten_current_user_only(path)
            protected = acl_is_current_user_only(path)
        except Exception:  # noqa: BLE001 - ACL 是加固步骤，不能反过来阻断登录
            logger.warning("凭据库 ACL 收紧异常：%s", path, exc_info=True)
            return
        if not (tightened and protected):
            logger.warning(
                "凭据库 ACL 未达「仅当前用户」：%s（tightened=%s protected=%s）；"
                "请检查 %s 的继承权限",
                path, tightened, protected, path.parent,
            )

    def set_credential(
        self, principal: str, secret: str, *, iterations: int = PBKDF2_ITERATIONS,
        ownership: Any = None, space_id: Optional[str] = None,
        company_id: Optional[str] = None, agent_id: Optional[str] = None,
    ) -> bool:
        """设/轮换口令。归属默认保留既有（轮换不丢不造）；显式
        ownership dict 绑定、ownership={} 解绑；space/company/agent
        任一给出按三字段绑定（company/agent 无 space 拒绝）。"""
        pid = principal_or_empty(principal)
        secret = secret_or_empty(secret)
        if not pid or not secret or not self.path:
            return False
        if iterations_or_none(iterations) is None:
            return False
        from src.security.secret_store import normalize_ownership
        if space_id is not None or company_id is not None or agent_id is not None:
            meta = normalize_ownership({"space_id": space_id,
                                        "company_id": company_id,
                                        "agent_id": agent_id})
            bind = True
        elif ownership is not None:
            meta = normalize_ownership(ownership)
            bind = True
        else:
            meta, bind = None, False
        if bind:
            _assert_ownership_space(meta)
        # PBKDF2 很慢：在锁外算好，锁内只做短事务。
        record = hash_credential(secret, iterations=iterations)
        with self._write_transaction():
            entries = self._read_entries(strict=True)
            if bind:
                self._backup_once_before_ownership()
                if meta is not None:
                    record["ownership"] = meta
            elif pid in entries:
                old = credential_ownership(entries[pid])
                if old and not str(old.get("space_id", "")).startswith("\x00"):
                    record["ownership"] = old
                elif isinstance(entries[pid].get("ownership"), dict):
                    record["ownership"] = entries[pid]["ownership"]
            entries[pid] = record
            self._write(entries)
        return True

    def export_credentials(self, principals: Optional[list] = None,
                           space_id: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """备份导出：按主体过滤后的凭据记录（PBKDF2 哈希，不含明文口令）。

        迁移认领后必须能"用原密码登录"（N17）；口令哈希只会进入口令加密的
        凭据包，不写盘、不落日志、不进审计。``principals=None`` 表示全量。
        """
        entries = self._read_entries(strict=False)
        if space_id is not None:
            from src.security.secret_store import ownership_visible_to
            entries = {k: v for k, v in entries.items()
                       if ownership_visible_to(credential_ownership(v), space_id)}
        if principals is None:
            return dict(entries)
        if isinstance(principals, str):
            principals = [principals]
        if not isinstance(principals, (list, tuple, set, frozenset)):
            return {}
        allowed = {pid for pid in
                   (principal_or_empty(item) for item in principals) if pid}
        return {key: value for key, value in entries.items() if key in allowed}

    def import_credentials(self, entries: Dict[str, Dict[str, Any]]) -> int:
        """备份恢复入口：合并（同 principal 覆盖）凭据记录，返回写入条数。"""
        if not isinstance(entries, dict):
            return 0
        incoming = {}
        for k, v in entries.items():
            pid = principal_or_empty(k)
            record = clean_credential_record(v)
            if not pid or record is None:
                continue
            if record.get("ownership") is not None:
                # 导入归属须合法；损坏/假绑定整条拒绝，不静默降 legacy
                from src.security.secret_store import normalize_ownership
                meta = normalize_ownership(record["ownership"])
                if meta is None:
                    record.pop("ownership", None)
                else:
                    # 恢复路径保留：备份包不含 company_space，Space
                    # 可能尚未在本机重建；拒绝导入会锁死迁移/回滚。
                    # 归属原样恢复（形态仍校验），登录省略 Space
                    # 上下文仍可用，Owner 可事后改绑/解绑。
                    record["ownership"] = meta
            incoming[pid] = record
        if not incoming or not self.path:
            return 0
        with self._write_transaction():
            current = self._read_entries(strict=True)
            current.update(incoming)
            self._write(current)
        return len(incoming)

    def remove_credential(self, principal: str) -> bool:
        pid = principal_or_empty(principal)
        if not pid or not self.path:
            return False
        with self._write_transaction():
            entries = self._read_entries(strict=True)
            if pid not in entries:
                return False
            entries.pop(pid)
            self._write(entries)
        return True


def resolve_secret_store() -> CredentialFileStore:
    """Locate the credential file.

    0.4.6 起默认路径迁到数据目录（``%LOCALAPPDATA%\\Jarvis\\data\\config\\
    auth_secrets.json``，Linux 下为 ``$JARVIS_DATA_DIR/config/auth_secrets.json``），
    不再默认落在仓库 ``config/`` 里。优先级：

    1. 显式环境变量 ``JARVIS_AUTH_SECRETS_FILE``；
    2. 数据目录新位置 ``config/auth_secrets.json``（存在即用）；
    3. 数据目录旧位置 ``auth_secrets.json``（0.4.6 之前已迁过去的部署，
       继续用，不静默换地方）；
    4. 数据目录新位置（不存在时作为新默认，并把仓库旧文件**复制**过去，
       原文件保留不删，复制失败也不阻断登录）；
    5. 未设数据目录时保持仓库 ``config/auth_secrets.json``（开发模式原样）。
    """
    from src.common.data_paths import data_root, resolve_store_path

    explicit = (os.environ.get(AUTH_SECRETS_FILE_ENV) or "").strip()
    if explicit:
        return CredentialFileStore(explicit)
    root = data_root()
    if root is not None:
        new_path = root / "config" / "auth_secrets.json"
        old_data_path = root / "auth_secrets.json"
        if new_path.is_file():
            return CredentialFileStore(str(new_path))
        if old_data_path.is_file():
            return CredentialFileStore(str(old_data_path))
        if DEFAULT_SECRETS_PATH.is_file():
            # 一次性迁移：仓库旧文件复制到数据目录新位置，原文件保留。
            try:
                new_path.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_bytes(
                    new_path,
                    read_bounded_bytes(
                        DEFAULT_SECRETS_PATH, 16 * 1024 * 1024))
                logger.info(
                    "凭据文件已从仓库 config/ 迁移到数据目录：%s（原文件保留）",
                    new_path,
                )
            except OSError as exc:  # noqa: BLE001 - 迁移失败用旧位置继续登录
                logger.warning("凭据文件迁移到数据目录失败：%s；继续使用仓库旧文件", exc)
                return CredentialFileStore(str(DEFAULT_SECRETS_PATH))
        return CredentialFileStore(str(new_path))
    return CredentialFileStore(
        resolve_store_path(
            "auth_secrets.json",
            DEFAULT_SECRETS_PATH,
            env_var=AUTH_SECRETS_FILE_ENV,
        )
    )


# ---------------------------------------------------------------------------
# Throttle
# ---------------------------------------------------------------------------


def _recent_failures(key: str) -> List[float]:
    """Failure timestamps inside the sliding window (wall-clock seconds).

    SQLite is the source of truth; the in-memory dict is only the fallback
    when the DB is unusable, so a restart keeps the count.
    """
    key = judged_throttle_key(key)
    now = time.time()
    cutoff = now - FAILURE_WINDOW_SECONDS
    try:
        conn = _throttle_connect()
        try:
            conn.execute(
                "DELETE FROM login_failures WHERE failed_at < ?", (cutoff,)
            )
            conn.commit()
            rows = conn.execute(
                "SELECT failed_at FROM login_failures"
                " WHERE principal = ? ORDER BY failed_at",
                (key,),
            ).fetchall()
            return judged_failure_stamps(
                [r[0] for r in rows], now=now,
                window=FAILURE_WINDOW_SECONDS)
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001 - throttle DB must never break login
        logger.warning("登录节流库不可用，退回内存计数：%s", exc)
        return judged_failure_stamps(
            _failures.get(key, []), now=now,
            window=FAILURE_WINDOW_SECONDS)


def _throttled_error(key: str, recent: List[float], limit: int) -> AuthError:
    # retry-check-b: stock garbage timestamps (inf/NaN/text) crashed
    # int(wait); judge the wait, bounded, never crash the 429 path.
    key = judged_throttle_key(key)
    limit = judged_throttle_limit(limit)
    stamps = judged_failure_stamps(
        recent, now=time.time(), window=FAILURE_WINDOW_SECONDS)
    wait = (FAILURE_WINDOW_SECONDS - (time.time() - stamps[0])
            if stamps else FAILURE_WINDOW_SECONDS)
    retry_after = retry_after_seconds_or_default(wait, FAILURE_WINDOW_SECONDS)
    _audit(
        "login_throttled",
        key,
        {"reason": "too_many_failures", "failures": len(stamps)},
        event_type="LOGIN_THROTTLED",
    )
    return AuthError(
        429,
        f"登录失败次数过多，请在 {retry_after} 秒后重试",
        headers={
            "Retry-After": str(retry_after),
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(retry_after),
        },
    )


def _reserve_login_attempt(
    keys: List[Tuple[str, int]],
) -> Dict[str, Optional[int]]:
    """原子预留一次登录尝试：检查与计数同一事务，先到先得。

    旧顺序是先查计数、PBKDF2 验完才记失败——并发 N 个请求全部通过
    检查后才逐个记账，5 次上限在并发下失效。预留式把尝试本身先记
    进窗口（失败就留作失败记录，成功由调用方释放/清零），检查与
    写入在 BEGIN IMMEDIATE 事务内完成，跨进程也原子。``keys`` 是
    (计数键, 上限) 列表（账号键 + 来源 IP 键），任一键满额整单拒绝
    且不写入任何键。返回 {键: rowid} 供成功时精确释放；节流库不可
    用时退回内存计数（进程内锁保证原子），rowid 为 None。
    """
    keys = judged_throttle_keys(keys)
    now = time.time()
    cutoff = now - FAILURE_WINDOW_SECONDS
    with _failures_lock:
        try:
            conn = _throttle_connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "DELETE FROM login_failures WHERE failed_at < ?", (cutoff,)
                )
                for key, limit in keys:
                    rows = conn.execute(
                        "SELECT failed_at FROM login_failures"
                        " WHERE principal = ? ORDER BY failed_at",
                        (key,),
                    ).fetchall()
                    stamps = judged_failure_stamps(
                        [r[0] for r in rows], now=now,
                        window=FAILURE_WINDOW_SECONDS)
                    if len(stamps) >= limit:
                        conn.rollback()
                        raise _throttled_error(key, stamps, limit)
                reserved: Dict[str, Optional[int]] = {}
                for key, _limit in keys:
                    cursor = conn.execute(
                        "INSERT INTO login_failures (principal, failed_at)"
                        " VALUES (?, ?)",
                        (key, now),
                    )
                    reserved[key] = int(cursor.lastrowid)
                conn.commit()
                return reserved
            finally:
                conn.close()
        except AuthError:
            raise
        except Exception as exc:  # noqa: BLE001 - throttle DB must never break login
            logger.warning("登录节流库不可用，退回内存计数：%s", exc)
            for key, limit in keys:
                recent = judged_failure_stamps(
                    _failures.get(key, []), now=now,
                    window=FAILURE_WINDOW_SECONDS)
                _failures[key] = recent
                if len(recent) >= limit:
                    raise _throttled_error(key, recent, limit)
            for key, _limit in keys:
                _failures[key] = _failures.get(key, []) + [now]
            return {key: None for key, _limit in keys}


def _release_reservation(key: str, rowid: Optional[int]) -> None:
    """成功登录释放自己那条预留（IP 键用；账号键成功时整键清零）。"""
    key = judged_throttle_key(key)
    rowid = judged_rowid(rowid)
    with _failures_lock:
        if rowid is not None:
            try:
                conn = _throttle_connect()
                try:
                    conn.execute(
                        "DELETE FROM login_failures WHERE rowid = ? AND principal = ?",
                        (rowid, key),
                    )
                    conn.commit()
                finally:
                    conn.close()
                return
            except Exception as exc:  # noqa: BLE001 - 释放失败只多占一个窗口名额
                logger.warning("登录节流预留释放失败：%s", exc)
        stamps = _failures.get(key, [])
        if stamps:
            _failures[key] = stamps[:-1]


def _clear_failures(key: str) -> None:
    key = judged_throttle_key(key)
    with _failures_lock:
        try:
            conn = _throttle_connect()
            try:
                conn.execute(
                    "DELETE FROM login_failures WHERE principal = ?", (key,)
                )
                conn.commit()
            finally:
                conn.close()
        except Exception as exc:  # noqa: BLE001 - throttle DB must never break login
            logger.warning("登录节流库不可用，退回内存计数：%s", exc)
        _failures.pop(key, None)


def reset_throttle() -> None:
    """Drop all failure counters (tests / operator unblock)."""
    with _failures_lock:
        try:
            conn = _throttle_connect()
            try:
                conn.execute("DELETE FROM login_failures")
                conn.commit()
            finally:
                conn.close()
        except Exception:  # noqa: BLE001 - best effort; memory fallback still clears
            pass
        _failures.clear()


def throttle_failure_count(principal: str) -> int:
    """Failures inside the window for one principal (0 when the DB is down)."""
    key = judged_throttle_key(principal)
    return len(_recent_failures(key.strip().lower()))


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------


#: 审计写入失败时对调用方的可读提示（与恢复端点同一口径）：操作照常完成，
#: 但必须让用户知道"本次没有留下审计记录"。只追加到成功响应，不改既有契约。
AUDIT_NOT_WRITTEN_MESSAGE = (
    "审计未写入：本次操作已完成，但审计记录未能落盘；请联系管理员检查审计库"
    "（数据目录写权限、磁盘空间或 AUDIT_DB_PATH 配置）。"
)


def audit_failure_snapshot() -> int:
    """记录进程级审计失败累计值，用于判断"本次请求内是否发生写失败"。

    返回 ``-1`` 表示计数不可用；此时不声称"审计未写入"，避免误报。
    """
    try:
        from ..kernels.audit import get_audit_failure_count

        return int(get_audit_failure_count())
    except Exception:  # noqa: BLE001 - 取不到计数就不声称失败
        return -1


def audit_notice_after(snapshot: int, operation: str) -> Dict[str, Any]:
    """若本次请求期间审计写入失败，返回可追加到成功响应的字段。

    语义与恢复端点一致：**不阻断操作**，只让结果"可见"——成功响应多出
    ``audit_written=false`` 与一段中文 ``audit_warning``，并留一行明确日志。
    """
    try:
        from ..kernels.audit import get_audit_failure_count

        current = int(get_audit_failure_count())
    except Exception:  # noqa: BLE001
        return {}
    if snapshot < 0 or current <= snapshot:
        return {}
    logger.warning("审计未写入：%s 已完成但未留下审计记录", operation)
    return {
        "audit_written": False,
        "audit_warning": AUDIT_NOT_WRITTEN_MESSAGE,
    }


def _audit(
    outcome: str,
    principal: str,
    details: Dict[str, Any],
    *,
    event_type: Optional[str] = None,
) -> bool:
    """Record a login outcome. Audit failure must never break authentication.

    ``details`` must never carry secret material -- callers only ever pass a
    reason code and the client class.

    ``event_type`` overrides the default ACCESS_ALLOWED/ACCESS_DENIED mapping
    (e.g. ``LOGIN_THROTTLED`` / ``LOGIN_THROTTLE_UNLOCKED``); unknown names
    fall back to the default mapping instead of dropping the record.

    返回是否真正写入审计：登录成功但审计写失败时，调用方据此在响应里
    显式告知“审计未写入”，同时照常发放令牌（不阻断登录）。
    """
    try:
        from ..kernels.audit import AuditEventType, AuditScope, log_event

        # local-session 是现行唯一会话入口：签发/主人预建是允许事件，
        # 不是登录失败（旧映射把 local_session_issued 记成
        # access_denied/action=login，审计关联恒查不到会话）。
        allowed = outcome in (
            "login_success", "local_session_issued",
            "local_owner_provisioned", "token_refreshed", "logout",
            "registration_auto_approved_migration",
        )
        # 给事件一个明确的动作名：界面要回答"谁在什么时候登录了"，
        # 只靠 access_allowed/access_denied 只能说"有人访问过"。
        audit_details = dict(details)
        audit_details.setdefault(
            "action",
            {
                "local_session_issued": "local_session",
                "local_owner_provisioned": "local_owner_provisioned",
                "token_refreshed": "token_refresh",
                "logout": "logout",
            }.get(outcome, "login"),
        )
        # 登录的“对象”就是本人：补上 target，四个字段（谁/何时/对什么/结果）
        # 字面齐全，不必让读者从 principal_id 反推。
        audit_details.setdefault("target", principal or "anonymous")
        resolved_type = None
        if event_type:
            resolved_type = getattr(AuditEventType, event_type, None)
            if resolved_type is None:
                logger.warning("未知审计事件类型 %s，退回默认映射", event_type)
        if resolved_type is None:
            resolved_type = (
                AuditEventType.ACCESS_ALLOWED if allowed else AuditEventType.ACCESS_DENIED
            )
        log_event(
            event_type=resolved_type,
            principal_id=principal or "anonymous",
            scope=AuditScope.L0,
            outcome=outcome,
            details=audit_details,
        )
        return True
    except Exception as exc:  # noqa: BLE001 - defensive, and never fatal
        logger.warning("auth audit failed (%s): %s", outcome, exc)
        return False


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def _ttl_seconds() -> int:
    # ttl-check-e: shadow-digit/underscore/exponent env spellings
    # read the default via the TTL authority, never a second TTL.
    return int(env_ttl_seconds(
        AUTH_TTL_ENV, DEFAULT_TTL_SECONDS,
        low=MIN_TTL_SECONDS, high=MAX_TTL_SECONDS,
        warn_logger=logger))


def _refresh_ttl_seconds() -> int:
    return int(env_ttl_seconds(
        AUTH_REFRESH_TTL_ENV, DEFAULT_REFRESH_TTL_SECONDS,
        low=MIN_REFRESH_TTL_SECONDS, high=MAX_REFRESH_TTL_SECONDS,
        warn_logger=logger))


def _normalize_principal(principal: str) -> str:
    """把令牌 ``sub`` 归一成账号树 / 身份库使用的裸主体名。

    同一个主体有两种写法：``POST /v1/auth/login`` 签裸名（``jarvis``），
    ``scripts/issue_console_token.py`` 签身份 id（``human:jarvis``，即
    ``IdentityManager`` 的 ``identity_id`` 生成规则）。兼容逻辑只此一份，
    身份查询与账号树查询都调用它，避免两处各写一遍再漂移。
    """
    # 归一口径只此一份: 委托内核 normalize_principal (重复 human: 前缀
    # 一并剥掉), 本模块不再手写第二套, 免得与账号树/身份库漂移。
    from ..kernels.identity import normalize_principal

    return normalize_principal(str(principal or "").strip()).strip()


def _human_identity(principal: str):
    """Ask the Identity Kernel whether this principal is a login-eligible human.

    The kernel owns the answer; this module only relays it. Returns ``None``
    when the principal is unknown, not human, or not ACTIVE.

    Resolution order matters: a token's ``sub`` is the *identity id*
    (``human:<name>`` / ``human:<hex>``) when minted by
    ``scripts/issue_console_token.py``, but the *principal string* (``jarvis``)
    when minted by ``POST /v1/auth/login``. Looking up only by principal made
    every script-minted human token report ``still_human: false`` with null
    scope/permissions -- the token was valid, the identity was simply looked up
    in the wrong key space. Accept both, exactly as ``_sovereignty``'s
    ``_validated_principal`` already does.
    """
    from ..kernels.identity import get_identity_manager, is_human_identity

    manager = get_identity_manager()
    identity = manager.get_identity(principal) or manager.get_identity_by_principal(
        _normalize_principal(principal)
    )
    if identity is None or not is_human_identity(identity):
        return None
    return identity


def authenticate(
    principal: str,
    secret: str,
    *,
    client: str = "web",
    totp_code: Optional[str] = None,
    local: bool = False,
    client_ip: str = "",
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Verify a credential and mint an access token.

    Raises :class:`AuthError` (``status_code`` 400 / 401 / 403 / 429) on any
    failure. Kept free of HTTP so it is unit-testable directly.

    ``totp_code`` 是双重验证的第二步（验证器 6 位验证码或一张备用码）：
    账号开启了 TOTP 时，没有它回 401 ``TOTP_REQUIRED``（前端据此弹出
    第二步输入框），错码回 401 ``TOTP_INVALID``；备用码通过即消费一张。
    """
    pid = str(principal or "").strip()
    if not pid or not secret:
        raise AuthError(400, "账号和密码均不能为空")

    client_value = str(client or "web").strip().lower()
    if client_value not in CLIENT_MODES:
        client_value = "web"

    throttle_key = pid.lower()
    # 原子预留：尝试先计数、成功清零（见 _reserve_login_attempt）。
    # 账号键防单账号撞库，IP 键防跨账号喷洒；失败路径不再二次记账，
    # 预留行本身就是失败记录。
    # client_ip 判定归 proxy_value：规范 IP 才分桶，垃圾/容器
    # 读 unknown 共桶（不崩、不原样进限流键，xff-check）。
    from ..common.proxy_value import canonical_ip_or_none

    _canonical_ip = canonical_ip_or_none(client_ip)
    if _canonical_ip:
        ip_key = f"ip:{_canonical_ip}"
    elif client_ip:
        ip_key = "ip:unknown"
    else:
        ip_key = ""
    throttle_keys: List[Tuple[str, int]] = [(throttle_key, MAX_FAILURES)]
    if ip_key:
        throttle_keys.append((ip_key, MAX_FAILURES_PER_IP))
    reserved = _reserve_login_attempt(throttle_keys)

    # space_id 给定时他 Space 口令不可用（与错口令同中性 401，不
    # 泄漏存在性）；省略=Owner 登录旧路径，legacy 标注见 metadata。
    record = resolve_secret_store().credential_for(pid, space_id=space_id)
    ok = verify_credential(secret, record) if record else _burn_equivalent_time(secret)
    if not ok:
        _audit("login_denied", pid, {"reason": "bad_credential", "client": client_value})
        # Same message whether the account is unknown or the password is wrong:
        # a different message would let callers probe which accounts exist.
        raise AuthError(401, "账号或密码不正确")

    # 待批准自动开通必须在人类身份判定之前：pending 身份不是 ACTIVE，
    # _human_identity 对它回 None，若先判身份会被 ACCOUNT_UNAVAILABLE
    # 挡死，自动开通永远走不到（2026-12-21 残留复核实测）。
    node = _account_node(pid)
    if node is not None and node.status == "pending_approval":
        # 待批准链已整条去掉（Hughes 2026-12-15 并入 V1.0.0）：旧数据里
        # 停在待批准的账号，密码验过即自动开通，不再等任何人批准。
        try:
            from ..kernels.identity import get_identity_manager

            manager = get_identity_manager()
            root = manager.account_root()
            if root is not None:
                manager.set_account_status(
                    root.principal, pid, "active", "本机登录自动开通"
                )
                node = _account_node(pid)
                _audit(
                    "registration_auto_approved_local",
                    pid,
                    {"client": client_value},
                )
        except Exception as exc:  # noqa: BLE001 - 开通失败按原状态拒绝，不放行
            logger.warning("本机待批准账号自动开通失败 principal=%s: %s", pid, exc)

    identity = _human_identity(pid)
    if identity is None:
        _audit(
            "login_denied",
            pid,
            {"reason": "not_a_human_identity", "client": client_value},
        )
        node = _account_node(pid)
        if node is not None and node.status != "active":
            # 停用/删除的账号：登录阶段就拒绝，并给出稳定业务码与中性文案
            # （不暴露"已被谁停用/为什么"）。
            raise AuthError(
                403, {"code": "ACCOUNT_UNAVAILABLE", "message": "该账号当前不可用"}
            )
        raise AuthError(
            403,
            {"code": "AUTH_NOT_HUMAN", "message": "该账号不是可登录的账号"},
        )

    node = _account_node(pid)
    if node is not None and node.status != "active":
        # 待批准 / 停用 / 删除的账号：登录阶段就拒绝（与上面非人类身份分支
        # 同口径、同业务码、同中性文案）。之前这里只查了“没有人类身份”的
        # 分支，自助注册账号有人类身份就直接绕过去了——2026-11-14 新规矩
        # （注册先等批准）要求这里也拦住。
        _audit(
            "login_denied",
            pid,
            {"reason": "account_not_active", "client": client_value},
        )
        raise AuthError(
            403, {"code": "ACCOUNT_UNAVAILABLE", "message": "该账号当前不可用"}
        )

    permissions = sorted(identity.permissions)
    scope = _effective_scope(identity)

    # 双重验证第二步（见 src/gateway/totp.py）：密码通过后才查 TOTP，
    # 避免用"要不要验证码"反推账号是否存在。
    second_factor: Optional[str] = None
    backup_remaining: Optional[int] = None
    try:
        from .totp import (
            TotpError,
            TotpStoreError,
            is_totp_enabled,
            verify_login_second_factor,
        )
    except Exception as exc:  # noqa: BLE001 - TOTP 模块坏了不能当作"没开验证"
        logger.error("TOTP 模块加载失败，登录拒绝：%s", exc)
        raise AuthError(503, "服务暂时不可用，请稍后重试") from exc
    try:
        totp_enabled = is_totp_enabled(pid)
    except TotpStoreError as exc:
        raise AuthError(503, "服务暂时不可用，请稍后重试") from exc
    if totp_enabled:
        code = (totp_code or "").strip()
        if not code:
            _audit(
                "login_denied",
                pid,
                {"reason": "totp_required", "client": client_value},
            )
            raise AuthError(
                401,
                {
                    "code": "TOTP_REQUIRED",
                    "message": "该账号开启了双重验证，请输入验证器上的 6 位验证码，也可以用备用码代替。",
                    "totp_required": True,
                },
            )
        try:
            second_factor, backup_remaining = verify_login_second_factor(pid, code)
        except TotpStoreError as exc:
            raise AuthError(503, "服务暂时不可用，请稍后重试") from exc
        except TotpError:
            _audit(
                "login_denied",
                pid,
                {"reason": "totp_invalid", "client": client_value},
            )
            raise AuthError(
                401,
                {"code": "TOTP_INVALID", "message": "验证码不正确或已使用过，请重新输入"},
            ) from None

    pair = _issue_token_pair(pid, identity, client_value, permissions, scope)
    _clear_failures(throttle_key)
    if ip_key:
        # IP 键只释放本次预留，窗口内其他失败记录保留（防喷洒计数
        # 被一次成功登录洗掉），成功尝试本身不占名额。
        _release_reservation(ip_key, reserved.get(ip_key))
    login_details: Dict[str, Any] = {
        "client": client_value,
        "scope": scope,
        "jti": pair["access_jti"],
    }
    if second_factor:
        login_details["second_factor"] = second_factor
        if backup_remaining is not None:
            login_details["backup_codes_remaining"] = backup_remaining
    written = _audit(
        "login_success",
        pid,
        login_details,
    )
    response = {
        **pair,
        "principal": pid,
        "display_name": (identity.metadata or {}).get("display_name"),
        "scope": scope,
        "permissions": permissions,
        "client": client_value,
        # 旧版曾把恢复码以明文落盘：迁移后提示用户在登录状态下换新（旧码
        # 若在明文窗口期被读取过，只有重新生成才能止损）。
        "recovery_rotate_recommended": _recovery_rotate_recommended(),
        **_account_is_root(pid),
    }
    if second_factor:
        response["second_factor"] = second_factor
        if backup_remaining is not None:
            response["backup_codes_remaining"] = backup_remaining
    if not written:
        # 登录照常成功（令牌已签发）；审计写失败只追加可读提示，不改契约。
        logger.warning("审计未写入：登录已完成但未留下审计记录 principal=%s", pid)
        response["audit_written"] = False
        response["audit_warning"] = AUDIT_NOT_WRITTEN_MESSAGE
    return response


def _effective_scope(identity) -> str:
    """Return the scope a *token* may carry for this identity.

    **定稿（docs/account-hierarchy.md §2.4）**：账号树内的 scope 由 **depth**
    派生 —— 根 L0、子 L1、孙 L2……封顶 L7。这样成员的 clearance 与"能管理
    自己直接下级"一致，而不是被一律压成 L7。

    没有账号节点的老部署保持原语义：显式 ``owner`` 保留存库 scope；
    ``admin/administrator`` → L1；其余 → L7（最低权限；登录仍可用）。
    派生失败或 depth 越界时 fail-closed 到 L7，绝不默认提升。
    """
    depth_scope = _depth_scope(identity)
    if depth_scope is not None:
        return depth_scope
    permissions = {str(p).lower() for p in (identity.permissions or [])}
    if "owner" in permissions:
        return identity.scope.value
    if permissions & {"admin", "administrator"}:
        return "L1"
    return "L7"


def _depth_scope(identity) -> Optional[str]:
    """账号树内按 depth 派生 clearance；树外 / 异常返回 ``None``（走旧口径）。"""
    principal = str(getattr(identity, "principal", "") or "")
    if not principal:
        return None
    try:
        from ..kernels.identity import get_identity_manager

        node = get_identity_manager().get_account(principal)
    except Exception:  # noqa: BLE001 - 派生失败不得阻断登录
        return None
    if node is None:
        return None
    try:
        depth = int(node.depth)
    except (TypeError, ValueError):
        return "L7"
    if depth < 0:
        return "L7"
    return f"L{min(depth, 7)}"


def _issue_token(principal, identity, client, permissions, ttl, scope):
    from ..security.jwt_handler import create_access_token

    return create_access_token(
        subject=principal,
        scopes=["console"],
        roles=sorted(identity.permissions),
        permissions=permissions,
        ttl=ttl,
        metadata={
            "kind": "human",
            "client": client,
            "scope": scope,
            # 账号树 epoch：权限/停用/Key 归属变化会 +1，网关在每个请求上比对，
            # 已签发凭据因此"下一个请求即失效"，不需要等重新登录。
            "account_epoch": _account_epoch(principal),
        },
        device_id=client,
    )


def _issue_token_pair(principal, identity, client, permissions, scope, auth_method: str = "password") -> Dict[str, Any]:
    """签发 access + refresh 令牌对（0.4.6 统一口径）。

    access 15 分钟（``_ttl_seconds()``），refresh 7 天（``_refresh_ttl_seconds()``）。
    refresh 令牌上同样带 roles/permissions/scope/account_epoch，刷新时可
    凭 epoch 发现权限变更并拒绝续期，而不是拿着旧权限一直续下去。
    """
    from ..security.jwt_handler import TokenType, get_jwt_handler

    handler = get_jwt_handler()
    metadata = {
        "kind": "human",
        "client": client,
        "scope": scope,
        # 认证方式随令牌走：本机会话（回环直达）免离席锁墙，密码登录不变。
        "auth_method": auth_method,
        # 签发来源：登录/激活签发是新鲜认证（离席锁 iat 基线），
        # refresh 换发会被 jwt 层改写为 grant=refresh，不破锁。
        "grant": auth_method,
        # 账号树 epoch：权限/停用/Key 归属变化会 +1，刷新时比对，旧 refresh
        # 因此"下一次刷新即失效"，不需要等重新登录。
        "account_epoch": _account_epoch(principal),
    }
    access_token, access_payload = handler.create_token(
        subject=principal,
        token_type=TokenType.ACCESS,
        scopes=["console"],
        roles=sorted(identity.permissions),
        permissions=permissions,
        ttl=_ttl_seconds(),
        metadata=dict(metadata),
        device_id=client,
    )
    refresh_token, refresh_payload = handler.create_token(
        subject=principal,
        token_type=TokenType.REFRESH,
        scopes=["console"],
        roles=sorted(identity.permissions),
        permissions=permissions,
        ttl=_refresh_ttl_seconds(),
        metadata=dict(metadata),
        device_id=client,
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": access_payload.exp - access_payload.iat,
        "expires_at": access_payload.exp,
        "refresh_expires_in": refresh_payload.exp - refresh_payload.iat,
        "refresh_expires_at": refresh_payload.exp,
        "access_jti": access_payload.jti,
        "refresh_jti": refresh_payload.jti,
        "token_policy": "access_15m_refresh_7d",
    }


def _account_node(principal: str):
    """账号节点（不存在时 ``None``）；账号内核异常不得影响认证。"""
    try:
        from ..kernels.identity import get_identity_manager

        return get_identity_manager().get_account(
            _normalize_principal(principal))
    except Exception:  # noqa: BLE001 - 账号内核不可用按老部署处理
        return None


def _account_epoch(principal: str) -> int:
    """Read the account security epoch, 0 for principals outside the tree.

    0 is also what legacy tokens (and standalone peers) carry, so an old
    deployment sees no behaviour change until an account actually exists.
    """
    try:
        from ..kernels.identity import get_identity_manager

        node = get_identity_manager().get_account(
            _normalize_principal(principal))
        return int(node.security_epoch) if node is not None else 0
    except Exception:  # noqa: BLE001 - auth must not fail because of the tree
        return 0


def _account_is_root(principal: str) -> Dict[str, Any]:
    """本人是否为账号树根，以及能否自助管理自己的恢复码。

    只回答"是不是根"和"能不能自助补发恢复码"这两个布尔值：前端做入口裁剪
    够用，但不返回 ``parent_account_id`` / ``path`` / ``depth`` —— 子账号
    不应从任何接口得知自己是被谁创建的、自己在第几层。

    ``can_rotate_recovery`` 与内核 ``_can_hold_recovery`` 同口径：根账号、
    以及登录页自助注册的账号（没有管理员可代发激活码）为真；管理员创建的
    成员为假（由管理员重置密码）。

    只有**完全没有账号树**的老部署 / 单机令牌才按独立根处理。账号树一旦
    存在，树外主体的令牌（例如内部工具直接签出的服务/测试令牌、或账号树
    被回滚后残留的旧令牌）一律按非根回答：``is_root`` 是控制台渲染主账号
    入口的开关，fail-open 会让这类令牌被当成 boss 渲染。
    """
    try:
        from ..kernels.identity import get_identity_manager

        manager = get_identity_manager()
        # 账号树 key 是裸主体名；令牌 sub 可能是 human:<name>（脚本签发），
        # 归一化后再查，否则根账号会被误报成树外主体。
        node = manager.get_account(_normalize_principal(principal))
        tree_exists = bool(manager.account_nodes())
    except Exception:  # noqa: BLE001 - 位置信息不得阻断登录/自述，且须 fail-closed
        return {"is_root": False, "is_owner": False, "can_rotate_recovery": False}
    if node is not None:
        # 判定委托 recovery_value 唯一权威（recovery-check）：evil-eq
        # source/status 曾在此冒充 self_service+active 显示补发入口，
        # 与内核签发口径必须同判。is_root 同走结构判定。
        from ..common.recovery_value import (
            recovery_holder_kind, recovery_rotate_visible)
        kind = recovery_holder_kind(
            principal=getattr(node, "principal", None),
            parent_id=getattr(node, "parent_id", None),
            depth=getattr(node, "depth", None),
            root_id=getattr(node, "root_id", None),
            source=getattr(node, "source", None),
        )
        return {
            "is_root": kind == "root",
            # Owner 即账号树根：与 is_root 同值，只是用产品语言命名，
            # 供控制台按 Owner 裁剪入口（授权判定仍在后端，不靠该字段）。
            "is_owner": kind == "root",
            "can_rotate_recovery": recovery_rotate_visible(
                kind, getattr(node, "status", None)),
        }
    standalone = not tree_exists
    return {
        "is_root": standalone,
        "is_owner": standalone,
        "can_rotate_recovery": standalone,
    }


def issue_token_for(principal: str, client: str = "web", auth_method: str = "password") -> Dict[str, Any]:
    """Mint a token for an already-authenticated principal.

    Used by activation / recovery flows: the caller has just proven possession
    of a one-time code, so no credential record is required yet.
    """
    identity = _human_identity(principal)
    if identity is None:
        raise AuthError(403, "该账号不是可登录的账号")
    node = _account_node(principal)
    if node is not None and node.status != "active":
        # 与 authenticate 同口径: 节点停用/删除/待批准不得签新令牌。
        # identity.status 与节点 status 分开存, 只查 identity 会让
        # 本机/设备入口绕过密码登录的节点状态门。
        raise AuthError(
            403, {"code": "ACCOUNT_UNAVAILABLE", "message": "该账号当前不可用"})
    permissions = sorted(identity.permissions)
    scope = _effective_scope(identity)
    pair = _issue_token_pair(principal, identity, client, permissions, scope, auth_method=auth_method)
    return {
        **pair,
        "principal": principal,
        "display_name": (identity.metadata or {}).get("display_name"),
        "scope": scope,
        "permissions": permissions,
        "client": client,
        **_account_is_root(principal),
    }


def rotate_credential(principal: str, secret: str, **ownership_kw: Any) -> bool:
    """Set/replace a human credential; ownership preserved unless
    space_id/company_id/agent_id/ownership explicitly given."""
    return resolve_secret_store().set_credential(
        principal, secret, **ownership_kw)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# 本机会话（无账号墙）：回环直达控制台
# ---------------------------------------------------------------------------
# Hughes 2026-12-15 决定并入 V1.0.0：没有账号/注册/登录墙，打开直达
# 控制台。实现不是"关掉鉴权"：业务接口仍全部要求 bearer 令牌、审批与
# 执行围栏原样保留；只是本机回环请求可静默换一枚主人令牌。安全边界：
# * 对端必须是真实回环地址（testclient 合成对端不算）；
# * Host 必须是回环名（防 DNS rebinding 把恶意域名解析到 127.0.0.1）；
# * Origin 若存在必须是回环且端口与 Host 一致（防跨站借本机发请求）；
# * 转发链任一跳非回环即拒绝（本机反代后面的远程请求不算本机）；
# * Windows 上能判定对端进程用户时，必须与网关同一用户（同机其他
#   Windows 账户连回环不算主人）；判定不了（非 Windows）时靠回环+Host+
#   Origin 三重约束，网关默认只绑 127.0.0.1。
# 非回环一律 403：远程访问仍走原密码登录，不因无账号墙而降级。
# 已有数据保留不重建：已有根账号沿用为主人（半初始化/无凭据也直接
# 沿用，不再逼用户补注册）；旧待批准账号迁移开通；完全没有账号时
# 自动预建本机主人（随机不可用凭据，密码/恢复码永不展示）。

_LOCAL_OWNER_PRINCIPAL = "owner"
_LOCAL_SESSION_LOCK = threading.Lock()


def _loopback_host_value(value: str) -> bool:
    # 回环判定归 origin_value/loopback 唯一权威：手写切分
    # 把 [::1]evil / [localhost]evil 读回环（XFF 跳可伪造
    # 本机），localhost./mapped 又误拒（origin-check）。
    from ..common.origin_value import loopback_client_value

    return loopback_client_value(value)


def _host_header_parts(request: Request) -> tuple[str, str]:
    # 判定归 http_headers 唯一权威：畸形 Host（[::1]evil /
    # localhost:bad / 坏端口）回 ("", "") fail-closed。
    from src.common.http_headers import parse_host_header

    parsed = parse_host_header(str(request.headers.get("host") or ""))
    return parsed if parsed else ("", "")


def _docker_gateway_peer_allowed(peer: str, request: Request) -> bool:
    """Docker 部署直达（显式 opt-in，默认关）。

    容器内网关看到的对端不是浏览器所在的回环，而是 docker 桥网关
    （私有网段）；api 端口在 prod compose 里只绑宿主回环
    （``127.0.0.1:${JARVIS_HOST_PORT}:8080``），能直连到容器端口的
    只有宿主本机与同桥容器。开启 ``JARVIS_LOCAL_SESSION_DOCKER_GATEWAY=1``
    时，私有对端 + 回环 Host/Origin + **无任何转发头**视为本机直达；
    带 X-Forwarded-For 的请求（经 nginx 等反代，局域网攻击者可伪造
    Host 绕过）一律不走这条路。残余风险：同桥其他容器可伪造回环
    Host 换主人令牌——prod 栈同桥只有 nginx/api（infra profile 另
    含 postgres/redis），部署者须知情，故默认关、compose 显式开。
    """
    if os.environ.get("JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", "").strip() != "1":
        return False
    if request.headers.get("x-forwarded-for") or request.headers.get("forwarded"):
        return False
    from src.common.http_headers import forwarded_identity_values

    if forwarded_identity_values(request.headers.get):
        return False
    import ipaddress

    try:
        addr = ipaddress.ip_address(peer.strip())
    except ValueError:
        return False
    # 只认 RFC1918 桥网段；is_private 还含文档/保留网段（如
    # 203.0.113.0/24 TEST-NET-3），不能拿它当「私有对端」判据。
    return any(
        addr in ipaddress.ip_network(net)
        for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )


def local_session_allowed(request: Request) -> bool:
    """本机会话来源判定（见上方安全边界）；任何一项不过即拒绝。"""
    # 中继手机请求不是本机直达：relay 头在场一律拒绝，手机
    # 借中继回环对端 + 伪造回环 XFF 不得换本机会话（xff-check）。
    from src.common.http_headers import relay_identity_present

    if relay_identity_present(request.headers.get):
        return False
    peer = str(getattr(request.client, "host", "") or "") if request.client else ""
    if peer.strip().lower() == "testclient":
        return False
    if not _loopback_host_value(peer) and not _docker_gateway_peer_allowed(
        peer, request
    ):
        return False
    host, host_port = _host_header_parts(request)
    if not _loopback_host_value(host):
        return False
    forwarded = str(request.headers.get("x-forwarded-for") or "")
    for hop in forwarded.split(","):
        hop = hop.strip()
        if hop and not _loopback_host_value(hop):
            return False
    if request.headers.get("forwarded"):
        return False
    # 转发身份头（X-Real-IP/CF-Connecting-IP 等）：本机反代只设
    # 其中之一时远程来源不得被判本机；值按单跳与 XFF 同口径，
    # 回环才放行。
    from src.common.http_headers import (
        FORWARDED_IDENTITY_HEADERS,
        RELAY_IDENTITY_HEADERS,
        forwarded_identity_values,
        scope_header_conflicts,
    )

    for _name, value in forwarded_identity_values(request.headers.get):
        if not _loopback_host_value(value):
            return False
    # 重复安全头冲突 fail-closed（Headers.get 先写胜出不算数；
    # 转发身份/中继头同查，第二值不得被先写回环值吞掉）。
    scope = getattr(request, "scope", None) or {}
    if scope_header_conflicts(
        scope.get("headers"),
        ("host", "origin", "x-forwarded-for", "forwarded",
         "referer", "referrer", "sec-fetch-site")
        + FORWARDED_IDENTITY_HEADERS + RELAY_IDENTITY_HEADERS,
    ):
        return False
    # origin-check-c: 只剥 OWS，影子空 Origin 不是缺席。
    origin = str(request.headers.get("origin") or "").strip(" \t")
    if origin:
        # Origin 判定归 yarl 唯一权威（src/common/url_parse，与
        # main/a2a 同法）：RFC 6454 序列化形，userinfo 伪 Origin
        # （http://127.0.0.1@evil.example）、ftp 同 host、path/
        # query/fragment、坏端口一律 fail-closed，不再手写 urlsplit。
        from ..common.origin_value import parse_origin_or_none

        parts = parse_origin_or_none(origin)
        if parts is None:
            return False
        if not _loopback_host_value(parts.host_ascii):
            return False
        # 端口按有效值比（缺省端口显式化）：Origin 无显式端口时
        # 有效端口是 80/443，与 Host 显式端口不一致同样拒绝，
        # 不因「没写端口」绕过端口一致约束。
        if host_port and str(parts.port) != host_port:
            return False
    else:
        # csrf-check-b：无 Origin 时 Referer/Referrer 外站或
        # Sec-Fetch-Site 明示非同源此前照换主人令牌（网关写
        # 闸同口径已拒，本面是纵深第二道）；判定归 csrf_value
        # 唯一权威，不另写解析。
        from ..common.csrf_value import csrf_write_rejected

        if csrf_write_rejected(
                "POST", None, request.headers.get("referer"),
                request.headers.get("sec-fetch-site"),
                str(request.headers.get("host") or ""),
                referrer=request.headers.get("referrer")):
            return False
    try:
        from .local_proof import peer_is_same_user

        if peer_is_same_user(request) is False:
            return False
    except Exception:  # noqa: BLE001 - 判定模块不可用时靠回环三重约束
        pass
    return True


def _model_configured() -> bool:
    """是否已有启用模型（决定前端是否展示唯一关卡「连模型」一屏）。"""
    try:
        from ..ai.model_config import get_model_config_store

        if any(m.get("enabled") for m in get_model_config_store().list_models()):
            return True
        # B23：env 只作一次性迁移源——触发迁移后以注册表为准，
        # 不再因 env 已配置就假报已配置（迁移跳过/失败即未配置）。
        try:
            from ..ai.providers import _migrate_env_once

            _migrate_env_once()
            if any(m.get("enabled")
                   for m in get_model_config_store().list_models()):
                return True
        except Exception:  # noqa: BLE001 - 迁移触发失败按未配置
            pass
        # W3：Model Hub 已设全局默认（工作台连接模型页）同样算已配置，
        # 否则连完模型横幅仍提示「尚未连接模型」。
        try:
            from .model_hub_api import get_service

            if get_service().get_global_default().get("model_pk"):
                return True
        except Exception:  # noqa: BLE001 - Model Hub 探测失败不阻塞
            pass
        return False
    except Exception:  # noqa: BLE001 - 探测失败按未配置处理，可跳过不阻塞
        return False


def _ensure_local_owner() -> tuple[str, bool]:
    """返回 (主人 principal, 是否本次预建)；已有数据一律沿用不重建。"""
    from ..kernels.identity import get_identity_manager

    manager = get_identity_manager()
    root = manager.account_root()
    if root is not None:
        # 迁移兼容：旧待批准账号整批开通（待批准链已去掉），数据保留。
        try:
            for node in manager.account_nodes().values():
                if node.status == "pending_approval":
                    manager.set_account_status(
                        root.principal, node.principal, "active",
                        "无账号墙迁移：待批准链已去掉，自动开通",
                    )
                    _audit("registration_auto_approved_migration", node.principal, {})
        except Exception as exc:  # noqa: BLE001 - 迁移失败不阻断主人进入
            logger.warning("待批准旧账号迁移开通失败: %s", exc)
        return root.principal, False
    # 无根：老库只有人类身份时内核启动迁移本应已建根；仍无根即全新
    # 数据目录，自动预建本机主人。先写随机凭据再建身份（与 register
    # 同序：失败可原样重试，不留半初始化）。
    principal = _LOCAL_OWNER_PRINCIPAL
    if _human_identity(principal) is not None:
        # 同名人类身份已存在但不在账号树：沿用它，不覆盖凭据。
        return principal, False
    if not rotate_credential(principal, _secrets.token_urlsafe(48)):
        raise AuthError(500, "本机主人初始化失败，请重试")
    manager.register_root_account(principal, display_name="贾维斯主人")
    _audit("local_owner_provisioned", principal, {})
    return principal, True


class LocalSessionRequest(BaseModel):
    client: str = Field("web", max_length=16, description="desktop | web | mobile")


@router.post("/auth/local-session", response_model=Dict[str, Any])
def auth_local_session(
    req: Optional[LocalSessionRequest] = Body(default=None), request: Request = None
) -> Dict[str, Any]:
    """回环本机静默换主人令牌：打开直达控制台，无账号/注册/登录屏。

    非回环来源 403（远程仍须密码登录）。响应与登录同形，前端直接
    存会话；另带 ``model_configured`` 决定是否展示连模型一屏（可跳过）。
    """
    if request is None or not local_session_allowed(request):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "LOCAL_SESSION_LOCAL_ONLY",
                "message": "直达控制台只在本机可用：请在这台机器上打开贾维斯。",
            },
        )
    client_value = str((req.client if req else "web") or "web").strip().lower()
    if client_value not in CLIENT_MODES:
        client_value = "web"
    with _LOCAL_SESSION_LOCK:
        try:
            principal, provisioned = _ensure_local_owner()
        except AuthError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    try:
        response = issue_token_for(principal, client_value, auth_method="local")
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    _audit("local_session_issued", principal, {"client": client_value})
    response["auth_method"] = "local"
    response["provisioned"] = provisioned
    response["model_configured"] = _model_configured()
    response["needs_model_setup"] = not response["model_configured"]
    return response


class ThrottleUnlockRequest(BaseModel):
    principal: str = Field(..., min_length=1, max_length=128, description="要解除登录限制的账号")


def _require_owner(
    context: AccountContext = Depends(require_account_principal),
) -> AccountContext:
    """Owner 门禁（延迟导入 ``owner``，避免 auth -> owner -> accounts -> auth
    的顶层循环导入；判定逻辑与 ``owner.require_owner`` 完全同一份）。"""
    from .owner import require_owner

    return require_owner(context)


@router.get("/auth/me", response_model=Dict[str, Any])
def auth_me(payload=Depends(require_bearer_payload)) -> Dict[str, Any]:
    """Describe the identity a valid token belongs to."""
    principal = str(getattr(payload, "sub", "") or "")
    identity = _human_identity(principal)
    metadata = (identity.metadata or {}) if identity is not None else {}
    token_metadata = getattr(payload, "metadata", None)
    token_metadata = token_metadata if isinstance(token_metadata, dict) else {}
    # 口径统一：``/auth/login`` 返回的是**签进令牌**的 scope，``/auth/me`` 也读
    # 同一份令牌声明（而不是身份库里另一个 clearance 字段），否则同一主体会
    # 出现"登录 L7、自述 L3"的两套答案。令牌缺失该声明时才按当前规则派生。
    effective_scope = token_metadata.get("scope")
    if not effective_scope and identity is not None:
        effective_scope = _effective_scope(identity)
    return {
        "principal": principal,
        "display_name": metadata.get("display_name"),
        "scope": effective_scope,
        "permissions": sorted(identity.permissions) if identity is not None else [],
        "status": identity.status.value if identity is not None else None,
        "registered_at": metadata.get("registered_at"),
        # A token can outlive its subject's human-ness (an operator could
        # deactivate the identity). Say so instead of pretending.
        "still_human": identity is not None,
        "expires_at": getattr(payload, "exp", None),
        "client": token_metadata.get("client"),
        **_account_is_root(principal),
    }


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10, description="7 天有效的刷新令牌")


@router.post("/me/session/refresh", response_model=Dict[str, Any])
def auth_refresh(req: RefreshRequest) -> Dict[str, Any]:
    """用 refresh 令牌换一对新令牌（旧 refresh 轮换作废）。

    0.4.6 统一口径的一部分：access 只有 15 分钟，前端凭 refresh 在后台
    续期，用户一天不用反复输密码。刷新时重查账号树 epoch 与 human 身份：
    权限变了、账号停用了，旧 refresh 续不出来，必须重新登录。
    """
    from ..security import get_jwt_handler

    handler = get_jwt_handler()
    try:
        payload = handler.validate_refresh_token(req.refresh_token)
    except Exception as exc:  # noqa: BLE001 - 刷新令牌无效/过期/已吊销都一样回 401
        logger.warning("refresh rejected: %s", type(exc).__name__)
        raise HTTPException(status_code=401, detail="登录信息已失效，请重新登录") from exc
    principal = str(getattr(payload, "sub", "") or "")
    identity = _human_identity(principal)
    if identity is None:
        raise HTTPException(status_code=403, detail="该账号不是可登录的账号")
    node = _account_node(principal)
    if node is not None and node.status != "active":
        # 与 authenticate 同口径: 节点停用/删除后 refresh 不得续期
        # (epoch 比对只在状态变更 bump 时兜底, identity/节点状态
        # 分开存时仍有窗口), 吊销旧 refresh 不留重试面。
        handler.revoke_token(req.refresh_token)
        raise HTTPException(
            status_code=403,
            detail={"code": "ACCOUNT_UNAVAILABLE",
                    "message": "该账号当前不可用"})
    metadata = getattr(payload, "metadata", None)
    # metadata 非 dict / account_epoch 畸形 (非整数、bool) 一律按 epoch
    # 不符 fail-closed 吊销+401, 与 policy 预检同口径; 此前 int() 抛错
    # 未捕获回 500, 两面不一致。缺失 account_epoch 是老令牌, 按 0 比。
    raw_epoch = metadata.get("account_epoch", 0) if isinstance(
        metadata, dict) else None
    if isinstance(raw_epoch, bool) or not isinstance(raw_epoch, int):
        token_epoch = None
    else:
        token_epoch = raw_epoch
    if token_epoch is None or token_epoch != _account_epoch(principal):
        handler.revoke_token(req.refresh_token)
        raise HTTPException(
            status_code=401, detail="账号权限已变更，请重新登录"
        )
    try:
        pair = handler.refresh_access_token(req.refresh_token, rotate=True)
    except Exception as exc:  # noqa: BLE001 - 并发轮换输家/刚被吊销都回 401，不漏 500
        logger.warning("refresh rotation rejected: %s", type(exc).__name__)
        raise HTTPException(status_code=401, detail="登录信息已失效，请重新登录") from exc
    _audit("token_refreshed", principal, {
        "client": metadata.get("client", "web")
        if isinstance(metadata, dict) else "web"})
    return {
        **pair,
        "principal": principal,
        "token_policy": "access_15m_refresh_7d",
    }


@router.post("/auth/logout", response_model=Dict[str, Any])
def auth_logout(
    body: Optional[Dict[str, Any]] = Body(default=None),
    x_jarvis_token: Optional[str] = Header(None),
    x_liuhao_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """Revoke the presented token. Idempotent: no token is still ``logged_out``.

    Reads the token through the same three headers as the gate (see
    ``policy.TOKEN_HEADER``): revoking the *gateway's* token instead of the
    caller's would report a logout while leaving the real session live.

    请求体里若带了 ``refresh_token``，一并吊销（否则登出后 refresh 还能
    再换出新 access，等于没登出）。没带时只吊销 access（兼容老客户端）。
    """
    token = extract_bearer_token(
        x_jarvis_token, x_liuhao_token, authorization)
    refresh_token: Optional[str] = None
    if isinstance(body, dict):
        raw = body.get("refresh_token")
        refresh_token = str(raw).strip() if raw else None
    if not token:
        return {"logged_out": True, "revoked": False}
    try:
        from ..security import get_jwt_handler

        handler = get_jwt_handler()
        # Verify the signature before touching the blocklist. Revoking an
        # expired token is still fine (verify_exp=False), but accepting
        # arbitrary garbage would let an unauthenticated caller grow the
        # revocation table without bound.
        try:
            payload = handler.decode_signature_only(token, verify_exp=False)
        except Exception as exc:  # noqa: BLE001 - any failure means "forged"
            logger.warning("logout rejected unverifiable token: %s", exc)
            raise HTTPException(status_code=401, detail="登录信息已失效，请重新登录")
        principal = str(getattr(payload, "sub", "") or "")
        revoked = bool(handler.revoke_token(token))
        refresh_revoked = False
        if refresh_token:
            # refresh 与 access 同防线: 先验签、须为 refresh 类型、归一
            # 主体须与 access 一致才吊销。此前未验签直入吊销表, 已认证
            # 调用方可塞他人 refresh 的 jti 或伪造 exp 污染吊销表。
            try:
                refresh_payload = handler.decode_signature_only(
                    refresh_token, verify_exp=False)
                refresh_type = str(
                    getattr(getattr(refresh_payload, "token_type", ""),
                            "value", getattr(refresh_payload, "token_type", ""))
                    or "").lower()
                if (refresh_type.endswith("refresh")
                        and _normalize_principal(
                            str(getattr(refresh_payload, "sub", "") or ""))
                        == _normalize_principal(principal)
                        and principal):
                    refresh_revoked = bool(handler.revoke_token(refresh_token))
            except Exception:  # noqa: BLE001 - refresh 吊销失败不掩盖主结果
                refresh_revoked = False
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.error("logout revoke failed: %s", exc)
        revoked = False
        refresh_revoked = False
        principal = ""
    _audit("logout", principal, {"revoked": revoked, "refresh_revoked": refresh_revoked})
    return {"logged_out": True, "revoked": revoked, "refresh_revoked": refresh_revoked}


def _recovery_rotate_recommended() -> bool:
    """旧明文恢复码迁移后，是否应提示用户登录后重新生成。"""
    try:
        from .recovery_handoff import rotate_recommended

        return rotate_recommended()
    except Exception:  # noqa: BLE001 - 提示失败绝不影响登录/配置
        return False


def _request_is_local(request: Request) -> bool:
    """请求是否来自本机回环（已配对的手机中继也在此列）。"""
    try:
        from .owner_data import request_is_local

        return bool(request_is_local(request))
    except Exception:  # noqa: BLE001 - 判定失败按"非本机"处理，宁严不宽
        return False


def _remote_recovery_enabled() -> bool:
    """远程恢复码重置是否被显式开启。"""
    try:
        from .recovery_handoff import remote_recovery_enabled

        return bool(remote_recovery_enabled())
    except Exception:  # noqa: BLE001
        return False
