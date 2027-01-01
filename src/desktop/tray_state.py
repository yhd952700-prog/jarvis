"""托盘状态来源：从网关读**真实**执行态；读不到就明说"看不到"，不猜。

状态口径
--------
* ``stopped``：网关进程没在跑（由 ``app`` 判定，本模块不产出）。
* ``error``：接口读失败，或有执行个体处于 ``failed``。
* ``waiting``：有等待人工确认的高危动作（``/v1/policy/approvals/pending``）。
* ``working``：有 ``state=running`` 的 Goal。
* ``idle``：以上都没有。
优先级：``stopped > error > waiting > working > idle``。

零账号定版：桌面壳自己经回环 ``POST /v1/auth/local-session`` 取本机会话
令牌（与前端同一入口），不依赖旧免密凭据或前端回传；access 令牌 15 分钟
过期后自动重取。实在取不到令牌/读不到接口时 ``authenticated=False``：
``app`` 只显示 ``idle/stopped/error``，tooltip 写"任务状态读取中/暂时
不可见"，绝不出现"未登录"文案，也不显示猜出来的"执行中/等你确认"。

"暂停 AI 员工接活"
------------------
* 动作 = 把所有**当前账号可见**的执行个体（``/v1/employees`` 的 ``agents``）
  逐个 ``POST /v1/employees/{id}/pause``，不碰后端全局配置，也不阻止用户直接
  对话；恢复同理。
* 暂停意图持久化在 ``<DATA_DIR>/desktop/employees-paused.json``：进程重启后
  仍然是暂停态，**暂停期间新建的员工**由轮询器发现后立刻一并暂停，并在托盘
  气泡里点名提示（不会静默放过）。
"""

from __future__ import annotations
from src.common.atomic_write import read_bounded_text

import asyncio
import hashlib
import json
import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request

from src.common.redirect_guard import credential_safe_urlopen as urlopen

from src.common.thread_stop import StoppableThreadMixin
from src.common.open_value import judged_base_url
from src.common.tray_value import (
    agent_id_or_none,
    count_or_none,
    duration_or_default,
    expires_or_zero,
    paused_or_false,
    paused_payload_or_false,
    status_or_empty,
    token_or_empty,
    tray_text_for_display,
)

from .tray import STATE_ERROR, STATE_IDLE, STATE_WAITING, STATE_WORKING
from src.common.policy_value import EMPTY_DOT_SEGMENTS

logger = logging.getLogger(__name__)

PAUSED_FILE = "employees-paused.json"
#: 轮询间隔：托盘状态不需要秒级；4s 足够"看得到在跑"，又不会让网关白忙。
POLL_INTERVAL = 4.0
#: 单次接口超时（本机回环）。
HTTP_TIMEOUT = 2.0
#: 自动暂停新员工失败后，隔多久再试（避免每 4s 重复打同一个失败请求）。
RETRY_PAUSE_AFTER = 30.0
#: 执行个体的终态：不再自动暂停（暂停对它们没有意义）。
_SKIP_PAUSE = {"paused", "stopped"}


# ---------------------------------------------------------------------- #
# 暂停意图的持久化
# ---------------------------------------------------------------------- #
def _paused_path(data_dir: Path | str) -> Path:
    return Path(data_dir) / "desktop" / PAUSED_FILE


def read_paused(data_dir: Path | str) -> bool:
    """读取"AI 员工接活已暂停"的持久化意图；读不到按未暂停处理。

    Duplicate / shadow-spelled keys judge through the
    tray authority (any real true wins); deep nesting
    reads unpaused instead of crashing startup with
    RecursionError (tray-check-b).
    """
    try:
        path = _paused_path(data_dir)
        if path.stat().st_size > 65536:
            return False
        pairs = json.loads(
            read_bounded_text(path, 65536),
            object_pairs_hook=lambda items: items,
            parse_constant=_reject_constant,
        )
    except (OSError, ValueError, RecursionError):
        return False
    return paused_payload_or_false(pairs)


def _reject_constant(value: str) -> Any:
    raise ValueError(f"non-JSON constant: {value}")


def write_paused(data_dir: Path | str, paused: bool, *, employees: int | None = None) -> None:
    """写入暂停意图（含时间与当时的员工数，便于排障时解释状态）。"""
    path = _paused_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "paused": paused_or_false(paused),
        "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "employees": count_or_none(employees),
    }
    from src.common.atomic_write import atomic_write_text

    atomic_write_text(path, json.dumps(payload, ensure_ascii=False))
    logger.info("evt=employees.pause_flag paused=%s employees=%s", payload["paused"], payload["employees"])


# ---------------------------------------------------------------------- #
# HTTP
# ---------------------------------------------------------------------- #
def _request_json(
    base_url: str,
    path: str,
    token: str,
    *,
    method: str = "GET",
    timeout: float = HTTP_TIMEOUT,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any] | None]:
    """发一次带 Bearer 的请求，返回 ``(状态码, JSON)``。

    只记录状态码，不记录响应体（可能含账号名）。网络失败返回 ``(0, None)``。
    """
    # Tray-check-b: the bearer token only ever goes to a
    # judged loopback base on a canonical /v1 path -- a
    # tampered/external/credential base or traversal path
    # sent the local-session token off-box / off-route.
    base = judged_base_url(base_url)
    if not base or not _judged_tray_path(path):
        return 0, None
    token = token_or_empty(token)
    timeout = duration_or_default(timeout, HTTP_TIMEOUT, low=0.1, high=60.0)
    url = base + path
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    request = Request(url, method=method, data=data)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - 本机回环
            raw = response.read(2_000_001)
            status = getattr(response, "status", 200)
            if type(status) is not int or not 100 <= status <= 599:
                return 0, None
            if type(raw) is not bytes or len(raw) > 2_000_000:
                return status, None
    except HTTPError as exc:
        code = exc.code
        return (code if type(code) is int and 100 <= code <= 599 else 0), None
    except (URLError, OSError, ValueError):
        return 0, None
    try:
        # Duplicate keys refuse the body (last-wins let a
        # second count replace the judged one) and deep
        # nesting / NaN constants refuse instead of
        # crashing the poller (tray-check-b).
        body = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        ) if raw else {}
    except (ValueError, UnicodeDecodeError, RecursionError):
        return status, None
    return status, body if type(body) is dict else None


def _strict_object(pairs: list) -> dict:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _judged_tray_path(path: Any) -> bool:
    if type(path) is not str or not path.startswith("/v1/") \
            or len(path) > 1024 or "\\" in path or "?" in path \
            or "#" in path or "//" in path:
        return False
    return all(segment not in EMPTY_DOT_SEGMENTS
               and "%2e" not in segment.casefold()
               and "%2f" not in segment.casefold()
               and "%5c" not in segment.casefold()
               for segment in path.split("/")[1:])


#: Agent rows scanned per poll (tray-check-b): an
#: unbounded list was scanned whole every 4 seconds.
_MAX_AGENT_ROWS = 10_000


def _agent_rows(body: dict[str, Any] | None) -> list[dict[str, Any]]:
    rows = body.get("agents") if type(body) is dict else None
    if type(rows) is not list:
        return []
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for row in rows[:_MAX_AGENT_ROWS]:
        if type(row) is not dict:
            continue
        agent_id = agent_id_or_none(row.get("id"))
        # Case/fullwidth/human spellings are one employee
        # (tray-check-b), never a second pause request.
        key = agent_id.casefold() if agent_id else ""
        if agent_id is None or key in seen:
            continue
        seen.add(key)
        result.append({**row, "id": agent_id})
    return result


def _employee_count(body: dict[str, Any] | None) -> int | None:
    if not isinstance(body, dict):
        return None
    count = count_or_none(body.get("employee_count"))
    if count is not None:
        return count
    employees = body.get("employees")
    # Exact list, count-capped (tray-check-b): a
    # 10,000,001-row list presented as the employee count.
    return count_or_none(len(employees)) if type(employees) is list else None


def pause_all(base_url: str, token: str, *, timeout: float = HTTP_TIMEOUT) -> dict[str, Any]:
    """暂停所有可见执行个体；返回真实计数（不夸大成功数）。"""
    status, body = _request_json(base_url, "/v1/employees", token, timeout=timeout)
    if status != 200 or body is None:
        return {"ok": False, "status": status, "paused": 0, "failed": 0, "employees": None}
    agents = _agent_rows(body)
    targets = [
        row for row in agents if status_or_empty(row.get("status")) not in _SKIP_PAUSE
    ]
    paused = failed = 0
    for row in targets:
        code, _ = _request_json(
            base_url,
            f"/v1/employees/{quote(str(row['id']), safe='')}/pause",
            token,
            method="POST",
            timeout=timeout,
        )
        if code == 200:
            paused += 1
        else:
            failed += 1
    logger.info(
        "evt=employees.paused agents=%s paused=%s failed=%s",
        len(agents),
        paused,
        failed,
    )
    return {
        "ok": failed == 0,
        "status": status,
        "paused": paused,
        "failed": failed,
        "employees": _employee_count(body),
        "agents": len(agents),
    }


def resume_all(base_url: str, token: str, *, timeout: float = HTTP_TIMEOUT) -> dict[str, Any]:
    """恢复所有处于暂停状态的执行个体；返回真实计数。"""
    status, body = _request_json(base_url, "/v1/employees", token, timeout=timeout)
    if status != 200 or body is None:
        return {"ok": False, "status": status, "resumed": 0, "failed": 0, "employees": None}
    agents = _agent_rows(body)
    targets = [row for row in agents if status_or_empty(row.get("status")) == "paused"]
    resumed = failed = 0
    for row in targets:
        code, _ = _request_json(
            base_url,
            f"/v1/employees/{quote(str(row['id']), safe='')}/resume",
            token,
            method="POST",
            timeout=timeout,
        )
        if code == 200:
            resumed += 1
        else:
            failed += 1
    logger.info(
        "evt=employees.resumed agents=%s resumed=%s failed=%s",
        len(agents),
        resumed,
        failed,
    )
    return {
        "ok": failed == 0,
        "status": status,
        "resumed": resumed,
        "failed": failed,
        "employees": _employee_count(body),
        "agents": len(agents),
    }


def logout_token(base_url: str, token: str, *, timeout: float = HTTP_TIMEOUT) -> int:
    """撤销服务端令牌（退出登录用）；返回状态码，失败静默。"""
    status, _ = _request_json(
        base_url, "/v1/auth/logout", token, method="POST", timeout=timeout
    )
    return status


def fetch_local_session_token(
    base_url: str, *, timeout: float = HTTP_TIMEOUT
) -> tuple[str, float]:
    """经回环零账号入口取本机会话令牌，返回 ``(token, expires_at)``。

    与前端 ``POST /v1/auth/local-session`` 同一入口（非回环来源服务端
    403）；桌面壳与网关同机，天然满足。取不到返回 ``("", 0.0)``，
    调用方节流重试，绝不把失败写成"未登录"。
    """
    status, body = _request_json(
        base_url,
        "/v1/auth/local-session",
        "",
        method="POST",
        timeout=timeout,
        payload={"client": "desktop"},
    )
    if status != 200 or not isinstance(body, dict):
        logger.warning("evt=tray.local_session_failed status=%s", status)
        return "", 0.0
    token = token_or_empty(body.get("access_token")) or token_or_empty(
        body.get("token")
    )
    expires = expires_or_zero(body.get("expires_at")) if token else 0.0
    if token:
        logger.info("evt=tray.local_session_ready")
    return token, expires


# ---------------------------------------------------------------------- #
# 管理员审批队列（OpenMausBot admin_scope 接线，五家融合 B 线）
# ---------------------------------------------------------------------- #
#: 只有管理员能看的审批队列；非管理员会话每轮轮询（4s）都会吃 403。
APPROVALS_PENDING_PATH = "/v1/policy/approvals/pending"


class _AdminScopeRefusal(Exception):
    """把本路由的 403 适配成 admin_scope 的 cause 形状（status/message）。

    该路由唯一的门是 ``require_admin_principal``，403 即“本会话缺
    管理员权限”；服务端 detail 是中文文案、``_request_json`` 又不
    回传错误体，故在客户端按路由语义适配，不改服务端文案。
    """

    def __init__(self) -> None:
        super().__init__("session lacks the admin scope for approvals queue")
        self.status = 403
        self.message = "session lacks the admin scope for approvals queue"


def _pending_approvals_request(
    base_url: str, token: str, *, timeout: float = HTTP_TIMEOUT
) -> tuple[int, dict[str, Any] | None]:
    """读审批队列；经 admin_scope 闩锁，403 后 TTL 内不再重复问。

    flag ``JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED`` 默认开（显式关
    或垃圾值关）：关时每轮真请求。开时首次 403 后按
    (网关 base_url, 令牌指纹) 闩锁 60 秒——换账号/换网关即重新
    问，管理员授权后至多 60 秒恢复可见，绝不永久看不到审批；
    ``pending_approvals`` 保持 None 语义不变。非 403 不闩锁。
    import 失败/已有事件循环时（尚未发请求）回落直连；闩锁路径
    已发请求后异常绝不重发（防渠道重复请求），答 ``(0, None)``。
    """
    try:
        from src.integrations.openmausbot.admin_scope import (
            admin_scope_enabled,
            unless_refused,
        )

        if not admin_scope_enabled():
            raise ImportError("admin_scope flag off")
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass  # 无运行中事件循环：可 asyncio.run 闩锁路径
        else:
            raise ImportError("running event loop; latch path unavailable")
    except Exception:  # noqa: BLE001 - flag 关/import 失败回落直连
        return _request_json(
            base_url, APPROVALS_PENDING_PATH, token, timeout=timeout
        )

    async def _ask() -> tuple[int, dict[str, Any] | None]:
        status, body = _request_json(
            base_url, APPROVALS_PENDING_PATH, token, timeout=timeout
        )
        if status == 403:
            raise _AdminScopeRefusal()
        return status, body

    route_key = (
        f"{base_url.rstrip('/')}{APPROVALS_PENDING_PATH}"
        f"#{hashlib.sha256(token.encode('utf-8')).hexdigest()[:12]}"
    )
    try:
        return asyncio.run(unless_refused(route_key, _ask, (403, None)))
    except Exception:  # noqa: BLE001 - 已发请求，绝不重发；下轮再试
        logger.warning("admin_scope latch failed", exc_info=True)
        return 0, None


# ---------------------------------------------------------------------- #
# 快照
# ---------------------------------------------------------------------- #
def compute_state(
    *,
    pending_approvals: int | None,
    running_goals: int,
    failed_agents: int,
    api_error: bool = False,
) -> str:
    """按 ``error > waiting > working > idle`` 给出状态位。"""
    if api_error or (count_or_none(failed_agents) or 0) > 0:
        return STATE_ERROR
    if (count_or_none(pending_approvals) or 0) > 0:
        return STATE_WAITING
    if (count_or_none(running_goals) or 0) > 0:
        return STATE_WORKING
    return STATE_IDLE


def fetch_snapshot(
    base_url: str,
    token: str,
    *,
    timeout: float = HTTP_TIMEOUT,
) -> dict[str, Any]:
    """读一次真实状态；无令牌或 401 时返回 ``authenticated=False``。"""
    token = token_or_empty(token)
    if not token:
        return {
            "authenticated": False,
            "auth_expired": False,
            "state": STATE_IDLE,
            "employees": None,
            "agents": 0,
            "running_goals": 0,
            "pending_approvals": None,
            "failed_agents": 0,
            "error": None,
        }
    goals_status, goals_body = _request_json(
        base_url, "/v1/goals", token, timeout=timeout
    )
    if goals_status == 401:
        return {
            "authenticated": False,
            "auth_expired": True,
            "state": STATE_IDLE,
            "employees": None,
            "agents": 0,
            "running_goals": 0,
            "pending_approvals": None,
            "failed_agents": 0,
            "error": None,
        }
    goals = (goals_body or {}).get("goals") if type(goals_body) is dict else None
    goals = goals if type(goals) is list else []
    running = sum(
        1 for item in goals[:_MAX_AGENT_ROWS]
        if type(item) is dict and status_or_empty(item.get("state")) == "running"
    )
    api_error = goals_status != 200 or not isinstance(goals_body, dict)

    emp_status, emp_body = _request_json(
        base_url, "/v1/employees", token, timeout=timeout
    )
    agents = _agent_rows(emp_body)
    failed_agents = sum(
        1 for row in agents if status_or_empty(row.get("status")) == "failed"
    )
    employees = _employee_count(emp_body) if emp_status == 200 else None
    if emp_status != 200 or not isinstance(emp_body, dict):
        api_error = True

    pending: int | None = None
    approval_status, approval_body = _pending_approvals_request(
        base_url, token, timeout=timeout
    )
    if approval_status == 200 and isinstance(approval_body, dict):
        pending = count_or_none(approval_body.get("count"))
    elif approval_status != 403:
        # 403 = 不是管理员，看不到审批队列：这是"权限看不到"，不是
        # "没有待确认"，保持 None 且不算接口错误；其余失败是真错误，
        # 不能静默读成空闲。
        api_error = True
    if 401 in (emp_status, approval_status):
        return {
            "authenticated": False,
            "auth_expired": True,
            "state": STATE_IDLE,
            "employees": None,
            "agents": 0,
            "running_goals": 0,
            "pending_approvals": None,
            "failed_agents": 0,
            "error": None,
        }

    error_text = None
    if api_error:
        error_text = "读取任务状态失败（网关接口不可达）"

    return {
        "authenticated": True,
        "auth_expired": False,
        "state": compute_state(
            pending_approvals=pending,
            running_goals=running,
            failed_agents=failed_agents,
            api_error=api_error,
        ),
        "employees": employees,
        "agents": len(agents),
        "running_goals": running,
        "pending_approvals": pending,
        "failed_agents": failed_agents,
        "error": error_text,
    }


class TrayStatePoller(StoppableThreadMixin):
    """后台轮询托盘状态；暂停期间负责把"新来的员工"一并暂停。"""

    def __init__(
        self,
        *,
        base_url: Callable[[], str],
        token: Callable[[], str],
        on_snapshot: Callable[[dict[str, Any]], None],
        on_auth_expired: Callable[[], None] | None = None,
        paused: Callable[[], bool] | None = None,
        interval: float = POLL_INTERVAL,
        timeout: float = HTTP_TIMEOUT,
    ) -> None:
        self._base_url = base_url
        self._token = token
        self._on_snapshot = on_snapshot
        self._on_auth_expired = on_auth_expired
        self._paused = paused or (lambda: False)
        self._interval = duration_or_default(
            interval, POLL_INTERVAL, low=0.5, high=3600.0
        )
        self._timeout = duration_or_default(
            timeout, HTTP_TIMEOUT, low=0.1, high=60.0
        )
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        #: 已提示过的"暂停期间新员工"，避免每次轮询重复弹气泡。
        self._announced: set[str] = set()
        #: 自动暂停失败过的 agent id → 下次重试时间（避免每轮都打）。
        self._pause_retry_at: dict[str, float] = {}

    def start(self) -> None:
        self._spawn_thread("jarvis-tray-state", self._run, clear_stop=True)

    def stop(self) -> None:
        # Single-instance (v71): mixin stop keeps the handle while
        # a hung poll is still stopping; clearing _thread here let
        # a restart spawn a second poller beside the hung one.
        # Join bound matches the old override (interval_s absent
        # on the poller, so the mixin waits 1 + 1 seconds).
        StoppableThreadMixin.stop(self)

    def _run(self) -> None:
        # Capture this generation's event: a pending restart swaps
        # self._stop for a fresh event only after this loop exits.
        stop = self._stop
        while not stop.is_set():
            try:
                snapshot = self.poll_once()
                self._on_snapshot(snapshot)
            except Exception:  # noqa: BLE001 - 状态轮询不能拖垮托盘
                logger.warning("托盘状态轮询异常", exc_info=False)
            stop.wait(self._interval)

    def poll_once(self) -> dict[str, Any]:
        """读一次快照；暂停期间顺带补暂停新出现的执行个体。"""
        base = self._base_url() or ""
        token = self._token() or ""
        if not base:
            return {
                "authenticated": False,
                "auth_expired": False,
                "state": STATE_IDLE,
                "employees": None,
                "agents": 0,
                "running_goals": 0,
                "pending_approvals": None,
                "failed_agents": 0,
                "error": None,
            }
        snapshot = fetch_snapshot(base, token, timeout=self._timeout)
        if snapshot.get("auth_expired") and self._on_auth_expired is not None:
            self._on_auth_expired()
        if snapshot.get("authenticated"):
            snapshot["newly_paused"] = self._ensure_paused(base, token)
        return snapshot

    def _ensure_paused(self, base: str, token: str) -> list[str]:
        """暂停期间：把还没暂停的执行个体一并暂停，返回**本次新提示**的名字。

        失败按 agent 记一个重试时间，不在每一轮里反复打同一个失败请求。
        """
        if not paused_or_false(self._paused()):
            self._announced.clear()
            self._pause_retry_at.clear()
            return []
        status, body = _request_json(base, "/v1/employees", token, timeout=self._timeout)
        if status != 200 or body is None:
            return []
        now = time.monotonic()
        newly: list[str] = []
        for row in _agent_rows(body):
            agent_id = str(row["id"])
            if status_or_empty(row.get("status")) in _SKIP_PAUSE:
                continue
            if self._pause_retry_at.get(agent_id, 0.0) > now:
                continue
            code, _ = _request_json(
                base,
                f"/v1/employees/{quote(agent_id, safe='')}/pause",
                token,
                method="POST",
                timeout=self._timeout,
            )
            if code == 200:
                self._pause_retry_at.pop(agent_id, None)
                name = (
                    tray_text_for_display(row.get("employee_name"), 64)
                    or tray_text_for_display(row.get("name"), 64)
                    or agent_id
                )
                if agent_id not in self._announced:
                    self._announced.add(agent_id)
                    newly.append(name)
                logger.info("evt=employees.paused_new agent=%s", agent_id)
            else:
                self._pause_retry_at[agent_id] = now + RETRY_PAUSE_AFTER
                logger.warning("evt=employees.pause_failed agent=%s status=%s", agent_id, code)
        return newly


__all__ = [
    "PAUSED_FILE",
    "POLL_INTERVAL",
    "TrayStatePoller",
    "compute_state",
    "fetch_local_session_token",
    "fetch_snapshot",
    "logout_token",
    "pause_all",
    "read_paused",
    "resume_all",
    "write_paused",
]
