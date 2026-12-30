"""离席自动锁定（R7-W1 规格附录 B 第 383 项；FULLMARKS Step2-Early E9）。

R6 包内无实现（src/ 与 console/assets 全量搜 0 命中），本模块为 R7-W1
承接实现：闲置超时设置 + 锁屏 + 再认证。

设计要点
--------
- 锁是**按主体**（principal），不是按令牌：刷新换出的新 access 令牌仍受
  同一主体锁约束，刷新本身不破锁；锁定期 refresh 仍可换令牌（解锁需要
  有效 access 令牌，锁定期 access 过期时 refresh 是解锁前置，否则用户
  只能走完整登录）。
- 两种锁态：
  - 显式锁：``POST /v1/me/session/lock`` 写入，落盘 ``idle_lock.json``（数据根，
    原子写 + 文件锁），网关重启后仍锁定；解锁时清除落盘。
  - 自动锁：纯计算态（``now - last_activity > timeout``），不落盘；重启后
    ``last_activity`` 缺失按“重启时刻即活动”处理（重启重置闲置计时）。
- 活动时间：``require_bearer_payload`` 在每次已认证请求上 ``touch``，
  字典操作，无磁盘写；超时前任何操作都重置计时，不误锁。
- 强制点：``policy.require_bearer_payload``（令牌校验唯一入口），锁定时
  回 423 ``SESSION_LOCKED``。``status`` / ``unlock`` / ``lock`` 三端点用
  ``require_bearer_payload_allow_locked``（只验令牌，不查锁）。
- 审计：锁/解锁事件走 ``auth._audit``（返回 bool），调用方按
  throttle-unlock 先例在响应里显式带 ``audit_written=false`` +
  ``audit_warning``，绝不静默吞错。锁/解锁不是审批决定，不套用
  审批的“审计先写、失败即 503”契约（否则磁盘一满用户就被锁死在
  会话外）；审计内核本身对 BUSY/LOCKED/READONLY 有 8 次重试，瞬时
  失败先由内核重试，仍失败才显性化。自动锁跃迁审计失败时记
  warning 日志并留待下次请求重试，423 detail 同样显性带出。

本模块不直接 import ``auth``（auth 顶层 import policy，policy 顶层不
import 本模块；交叉引用一律函数内延迟 import，避免循环导入）。
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field

from ..common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)
from ..common.lock_value import (
    finite_time_or_none,
    idle_timeout_env_or_none,
    idle_timeout_int_or_none,
    single_line_or_none,
)
from ..common.principal_names import principal_or_none
from .account_context import AccountContext, require_account_principal
from .policy import require_bearer_payload, require_bearer_payload_allow_locked

logger = logging.getLogger(__name__)

# proof43: formal self-session surface (old /v1/auth idle-lock faces deleted)
router = APIRouter(prefix="/v1/me/session", tags=["me"])

#: 环境变量：闲置超时（秒）。环境变量权威，优先于持久化设置文件；
#: 未设时读设置文件；都没有时用默认值。0 = 关闭闲置锁。
IDLE_LOCK_TIMEOUT_ENV = "JARVIS_IDLE_LOCK_TIMEOUT_SECONDS"
#: 显式锁落盘文件覆盖（测试隔离用）。
IDLE_LOCK_FILE_ENV = "JARVIS_IDLE_LOCK_FILE"

DEFAULT_IDLE_LOCK_TIMEOUT_SECONDS = 900  # 15 分钟
MIN_IDLE_LOCK_TIMEOUT_SECONDS = 60
MAX_IDLE_LOCK_TIMEOUT_SECONDS = 8 * 3600  # 8 小时
DISABLED_IDLE_LOCK_TIMEOUT_SECONDS = 0

LOCKED_REASON_MANUAL = "manual"
LOCKED_REASON_IDLE_TIMEOUT = "idle_timeout"

#: 423 响应体（policy 与本模块共用同一口径）。
SESSION_LOCKED_CODE = "SESSION_LOCKED"
SESSION_LOCKED_MESSAGE = "会话已锁定，请重新认证后继续"


# ---------------------------------------------------------------------------
# 超时配置
# ---------------------------------------------------------------------------


def _clamp_timeout(value: int) -> int:
    """取值域：0 = 关闭；其余夹取 60..28800 秒。"""
    if value == DISABLED_IDLE_LOCK_TIMEOUT_SECONDS:
        return DISABLED_IDLE_LOCK_TIMEOUT_SECONDS
    return max(
        MIN_IDLE_LOCK_TIMEOUT_SECONDS,
        min(MAX_IDLE_LOCK_TIMEOUT_SECONDS, value),
    )


def _parse_timeout(raw: str) -> Optional[int]:
    # lock-check-c: integer text only; float text ("0.9") used to
    # truncate to 0 and silently disable the idle lock.
    value = idle_timeout_env_or_none(raw)
    return None if value is None else _clamp_timeout(value)


def idle_timeout_seconds() -> int:
    """当前生效的闲置超时（秒）：env > 设置文件 > 默认 900。

    env 非法时记 warning 并退回设置文件/默认值，不炸启动与请求。
    """
    raw_env = (os.environ.get(IDLE_LOCK_TIMEOUT_ENV) or "").strip()
    if raw_env:
        parsed = _parse_timeout(raw_env)
        if parsed is not None:
            return parsed
        logger.warning(
            "%s=%r 非法，退回持久化设置/默认值", IDLE_LOCK_TIMEOUT_ENV, raw_env
        )
    try:
        from .account_settings import idle_lock_timeout_seconds as _stored_timeout

        stored = _stored_timeout()
        if stored is not None:
            parsed = _parse_timeout(str(stored))
            if parsed is not None:
                return parsed
    except Exception:  # noqa: BLE001 - 设置文件损坏不阻断认证面
        logger.warning("读取闲置锁设置失败，退回默认值", exc_info=True)
    return DEFAULT_IDLE_LOCK_TIMEOUT_SECONDS


def set_idle_timeout_seconds(value: int) -> int:
    """校验并持久化闲置超时；返回写入后的生效值。

    只接受 0（关闭）或 60..28800；其余抛 ValueError（调用方转 400）。
    """
    judged = idle_timeout_int_or_none(value)
    if judged is None:
        # lock-check-c: float/str/bool refused, never truncated.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("idle_timeout_seconds 须为整数秒")
        ivalue = value
    else:
        ivalue = judged
    if ivalue != DISABLED_IDLE_LOCK_TIMEOUT_SECONDS and (
        ivalue < MIN_IDLE_LOCK_TIMEOUT_SECONDS
        or ivalue > MAX_IDLE_LOCK_TIMEOUT_SECONDS
    ):
        raise ValueError(
            "idle_timeout_seconds 须为 0（关闭）或 "
            f"{MIN_IDLE_LOCK_TIMEOUT_SECONDS}..{MAX_IDLE_LOCK_TIMEOUT_SECONDS} 秒"
        )
    from .account_settings import set_idle_lock_timeout_seconds

    set_idle_lock_timeout_seconds(ivalue)
    return ivalue


# ---------------------------------------------------------------------------
# 锁状态（进程内活动时间 + 落盘显式锁）
# ---------------------------------------------------------------------------

_state_lock = threading.Lock()
_last_activity: Dict[str, float] = {}
_explicit_locks: Dict[str, Dict[str, Any]] = {}
_explicit_locks_loaded = False
#: 已写过自动锁跃迁审计的主体；写失败不入集，下次请求重试。
_auto_lock_audit_done: set = set()


def _locks_path() -> str:
    from ..common.data_paths import resolve_store_path

    return resolve_store_path(
        "idle_lock.json",
        Path.home() / ".jarvis" / "idle_lock.json",
        env_var=IDLE_LOCK_FILE_ENV,
    )


def _load_explicit_locks() -> None:
    global _explicit_locks_loaded
    if _explicit_locks_loaded:
        return
    _explicit_locks_loaded = True
    try:
        raw = json.loads(read_text_with_retry(_locks_path()))
    except (OSError, ValueError):
        return
    if isinstance(raw, dict):
        for principal, entry in raw.items():
            # lock-check-c: stored rows are judged, not trusted —
            # garbage locked_at crashed lock_state, extra fields
            # (secrets) rode back out on the next persist.
            pid = principal_or_none(principal)
            if pid is None or not isinstance(entry, dict):
                continue
            locked_at = finite_time_or_none(entry.get("locked_at"))
            if locked_at is None or locked_at <= 0:
                continue
            _explicit_locks[pid] = {
                "locked_at": locked_at,
                "reason": single_line_or_none(entry.get("reason"), 64)
                or LOCKED_REASON_MANUAL,
                "principal": pid,
            }


def _persist_explicit_locks() -> None:
    """落盘显式锁（只在 lock/unlock 跃迁时调用，不在每次请求上写盘）。"""
    path = _locks_path()
    with exclusive_file_lock(f"{path}.lock", description="离席锁"):
        atomic_write_text(
            path,
            json.dumps(_explicit_locks, ensure_ascii=False, indent=2, sort_keys=True),
        )


def touch(principal: str, now: Optional[float] = None) -> None:
    """记录一次已认证活动（超时前操作重置计时，不误锁）。"""
    pid = principal_or_none(principal)
    if pid is None:
        return
    at = time.time() if now is None else finite_time_or_none(now)
    if at is None:
        return
    with _state_lock:
        _last_activity[pid] = at


def lock_now(
    principal: str, reason: str = LOCKED_REASON_MANUAL
) -> Dict[str, Any]:
    """显式锁定某主体（幂等），返回锁记录。"""
    pid = principal_or_none(principal)
    if pid is None:
        return {}
    judged_reason = single_line_or_none(reason, 64) or LOCKED_REASON_MANUAL
    now = time.time()
    with _state_lock:
        _load_explicit_locks()
        entry = _explicit_locks.get(pid)
        if entry is None:
            entry = {
                "locked_at": now,
                "reason": judged_reason,
                "principal": pid,
            }
            _explicit_locks[pid] = entry
            _persist_explicit_locks()
        return dict(entry)


def unlock(principal: str) -> bool:
    """清除某主体的显式锁；返回此前是否处于显式锁定态。

    解锁即一次新的活动起点：last_activity 置为此刻，新会话享有完整
    闲置窗口；自动锁跃迁审计标志一并清除。
    """
    pid = principal_or_none(principal)
    if pid is None:
        return False
    with _state_lock:
        _load_explicit_locks()
        had = _explicit_locks.pop(pid, None) is not None
        _auto_lock_audit_done.discard(pid)
        _last_activity[pid] = time.time()
        if had:
            _persist_explicit_locks()
        return had


def lock_state(principal: str, now: Optional[float] = None) -> Dict[str, Any]:
    """某主体的锁状态快照（不写审计、不改状态）。

    locked 为真分两种：显式锁（locked_reason=manual），或闲置超时
    （locked_reason=idle_timeout，locked_at 为超时时刻的推算值）。
    """
    pid = principal_or_none(principal) or ""
    judged_now = finite_time_or_none(now) if now is not None else None
    at = time.time() if judged_now is None else judged_now
    timeout = idle_timeout_seconds()
    if not pid:
        return {
            "locked": False,
            "locked_at": None,
            "locked_reason": None,
            "last_activity_at": None,
            "idle_seconds": None,
            "idle_timeout_seconds": timeout,
            "enabled": timeout != DISABLED_IDLE_LOCK_TIMEOUT_SECONDS,
        }
    with _state_lock:
        _load_explicit_locks()
        entry = _explicit_locks.get(pid)
        if entry is not None:
            return {
                "locked": True,
                "locked_at": finite_time_or_none(entry.get("locked_at")) or at,
                "locked_reason": single_line_or_none(entry.get("reason"), 64)
                or LOCKED_REASON_MANUAL,
                "last_activity_at": _last_activity.get(pid),
                "idle_seconds": None,
                "idle_timeout_seconds": timeout,
                "enabled": timeout != DISABLED_IDLE_LOCK_TIMEOUT_SECONDS,
            }
        last = _last_activity.get(pid)
        if last is None:
            # 重启后尚无活动记录：按“重启时刻即活动”处理，不误锁。
            _last_activity[pid] = at
            last = at
        idle = max(0.0, at - last)
        enabled = timeout != DISABLED_IDLE_LOCK_TIMEOUT_SECONDS
        timed_out = bool(enabled and idle > timeout)
        return {
            "locked": timed_out,
            "locked_at": (last + timeout) if timed_out else None,
            "locked_reason": LOCKED_REASON_IDLE_TIMEOUT if timed_out else None,
            "last_activity_at": last,
            "idle_seconds": idle,
            "idle_timeout_seconds": timeout,
            "enabled": enabled,
        }


def check_locked(
    principal: str,
    *,
    token_iat: Optional[float] = None,
    token_grant: str = "",
) -> Optional[Dict[str, Any]]:
    """供 policy.require_bearer_payload 调用：先查锁，再记活动。

    顺序是关键：必须先按**上次**活动时间判定是否超时，再把本次请求
    记为新的活动；反过来（先 touch 再查）会把计时清零，自动锁永远
    触发不了。未锁回 None；锁定时回锁状态快照（本次请求不记活动，
    锁定时长继续累计）。自动锁跃迁审计由调用方（policy）经
    ``maybe_audit_auto_lock`` 另行处理——本函数保持无审计副作用，
    单元测试可直调。

    新鲜认证基线：非 refresh 签发的令牌，其 iat 本身就是一次认证
    活动（密码登录/激活/内部签发）。主体闲置超窗后重新登录拿到新
    令牌，首个请求不该因**登录前**的闲置被 423——那等于登录成功
    即锁死。refresh 换出的令牌带 grant=refresh，不享此基线：刷新
    不是再认证，锁定期刷新不破锁（既有口径不变）。显式手动锁不受
    iat 影响，仍须 unlock 再认证清除。
    """
    iat = finite_time_or_none(token_iat)
    if iat and str(token_grant or "") != "refresh":
        pid = principal_or_none(principal)
        if pid:
            with _state_lock:
                _load_explicit_locks()
                explicit = pid in _explicit_locks
                last = _last_activity.get(pid)
                # last 缺失（重启后首请求）保持既有「重启时刻即活动」
                # 口径由 lock_state 处理，不用 iat 把它提前。
                if not explicit and last is not None and iat > last:
                    _last_activity[pid] = iat
    state = lock_state(principal)
    if state["locked"]:
        return state
    touch(principal)
    return None


def maybe_audit_auto_lock(principal: str, state: Dict[str, Any]) -> bool:
    """自动锁跃迁审计（每个主体每轮锁定只写一次）。

    返回审计是否已写（True = 已写或本轮无需写；False = 写失败，
    下次请求重试）。显式锁不走这里（lock 端点直接审计）。
    审计写失败只记 warning + 返回 False，绝不静默吞错，也绝不
    阻断 423 本身。
    """
    pid = principal_or_none(principal) or ""
    if not isinstance(state, dict) or (
        state.get("locked_reason") != LOCKED_REASON_IDLE_TIMEOUT
    ):
        return True
    with _state_lock:
        if pid in _auto_lock_audit_done:
            return True
    try:
        from .auth import _audit

        written = _audit(
            "session_locked",
            pid,
            {
                "action": "session.locked",
                "reason": LOCKED_REASON_IDLE_TIMEOUT,
                "idle_timeout_seconds": state.get("idle_timeout_seconds"),
            },
        )
    except Exception:  # noqa: BLE001 - 审计失败不阻断锁本身
        logger.warning("离席锁自动锁定审计写失败 principal=%s", pid, exc_info=True)
        return False
    if not written:
        logger.warning(
            "离席锁自动锁定审计未写入 principal=%s（下次请求重试）", pid
        )
        return False
    with _state_lock:
        _auto_lock_audit_done.add(pid)
    return True


def reset_for_tests() -> None:
    """测试隔离：清空进程内锁状态与活动时间（不删落盘文件本身）。"""
    global _explicit_locks_loaded
    with _state_lock:
        _last_activity.clear()
        _explicit_locks.clear()
        _explicit_locks_loaded = False
        _auto_lock_audit_done.clear()


# ---------------------------------------------------------------------------
# 端点
# ---------------------------------------------------------------------------


def _principal_of(payload: Any) -> str:
    # principal-check-b: container sub never str()-ifies into a
    # repr principal that could collide with a lock record.
    from ..common.principal_names import principal_or_none

    return principal_or_none(getattr(payload, "sub", "")) or ""


def _audit_notice(snapshot: int, operation: str) -> Dict[str, Any]:
    """复用 auth 的显性口径：审计写失败时响应里带 audit_written=false。"""
    try:
        from .auth import audit_notice_after

        return audit_notice_after(snapshot, operation)
    except Exception:  # noqa: BLE001 - 显性化本身失败不阻断主操作
        return {}


def _require_owner_dep(
    context: AccountContext = Depends(require_account_principal),
) -> AccountContext:
    """Owner 门禁（延迟 import owner，避免顶层循环导入；判定逻辑与
    ``owner.require_owner`` 完全同一份，见 auth._require_owner）。"""
    from .owner import require_owner

    return require_owner(context)


@router.get("/idle-lock", response_model=Dict[str, Any])
def idle_lock_status(
    payload=Depends(require_bearer_payload_allow_locked),
) -> Dict[str, Any]:
    """当前会话的离席锁状态（锁定时仍可查，供锁屏轮询）。"""
    state = lock_state(_principal_of(payload))
    return {
        "principal": _principal_of(payload),
        **state,
    }


class LockRequest(BaseModel):
    reason: Optional[str] = Field(
        default=None, max_length=64, description="锁定原因（默认 manual）"
    )


@router.post("/lock", response_model=Dict[str, Any])
def idle_lock_now(
    req: LockRequest = Body(default_factory=LockRequest),
    payload=Depends(require_bearer_payload_allow_locked),
) -> Dict[str, Any]:
    """立即锁定当前会话（幂等；锁定时重复调用仍回 200）。"""
    from .auth import _audit, audit_failure_snapshot

    principal = _principal_of(payload)
    snapshot = audit_failure_snapshot()
    reason = (req.reason or LOCKED_REASON_MANUAL).strip() or LOCKED_REASON_MANUAL
    entry = lock_now(principal, reason=reason)
    _audit(
        "session_locked",
        principal,
        {"action": "session.locked", "reason": reason},
    )
    response: Dict[str, Any] = {
        "principal": principal,
        "locked": True,
        "locked_at": entry.get("locked_at"),
        "locked_reason": entry.get("reason", reason),
    }
    response.update(_audit_notice(snapshot, "离席锁定"))
    return response


class UnlockRequest(BaseModel):
    secret: str = Field(..., min_length=1, max_length=512, description="再认证凭据")
    totp_code: Optional[str] = Field(
        default=None, max_length=64, description="双重验证第二步（若账号已开启）"
    )


@router.post("/unlock", response_model=Dict[str, Any])
def idle_unlock(
    req: UnlockRequest,
    payload=Depends(require_bearer_payload_allow_locked),
) -> Dict[str, Any]:
    """再认证并解锁：与登录同等强度（密码 + TOTP + 节流）。

    成功后清锁并签发全新令牌对（复用 authenticate）；失败（401/403/
    429）时锁保持，响应与登录失败同口径。
    """
    from .auth import AuthError, _audit, audit_failure_snapshot, authenticate

    principal = _principal_of(payload)
    metadata = getattr(payload, "metadata", None) or {}
    client = str(metadata.get("client") or "web")
    snapshot = audit_failure_snapshot()
    try:
        pair = authenticate(
            principal, req.secret, client=client, totp_code=req.totp_code
        )
    except AuthError as exc:
        raise HTTPException(
            status_code=exc.status_code, detail=exc.detail, headers=exc.headers
        ) from exc
    was_locked = unlock(principal)
    _audit(
        "session_unlocked",
        principal,
        {"action": "session.unlocked", "client": client, "was_locked": was_locked},
    )
    response: Dict[str, Any] = {
        "principal": principal,
        "unlocked": True,
        "was_locked": was_locked,
        **pair,
    }
    response.update(_audit_notice(snapshot, "离席解锁"))
    return response


class IdleLockSettingsRequest(BaseModel):
    idle_timeout_seconds: int = Field(
        ...,
        description="闲置超时（秒）：0 = 关闭；其余 60..28800",
    )


@router.put("/idle-lock/settings", response_model=Dict[str, Any])
def idle_lock_settings(
    req: IdleLockSettingsRequest,
    payload=Depends(require_bearer_payload),
    _owner: AccountContext = Depends(_require_owner_dep),
) -> Dict[str, Any]:
    """机主专属：设置闲置超时（持久化到 account_settings.json）。"""
    try:
        effective = set_idle_timeout_seconds(req.idle_timeout_seconds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "idle_timeout_seconds": effective,
        "enabled": effective != DISABLED_IDLE_LOCK_TIMEOUT_SECONDS,
    }
