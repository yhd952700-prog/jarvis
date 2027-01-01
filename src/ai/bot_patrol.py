"""停摆 Bot 巡检与自动拉起（S3-4 巡检监督增量，定版第八节；TS 唯一权威适配）。

巡检作业挂既有 ``LocalScheduler``（作业名 ``jarvis.bot.patrol``，
注册在 ``src/tasks/local_handlers.py``），不新造调度器。本模块是
巡检的执行面：收集泵状态 → TS 核心判定停摆与拉起护栏 → 带护栏地
拉起 → 记审计 + 通报。

判定唯一权威是双引擎 TS 核心 ``sidecar/src/bot-patrol.ts``
（Paperclip heartbeat watchdog 判定形态，MIT @76e93e69）：停摆
判据、保护/终态集合、进度快照指纹、窗口上限/试用期从严/指数
退避/升级通报窗口都在 TS 核心，本模块不再自带任何判定（原
Python 判定已删）。落盘状态、泵、审计、通报留 Python 单真相。
核心不可用 fail-closed：本轮该 Bot 记 error 条目、绝不拉起、
绝不伪造判定、不回落本地判定。进程级急停同时 latch sidecar
（既有双引擎口径：急停下判定核心不服务，先解除急停、再手动
重启双引擎才恢复判定），故进程急停期间巡检记 error 条目零
拉起；GOV 急停（进程急停未置位）时核心可达，protected 判定
由 TS 核心给出。

## 停摆判据（写成文，逐条可测；判定在 TS 核心）

对象是 ``resident_pump.PUMPS`` 注册表里的每个常驻泵（一泵一 Bot）。
先判**保护态**（绝不拉起，见下节），再判终态停机（正常，不处理），
最后判停摆——满足任一即停摆：

1. **loop_dead**：泵已启动过（``started_at`` 非空）、当前无活任务
   （``resident=False``，即 run 协程已结束）、且状态不是终态停机——
   自循环协程死了（异常退出/被取消后无人续），Bot 无声停摆；
   注册后从未启动（``never_started``，如网关启动泵失败）同理。
2. **stopped_with_pending_work**：泵状态 ``stopped``、停机原因不在
   终态集合内，且仍有待办（队列有排队件，或泵跟踪的目标有非终态）。
3. **no_progress**：泵活着且 ``running``、有待办，但进度快照（跟踪
   目标状态 + 队列在跑/排队数 + 月 token 用量）在
   ``STALL_SECONDS``（默认 900 秒）内毫无变化——活着但不产出，
   典型如 executor 未绑定空转、执行器卡死。

无待办时不判停摆：没活干的 Bot 停着是正常的。

## 绝不拉起（硬约束）

* **急停态**：进程级急停（``src.automation.estop``）已触发 → 全部
  跳过。注：GOV 线的统一暂停状态若未落到本基线，巡检以急停 + 泵
  状态 + probation 既有状态为准（合并集成点见 LINE-REPORT）。
* **暂停/挂起态**：泵 ``state == "suspended"``（主权事项等审批）是
  「暂停即停、不得自行恢复」语义（定版第八节正式暂停语义），巡检
  绝不碰；``stopped(budget_exceeded)`` 是预算熔断停机，同样不拉
  （拉起只会立刻再撞预算闸）。
* **终态**：``stopped(goal_complete)`` 目标全完成，正常收工。

## 拉起护栏（判定在 TS 核心）

* 单位窗口（``WINDOW_SECONDS``，默认 3600 秒）内每 Bot 最多拉起
  ``MAX_RESTARTS`` 次（默认 3）；**试用期 Bot 按试用期纪律从严**：
  最多 ``PROBATION_MAX_RESTARTS`` 次（默认 1），且拉起只恢复泵的
  自循环——试用期派活仍须过泵上既有的 probation gate，巡检不代批、
  不绕闸。
* 退避：两次拉起的最小间隔按窗口内已拉起次数指数增长
  （``BASE_BACKOFF_SECONDS`` × 2^n，默认 60 秒起）。
* 达上限/退避未到：不拉起；达上限时发一条**升级通报**给机主
  （同窗口只发一次），如实记账。
* 每次拉起：写审计（kernel audit，与 probation 同口径）+ 通报
  （``alert_push`` 巡检信源）+ 记进巡检落盘状态。

## 落盘状态

``<数据目录>/patrol/patrol_state.json``：每 Bot 的拉起时刻列表、
进度快照与首次无进度时刻、已升级窗口。巡检进程重启后护栏不失忆。
进度快照指纹在 TS 核心逐字复刻原 Python json+sha256 口径，存量
快照跨移植仍可比（不静默重置无进度时钟）。

Space：泵绑了 Space 时以其 ``space_id`` 为信封，未绑走
global_legacy 桶（不授予任何权限），payload 跨 Space 认领由
TS 核心拒绝。

best-effort 边界：单个 Bot 的判定/拉起失败只记进本轮报告，不拖垮
其余 Bot 的巡检；通报失败不影响拉起本身（alert_push 自带 best-effort）。
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file
from src.common.background_blocking import (
    BackgroundBlockingBusy, run_background_blocking)
from src.common.monitor_value import (
    GOAL_VERDICTS,
    PUMP_VERDICTS,
    clean_patrol_state,
    patrol_epoch_or_none,
    patrol_goals,
    patrol_id,
    patrol_now_or_raise,
    patrol_reason,
    patrol_snapshot,
    patrol_stall_seconds,
    patrol_verdict,
    judged_pump_items,
    judged_tried_reports,
)
from src.common.poll_value import clean_poll_report, poll_now_or_raise
from src.common.restart_value import (
    judged_backoff_seconds,
    judged_escalated_window,
    judged_flag,
    judged_max_restarts,
    judged_probation_state,
    judged_restart_times,
    judged_window_seconds,
)
from src.common.state_audit import state_change_audit

import asyncio
import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

STALL_SECONDS = 900.0
WINDOW_SECONDS = 3600.0
MAX_RESTARTS = 3
PROBATION_MAX_RESTARTS = 1
BASE_BACKOFF_SECONDS = 60.0
GOAL_STALL_SECONDS = 86400.0


class BotPatrolUnavailable(RuntimeError):
    """TS 巡检判定核心不可用（fail-closed，不伪造判定、不拉起）。"""

    status_code = 503
    code = "bot_patrol_unavailable"


def patrol_dir() -> Path:
    from src.common.engines import data_dir

    return data_dir() / "patrol"


def _state_path() -> Path:
    return patrol_dir() / "patrol_state.json"


# --------------------------------------------------------------------------- #
# 落盘状态（护栏记忆）
# --------------------------------------------------------------------------- #


def _load_state(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        loaded = load_json_file(path or _state_path())
        return clean_patrol_state(loaded)
    except Exception:  # noqa: BLE001 - 状态不存在/损坏按空处理
        pass
    return {"bots": {}}


def _save_state(state: Dict[str, Any], path: Optional[Path] = None) -> None:
    from src.common.atomic_write import atomic_write_text

    target = path or _state_path()
    atomic_write_text(
        target, json.dumps(state, ensure_ascii=False, indent=1))


class _PatrolStateLock:
    """巡检泵段跨进程串行锁（async 面，获取/释放走工作线程不堵事件循环）。

    状态读→判定→拉起→落盘整段持锁：两进程同时巡检会双拉起同一
    Bot 且后写者覆盖护栏记忆（拉起次数清零）。雷达/RSS 等轮询段
    不在锁内。等待超时抛 TimeoutError 如实失败，不无锁续跑。
    """

    def __init__(self, state_path: Optional[Path] = None):
        self._target = state_path or _state_path()
        self._ctx = None
        import threading

        self._abandoned = threading.Event()

    def _enter_sync(self):
        self._ctx.__enter__()
        if self._abandoned.is_set():
            # Awaiter was cancelled while this thread waited for the
            # lock: release immediately instead of holding the patrol
            # lock with nobody left to exit it.
            self._ctx.__exit__(None, None, None)
            raise RuntimeError("patrol lock enter abandoned")

    async def __aenter__(self):
        from src.common.atomic_write import exclusive_file_lock

        self._ctx = exclusive_file_lock(
            f"{self._target}.lock", timeout=120.0,
            description="Bot 巡检状态")
        try:
            await run_background_blocking(self._enter_sync)
        except asyncio.CancelledError:
            self._abandoned.set()
            raise
        return self

    async def __aexit__(self, *exc):
        try:
            await run_background_blocking(self._ctx.__exit__, *exc)
        except BackgroundBlockingBusy:
            # Releasing must never fail fast and leak the lock; the
            # unlock/close itself is bounded and quick, run it inline.
            self._ctx.__exit__(*exc)
        return False


def patrol_state(path: Optional[Path] = None) -> Dict[str, Any]:
    """读巡检落盘状态（测试/诊断面）。"""
    return _load_state(path)


# --------------------------------------------------------------------------- #
# 判定适配（TS 唯一权威：sidecar/src/bot-patrol.ts）
# --------------------------------------------------------------------------- #


def _core_call(
    method: str,
    params: Dict[str, Any],
    *,
    space_id: Any = None,
    client: Any = None,
) -> Dict[str, Any]:
    from src.dual_engine.bot_patrol import default_client, envelope_space_id
    from src.dual_engine.computer import ComputerContractError

    core = client if client is not None else default_client()
    try:
        outcome = core.call(method, envelope_space_id(space_id), params)
    except ComputerContractError as exc:
        raise BotPatrolUnavailable(
            "bot patrol core unavailable") from exc
    if not isinstance(outcome, dict):
        raise BotPatrolUnavailable("bot patrol core returned no verdict")
    return outcome


def assess_pump(
    pump_status: Dict[str, Any],
    queue_status: Dict[str, Any],
    *,
    estop_active: bool,
    bot_state: Dict[str, Any],
    now: float,
    stall_seconds: float = STALL_SECONDS,
    space_id: Any = None,
    client: Any = None,
) -> Dict[str, Any]:
    """单泵判定（TS 核心）。返回 verdict：

    ``protected``（绝不拉起）/ ``terminal``（正常停机）/ ``ok`` /
    ``stalled``（带 reason）。``bot_state`` 是巡检落盘里该 Bot 的
    观测记录；核心回传的快照/首次无进度时刻由本适配写回
    ``bot_state``（状态真相留 Python），函数本身不落盘。核心
    不可用抛 :class:`BotPatrolUnavailable`，绝不伪造判定。
    """
    if not isinstance(bot_state, dict):
        raise BotPatrolUnavailable("bot patrol state shape")
    outcome = _core_call(
        "assess_pump",
        {
            "pump_status": pump_status if isinstance(pump_status, dict) else {},
            "queue_status": queue_status if isinstance(queue_status, dict) else {},
            "estop_active": judged_flag(estop_active),
            "bot_state": {
                "snapshot": patrol_snapshot(bot_state.get("snapshot")),
                "snapshot_since": patrol_epoch_or_none(
                    bot_state.get("snapshot_since")),
            },
            "now": patrol_now_or_raise(now),
            "stall_seconds": patrol_stall_seconds(
                stall_seconds, STALL_SECONDS),
        },
        space_id=space_id,
        client=client,
    )
    snapshot = patrol_snapshot(outcome.get("snapshot"))
    if snapshot is not None:
        bot_state["snapshot"] = snapshot
        since = patrol_epoch_or_none(outcome.get("snapshot_since"))
        if since is not None:
            bot_state["snapshot_since"] = since
    return {
        "bot_id": patrol_id(outcome.get("bot_id")),
        "verdict": patrol_verdict(outcome.get("verdict"), PUMP_VERDICTS),
        "reason": patrol_reason(outcome.get("reason")),
    }


def assess_goal(goal, *, now, stall_seconds=GOAL_STALL_SECONDS, space_id=None, client=None):
    """单目标盯守判定（TS 唯一权威 goal_watch）：terminal/overdue/stalled/ok。"""
    if type(goal) is not dict:
        raise BotPatrolUnavailable("goal watch shape")
    outcome = _core_call("goal_watch", {
        "state": patrol_reason(goal.get("state") or goal.get("status")),
        "due_at": patrol_epoch_or_none(goal.get("due_at")),
        "last_progress_at": patrol_epoch_or_none(
            goal.get("last_progress_at") or goal.get("updated_at")),
        "created_at": patrol_epoch_or_none(goal.get("created_at")),
        "now": patrol_now_or_raise(now),
        "stall_seconds": patrol_stall_seconds(
            stall_seconds, GOAL_STALL_SECONDS),
    }, space_id=space_id or goal.get("space_id"), client=client)
    return {"goal_id": patrol_id(goal.get("goal_id") or goal.get("id")),
            "verdict": patrol_verdict(outcome.get("verdict"), GOAL_VERDICTS),
            "reason": patrol_reason(outcome.get("reason"))}


def goal_watch_counts(goals=None, *, now=None, stall_seconds=GOAL_STALL_SECONDS, client=None):
    """主动盯守计数面（前端状态行消费）：只回计数，不摊目标名单。

    判定逐目标走 assess_goal（TS goal_watch 唯一权威）；单目标判定
    失败计 error（fail-closed，不伪造 ok）。"""
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    counts = {"total": 0, "overdue": 0, "stalled": 0, "ok": 0,
              "terminal": 0, "error": 0}
    for goal in patrol_goals(goals if goals is not None else _collect_goals()):
        counts["total"] += 1
        try:
            verdict = assess_goal(goal, now=ts, stall_seconds=stall_seconds,
                                  client=client)["verdict"]
        except Exception:  # noqa: BLE001
            verdict = "error"
        counts[verdict if verdict in counts else "error"] += 1
    return counts


def _collect_goals():
    """默认目标面：jarvis_goals.json 单一账本只读收集（不另存真相）。"""
    try:
        from src.common.data_paths import workspace_store_path
        raw = load_json_file(Path(workspace_store_path("jarvis_goals.json")))
    except Exception:
        return []
    return patrol_goals(raw)


def _restart_guard(
    *,
    probation: str,
    bot_state: Dict[str, Any],
    now: float,
    window_seconds: float,
    max_restarts: int,
    probation_max_restarts: int,
    base_backoff_seconds: float,
    space_id: Any = None,
    client: Any = None,
) -> Dict[str, Any]:
    """拉起护栏判定（TS 核心）：窗口上限/试用期从严/退避/升级窗口。

    核心回传窗口内拉起时刻表，由本适配写回 ``bot_state``。
    """
    outcome = _core_call(
        "restart_guard",
        {
            "probation": judged_probation_state(probation),
            "restarts": judged_restart_times(bot_state.get("restarts")),
            "escalated_window": judged_escalated_window(
                bot_state.get("escalated_window")),
            "now": patrol_now_or_raise(now),
            "window_seconds": judged_window_seconds(
                window_seconds, WINDOW_SECONDS),
            "max_restarts": judged_max_restarts(max_restarts, MAX_RESTARTS),
            "probation_max_restarts": judged_max_restarts(
                probation_max_restarts, PROBATION_MAX_RESTARTS),
            "base_backoff_seconds": judged_backoff_seconds(
                base_backoff_seconds, BASE_BACKOFF_SECONDS),
        },
        space_id=space_id,
        client=client,
    )
    if not isinstance(outcome, dict):
        raise BotPatrolUnavailable("bot patrol core returned non-dict guard")
    bot_state["restarts"] = judged_restart_times(
        outcome.get("recent_restarts"))
    return outcome


# --------------------------------------------------------------------------- #
# 审计（best-effort，与 probation 同口径）
# --------------------------------------------------------------------------- #


def _audit(action: str, outcome: str, details: Dict[str, Any]) -> None:
    state_change_audit(action, "bot_patrol", outcome, details,
                       fallback_principal="bot_patrol",
                       log_label="patrol audit failed", logger=logger)


def _notify_best_effort(fn, *args, **kwargs) -> None:
    """Notification failure never blocks a restart or falsifies the
    round report (best-effort boundary in the module contract)."""
    try:
        fn(*args, **kwargs)
    except Exception:  # noqa: BLE001
        logger.warning("patrol notification failed", exc_info=True)


# --------------------------------------------------------------------------- #
# 拉起（默认实现走泵自身的 start/stop；可注入替换）
# --------------------------------------------------------------------------- #


async def _default_restarter(pump: Any) -> None:
    """拉起一个泵：协程还活着（no_progress 卡死）先停再启；已死直接启。

    只恢复自循环本身——执行仍走泵既有 executor/gate（含 probation
    硬闸），巡检不代跑任何一件活。
    """
    task = getattr(pump, "_task", None)
    done = getattr(task, "done", None)
    alive = callable(done) and done() is False
    if alive:
        await pump.stop()
    # stop() 会把非 stopped 状态置 idle；stopped 态拉起前清掉停机标记，
    # 让 run() 以新一轮自循环开始（跟踪目标仍在泵内，不丢账）。
    if getattr(pump, "state", "") == "stopped":
        pump.state = "idle"
        pump.stop_reason = None
    await pump.start()


# --------------------------------------------------------------------------- #
# 巡检主轮
# --------------------------------------------------------------------------- #


async def _call_maybe_async(fn, *args, **kwargs):
    """同步扫描（内含判定 IPC/落盘）走工作线程，async 注入照常 await。

    顺序与旧直调一致：逐个 await，不并发改状态；只是等待期间
    不占网关事件循环（CA 续命者）。
    """
    if asyncio.iscoroutinefunction(fn):
        return await fn(*args, **kwargs)
    return await run_background_blocking(fn, *args, **kwargs)


async def run_patrol_once(
    *,
    pumps: Optional[Dict[str, Any]] = None,
    queue: Any = None,
    estop_fn: Optional[Callable[[], bool]] = None,
    restarter: Optional[Callable[[Any], Any]] = None,
    notifier: Optional[Callable[..., Dict[str, Any]]] = None,
    anomaly_notifier: Optional[Callable[..., Dict[str, Any]]] = None,
    probation_lookup: Optional[Callable[[str], str]] = None,
    now: Optional[float] = None,
    state_path: Optional[Path] = None,
    stall_seconds: float = STALL_SECONDS,
    window_seconds: float = WINDOW_SECONDS,
    max_restarts: int = MAX_RESTARTS,
    probation_max_restarts: int = PROBATION_MAX_RESTARTS,
    base_backoff_seconds: float = BASE_BACKOFF_SECONDS,
    client: Any = None,
    goals: Optional[List[Dict[str, Any]]] = None,
    goal_stall_seconds: float = GOAL_STALL_SECONDS,
    radar_scan: Optional[Callable[..., Any]] = None,
    rss_poll: Optional[Callable[..., Any]] = None,
    external_poll: Optional[Callable[..., Any]] = None,
    contract_poll: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """跑一轮巡检：判定每个泵 → 护栏内拉起 → 审计 + 通报 → 落盘。

    返回本轮报告（每 Bot 一行 verdict/action）。永不因单个 Bot 失败
    抛给调度器。``notifier``/``anomaly_notifier`` 默认走 alert_push
    信源（best-effort）；测试可注入捕获函数。判定核心不可用时该
    Bot 记 error 条目且绝不拉起（fail-closed）。
    """
    ts = poll_now_or_raise(now)  # garbage clock: neutral refusal
    if pumps is None:
        from src.ai.resident_pump import PUMPS

        pumps = PUMPS
    if queue is None:
        from src.gateway.a2a import DISPATCH_QUEUE

        queue = DISPATCH_QUEUE
    if estop_fn is None:
        def estop_fn() -> bool:  # noqa: F811 - 默认读进程级急停 + S3-4 治理总急停
            try:
                from src.automation.estop import get_emergency_stop

                if bool(get_emergency_stop().active):
                    return True
            except Exception:  # noqa: BLE001 - 急停读不到按未触发，但记日志
                logger.warning("patrol: emergency stop unreadable", exc_info=True)
            try:
                # S3-4 GOV 总急停（落盘状态）：触发时巡检同样绝不拉起。
                # GOV 状态文件损坏时其 status() 按 fail-closed 返回已急停。
                from src.ai.governance_control import get_governance_control

                return bool(
                    get_governance_control().status()["emergency_stopped"]
                )
            except Exception:  # noqa: BLE001 - 治理面读不到时以进程级急停为准
                logger.warning("patrol: governance estop unreadable", exc_info=True)
                return False
    if restarter is None:
        restarter = _default_restarter
    if notifier is None:
        from src.tasks.alert_push import emit_patrol_event

        notifier = emit_patrol_event
    if anomaly_notifier is None:
        from src.tasks.alert_push import emit_bot_anomaly

        anomaly_notifier = emit_bot_anomaly
    if probation_lookup is None:
        def probation_lookup(bot_id: str) -> str:  # noqa: F811
            try:
                from src.ai.probation import probation_state

                return judged_probation_state(probation_state(bot_id).get("state"))
            except Exception:  # noqa: BLE001 - 查不到按存量 promoted
                return "promoted"

    try:
        queue_status = queue.status() if hasattr(queue, "status") else {}
    except Exception:  # noqa: BLE001
        queue_status = {}
    try:
        estop_active = judged_flag(estop_fn()) \
            if callable(estop_fn) else True
    except Exception:  # noqa: BLE001 - 急停读不到 fail-closed 不盲拉
        logger.warning("patrol: estop unreadable, fail closed",
                       exc_info=True)
        estop_active = True

    async with _PatrolStateLock(state_path):
        state = _load_state(state_path)
        bots_state: Dict[str, Any] = state.setdefault("bots", {})
        report: List[Dict[str, Any]] = []

        for bot_id, pump in judged_pump_items(pumps):
            entry: Dict[str, Any] = {"bot_id": bot_id}
            try:
                status = pump.status()
                bot_state = bots_state.setdefault(patrol_id(bot_id), {})
                space_id = getattr(pump, "space_id", None)
                verdict = await run_background_blocking(
                    assess_pump,
                    status,
                    queue_status,
                    estop_active=estop_active,
                    bot_state=bot_state,
                    now=ts,
                    stall_seconds=stall_seconds,
                    space_id=space_id,
                    client=client,
                )
                entry.update(verdict)

                # Bot 异常信源：泵的 stuck 上报（全路失败）逐条汇入通报。
                # event_id 由内容派生，alert_push 台账去重，重复观测不重发。
                for note in judged_tried_reports(
                        getattr(pump, "tried_reports", [])):
                    item_id = note["item_id"]
                    tried = note["tried"]
                    digest = hashlib.sha256(
                        json.dumps(tried, sort_keys=True, default=str).encode("utf-8")
                    ).hexdigest()[:12]
                    _notify_best_effort(
                        anomaly_notifier,
                        str(bot_id),
                        f"stuck:{bot_id}:{item_id}:{digest}",
                        "一件活换了几种办法都没做成，已停下等你看一眼。",
                        account=patrol_id(getattr(pump, "owner_account_id", None)) or None,
                    )

                if verdict["verdict"] != "stalled":
                    entry["action"] = "none"
                    report.append(entry)
                    continue

                # ── 护栏判定（TS 核心） ──
                probation = probation_lookup(patrol_id(bot_id))
                guard = await run_background_blocking(
                    _restart_guard,
                    probation=probation,
                    bot_state=bot_state,
                    now=ts,
                    window_seconds=window_seconds,
                    max_restarts=max_restarts,
                    probation_max_restarts=probation_max_restarts,
                    base_backoff_seconds=base_backoff_seconds,
                    space_id=space_id,
                    client=client,
                )
                recent = judged_restart_times(bot_state.get("restarts"))
                if guard.get("action") == "escalated":
                    entry["action"] = "escalated"
                    if judged_flag(guard.get("escalate_notify")):
                        window_bucket = judged_escalated_window(guard.get("window_bucket"))
                        bot_state["escalated_window"] = window_bucket
                        _notify_best_effort(
                            notifier,
                            f"escalation:{bot_id}:{window_bucket}",
                            f"Bot 反复停摆：{bot_id}",
                            f"{bot_id} 这一小时里已经自动拉起 {len(recent)} 次还是停摆，"
                            "巡检不再自动拉起，需要你看一眼。",
                            account=patrol_id(getattr(pump, "owner_account_id", None)) or None,
                        )
                        _audit(
                            "patrol.restart_escalated",
                            "escalated",
                            {"bot_id": bot_id, "restarts_in_window": len(recent),
                             "stall_reason": verdict["reason"]},
                        )
                    report.append(entry)
                    continue
                if guard.get("action") == "backoff_wait":
                    entry["action"] = "backoff_wait"
                    entry["backoff_seconds"] = judged_backoff_seconds(guard.get("backoff_seconds"), BASE_BACKOFF_SECONDS)
                    report.append(entry)
                    continue
                if guard.get("action") != "restart":
                    raise BotPatrolUnavailable(
                        "bot patrol core returned unknown guard action")

                # ── 拉起 ──
                out = restarter(pump)
                if asyncio.iscoroutine(out):
                    await out
                recent.append(ts)
                bot_state["restarts"] = recent
                bot_state["snapshot_since"] = ts  # 拉起后重新计无进度时长
                entry["action"] = "restarted"
                entry["restarts_in_window"] = len(recent)
                _audit(
                    "patrol.restart",
                    "success",
                    {"bot_id": bot_id, "stall_reason": verdict["reason"],
                     "restarts_in_window": len(recent), "probation": judged_probation_state(probation)},
                )
                _notify_best_effort(
                    notifier,
                    f"restart:{bot_id}:{int(ts)}",
                    f"Bot 已自动拉起：{bot_id}",
                    f"{bot_id} 刚才停摆了（{verdict['reason']}），巡检已自动拉起，"
                    "它会接着干手头的活。",
                    account=patrol_id(getattr(pump, "owner_account_id", None)) or None,
                )
            except Exception as exc:  # noqa: BLE001 - 单 Bot 失败不拖垮整轮
                logger.warning("patrol failed for bot %s", bot_id, exc_info=True)
                entry["verdict"] = "error"
                entry["action"] = "none"
                entry["error"] = type(exc).__name__
            report.append(entry)
        try:
            _save_state(state, state_path)
        except Exception:  # noqa: BLE001 - 落盘失败只记日志
            logger.warning("patrol state save failed", exc_info=True)

    # ── 目标盯守（V3 主动）：同巡检链一轮，判定 TS 唯一权威 ──
    goal_report: List[Dict[str, Any]] = []
    for goal in patrol_goals(goals if goals is not None else _collect_goals()):
        entry = {"goal_id": patrol_id(goal.get("goal_id") or goal.get("id"))}
        try:
            verdict = await run_background_blocking(
                assess_goal, goal, now=ts,
                stall_seconds=goal_stall_seconds, client=client)
            entry.update(verdict)
            if verdict["verdict"] in ("overdue", "stalled"):
                entry["action"] = "notified"
                _notify_best_effort(
                    notifier,
                    f"goal-watch:{entry['goal_id']}:{verdict['verdict']}",
                    f"目标需要你看一眼：{entry['goal_id']}",
                    f"目标 {entry['goal_id']} 已{'到期未完成' if verdict['verdict'] == 'overdue' else '长时间无进展'}，巡检已提醒，未代跑、未绕审批。",
                    account=patrol_id(goal.get("owner_account_id") or goal.get("owner")) or None,
                )
                _audit("patrol.goal_watch", verdict["verdict"], {"goal_id": entry["goal_id"], "reason": verdict["reason"]})
            else:
                entry["action"] = "none"
        except Exception as exc:  # fail-closed: no fabricated verdict
            entry.update({"verdict": "error", "action": "none", "error": type(exc).__name__})
        goal_report.append(entry)

    # ── 机会与风险雷达（V3-V10前五项之三）：同巡检链一轮 ──
    # 判定唯一权威在 opportunity_radar（numpy 异常/趋势、watchfiles
    # 文件事件、goal_watch verdict 转发现）；先备方案再提醒，
    # 不代执行、不绕审批。best-effort：雷达失败只记计数不拖垮巡检。
    radar_report: Dict[str, Any] = {"fresh": 0, "opportunities": 0,
                                    "risks": 0, "watches": 0, "errors": 0}
    try:
        if radar_scan is None:
            from src.ai.opportunity_radar import scan_once as radar_scan
        radar_out = await _call_maybe_async(
            radar_scan, goal_report=goal_report)
        cleaned = clean_poll_report(radar_out, radar_report)
        if cleaned is None:
            raise TypeError("poll report shape")
        radar_report.update(cleaned)
    except Exception:  # noqa: BLE001 - 雷达失败不拖垮巡检
        logger.warning("opportunity radar scan failed", exc_info=True)
        radar_report["errors"] += 1

    # ── RSS/Atom 订阅监测（能力差距分片B）：同巡检链一轮 ──
    # 解析唯一权威 feedparser、账本/去重/Space 隔离在 rss_monitor；
    # 只拉到期源、新条目经既有通知面呈现，不代执行、不绕审批。
    # best-effort：拉取失败只记计数不拖垮巡检。
    rss_report: Dict[str, Any] = {"polled": 0, "new_entries": 0,
                                  "errors": 0}
    try:
        if rss_poll is None:
            from src.ai.rss_monitor import poll_due as rss_poll
        rss_out = await _call_maybe_async(rss_poll, now=now)
        cleaned = clean_poll_report(rss_out, rss_report)
        if cleaned is None:
            raise TypeError("poll report shape")
        rss_report.update(cleaned)
    except Exception:  # noqa: BLE001 - RSS 拉取失败不拖垮巡检
        logger.warning("rss monitor poll failed", exc_info=True)
        rss_report["errors"] += 1

    # ── 通用外部请求跟进（能力扩展第二轮分片C）：同巡检链一轮 ──
    # 到期跟进经既有 alert_push 通知面呈现，同周期只提醒一次；
    # 只提醒不代执行、不外发。best-effort 不拖垮巡检。
    ext_report: Dict[str, Any] = {"due": 0, "notified": 0,
                                  "errors": 0}
    try:
        if external_poll is None:
            from src.ai.external_requests import (
                poll_followups as external_poll)
        ext_out = await _call_maybe_async(external_poll, now=now)
        cleaned = clean_poll_report(ext_out, ext_report)
        if cleaned is None:
            raise TypeError("poll report shape")
        ext_report.update(cleaned)
    except Exception:  # noqa: BLE001 - 跟进提醒失败不拖垮巡检
        logger.warning("external request followup poll failed",
                       exc_info=True)
        ext_report["errors"] += 1

    # ── 合同到期提醒（经营组候选 2026-12-21）：同巡检链一轮 ──
    # 到期窗口内合同经既有 alert_push 呈现，同到期日只提醒一次；
    # 只提醒不自动续约、不外发。best-effort 不拖垮巡检。
    contract_report: Dict[str, Any] = {"due": 0, "notified": 0,
                                       "errors": 0}
    try:
        if contract_poll is None:
            from src.ai.contract_expiry import (
                poll_expiries as contract_poll)
        ctr_out = await _call_maybe_async(contract_poll)
        cleaned = clean_poll_report(ctr_out, contract_report)
        if cleaned is None:
            raise TypeError("poll report shape")
        contract_report.update(cleaned)
    except Exception:  # noqa: BLE001 - 到期提醒失败不拖垮巡检
        logger.warning("contract expiry poll failed", exc_info=True)
        contract_report["errors"] += 1

    return {
        "at": ts,
        "estop_active": estop_active,
        "bots": report,
        "restarted": sum(1 for r in report if r.get("action") == "restarted"),
        "escalated": sum(1 for r in report if r.get("action") == "escalated"),
        "goals": goal_report,
        "goals_flagged": sum(1 for r in goal_report if r.get("action") == "notified"),
        "radar": radar_report,
        "rss": rss_report,
        "external_requests": ext_report,
        "contract_expiry": contract_report,
    }


__all__ = [
    "BASE_BACKOFF_SECONDS",
    "MAX_RESTARTS",
    "PROBATION_MAX_RESTARTS",
    "STALL_SECONDS",
    "WINDOW_SECONDS",
    "BotPatrolUnavailable",
    "assess_goal",
    "goal_watch_counts",
    "assess_pump",
    "patrol_state",
    "run_patrol_once",
]
