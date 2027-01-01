"""工作流的定时 / 事件触发与审批超时扫描。

触发方式是"最小可信"实现，不引入调度框架：
- ``interval``：每 N 秒一次（``next_due_at`` 由 store 维护）
- ``daily``：每天固定 ``HH:MM``（按本机时区）
- ``event``：订阅现有事件总线，事件名与触发器配置一致时启动一次运行

扫描线程默认 5 秒一拍；设置了 ``JARVIS_WORKFLOW_SCHEDULER=0`` 时只保留手动
``tick()``（测试与"我不想让它自己跑"的场景都用这个开关）。
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Dict, List, Optional

from .engine import WorkflowRuntime, get_workflow_runtime
from .store import WorkflowStore, get_workflow_store
from src.common.env_parse import env_flag
from src.common.scheduler_value import (
    MAX_SUBSCRIPTIONS, enabled_flag, expired_run_ids, filter_matches,
    judged_payload_dict, label_or_empty, tick_interval, trigger_rows)
from src.common.worker_value import clean_flag

logger = logging.getLogger(__name__)


def _trigger_space_id(config: Any) -> str:
    """触发器 config.bot_id -> 员工 Space（服务端盖章，同 gateway 口径）。

    无确证员工/员工无 Space 返回 ""：run 如实登记 no_space
    走非 durable，不伪造 Space。
    """
    if type(config) is not dict:
        return ""
    raw = label_or_empty(dict.get(config, "bot_id"))
    if not raw:
        return ""
    try:
        from src.avatar_state_adapters import resolve_bot_space_id, resolve_known_bot_id

        resolved = resolve_known_bot_id(raw)
        return resolve_bot_space_id(resolved) if resolved else ""
    except Exception:  # noqa: BLE001 - Space 解析失败不拖垮触发
        return ""


def _trigger_avatar_inputs(config: Any) -> dict[str, Any]:
    """触发器 config.bot_id -> run inputs 归属（吉祥物 awaiting 路）。

    只认确证存在的员工；config 没写/写错都不归属、不猜。
    """
    if type(config) is not dict:
        return {}
    raw = label_or_empty(dict.get(config, "bot_id"))
    if not raw:
        return {}
    try:
        from src.avatar_state_adapters import resolve_known_bot_id

        resolved = resolve_known_bot_id(raw)
    except Exception:  # noqa: BLE001 - 归属解析失败不拖垮触发
        return {}
    return {"bot_id": resolved} if resolved else {}


SCHEDULER_ENV_VAR = "JARVIS_WORKFLOW_SCHEDULER"
DEFAULT_INTERVAL_SECONDS = 5.0


class WorkflowScheduler:
    def __init__(
        self,
        store: Optional[WorkflowStore] = None,
        runtime: Optional[WorkflowRuntime] = None,
        *,
        interval_seconds: float = DEFAULT_INTERVAL_SECONDS,
        autostart: bool = True,
    ) -> None:
        self.store = store or get_workflow_store()
        self.runtime = runtime or get_workflow_runtime()
        self.interval_seconds = tick_interval(
            interval_seconds, DEFAULT_INTERVAL_SECONDS)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._subscribed: set[str] = set()
        self._lifecycle_lock = threading.Lock()
        self._stopping = False
        self._subscribe_lock = threading.Lock()
        self._tick_lock = threading.Lock()
        if clean_flag(autostart) and env_flag(SCHEDULER_ENV_VAR, True):
            self.start()

    # ── 生命周期 ────────────────────────────────────────────

    def start(self) -> None:
        # Single-instance lifecycle: a tick can outlive stop()'s join
        # timeout.  Clearing a shared stop event then revived the old
        # loop alongside the new one (probe: two scheduler threads
        # ticking).  Each generation owns its stop event, and start
        # refuses loudly while the previous generation is stopping.
        lock = self.__dict__.get("_lifecycle_lock")
        if type(lock) is not type(threading.Lock()):
            lock = threading.Lock()
            self._lifecycle_lock = lock
        with lock:
            thread = self.__dict__.get("_thread")
            if type(thread) is threading.Thread and thread.is_alive():
                if self.__dict__.get("_stopping"):
                    raise RuntimeError(
                        "workflow scheduler is still stopping; "
                        "retry after the previous loop exits")
                return
            stop = threading.Event()
            self._stop = stop
            self._stopping = False
            thread = threading.Thread(
                target=self._loop, args=(stop,),
                name="workflow-scheduler", daemon=True,
            )
            self._thread = thread
            try:
                thread.start()
            except BaseException:
                self._thread = None
                stop.set()
                raise

    def stop(self) -> None:
        lock = self.__dict__.get("_lifecycle_lock")
        if type(lock) is not type(threading.Lock()):
            lock = threading.Lock()
            self._lifecycle_lock = lock
        with lock:
            stop = self.__dict__.get("_stop")
            if type(stop) is threading.Event:
                stop.set()
            thread = self.__dict__.get("_thread")
            if type(thread) is threading.Thread and thread.is_alive():
                self._stopping = True
            else:
                self._thread = None
                self._stopping = False
                return
        if thread is threading.current_thread():
            return
        thread.join(timeout=2.0)
        with lock:
            if not thread.is_alive() and self.__dict__.get("_thread") is thread:
                self._thread = None
                self._stopping = False
            # Still alive: retain the handle marked stopping so start()
            # cannot spawn a second loop beside it.

    def _loop(self, stop: threading.Event | None = None) -> None:
        if type(stop) is not threading.Event:
            stop = self.__dict__.get("_stop")
            if type(stop) is not threading.Event:
                stop = threading.Event()
        # 首拍稍等，避免和网关启动抢 IO。
        if stop.wait(1.0):
            return
        while not stop.is_set():
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - 调度线程不能死
                logger.exception("workflow scheduler tick failed")
            if stop.wait(self.interval_seconds):
                return

    # ── 单拍 ────────────────────────────────────────────────

    def tick(self) -> Dict[str, Any]:
        with self._tick_lock:
            try:
                expired_runs = expired_run_ids(
                    self.runtime.expire_overdue())
            except Exception:  # noqa: BLE001 - 篡改 runtime 不崩整轮
                logger.warning("workflow expire_overdue failed")
                expired_runs = []
            fired: List[Dict[str, str]] = []
            try:
                triggers = trigger_rows(self.store.due_triggers())
            except Exception:  # noqa: BLE001
                logger.warning("workflow due_triggers failed")
                triggers = []
            for trigger in triggers:
                trigger_key = label_or_empty(
                    dict.get(trigger, "trigger_key"))
                def_id = label_or_empty(dict.get(trigger, "def_id"))
                if not trigger_key or not def_id:
                    continue
                try:
                    record = self.store.get_definition(def_id)
                except Exception:  # noqa: BLE001 - 单条坏不饿死其余
                    logger.warning(
                        "workflow definition lookup failed: %s",
                        trigger_key)
                    continue
                if type(record) is not dict or not enabled_flag(
                        dict.get(record, "enabled")):
                    self._mark_fired(trigger_key, retire=True)
                    continue
                config = judged_payload_dict(
                    dict.get(trigger, "config"))
                try:
                    run = self.runtime.start_run(
                        judged_payload_dict(record),
                        trigger_type=label_or_empty(
                            dict.get(trigger, "trigger_type"))
                        or "interval",
                        trigger_payload={
                            "trigger_key": trigger_key,
                            "config": config,
                        },
                        inputs=_trigger_avatar_inputs(config),
                        submitted_by="system",
                        owner_account_id=label_or_empty(
                            dict.get(record, "owner_account_id")),
                        space_id=_trigger_space_id(config),
                    )
                    run_id = label_or_empty(
                        dict.get(run, "run_id")) \
                        if type(run) is dict else ""
                    if run_id:
                        fired.append({"def_id": def_id, "run_id": run_id})
                except Exception:  # noqa: BLE001 - 单条触发失败不影响其它
                    logger.warning(
                        "workflow trigger failed: %s", trigger_key)
                finally:
                    self._mark_fired(trigger_key)
            self._ensure_event_subscriptions()
            return {"expired_runs": expired_runs, "fired": fired}

    def _mark_fired(self, trigger_key: str, retire: bool = False) -> None:
        try:
            self.store.mark_trigger_fired(trigger_key, retire=retire)
        except Exception:  # noqa: BLE001 - 标记失败不崩整轮
            logger.warning(
                "workflow mark_trigger_fired failed: %s", trigger_key)

    # ── 事件触发 ────────────────────────────────────────────

    def fire_event(self, event_name: str, payload: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
        """按事件名启动所有匹配的流程；返回实际启动的运行。"""
        judged_event = label_or_empty(event_name)
        if not judged_event:
            return []
        judged_payload = judged_payload_dict(payload)
        started: List[Dict[str, str]] = []
        try:
            triggers = trigger_rows(
                self.store.event_triggers(judged_event))
        except Exception:  # noqa: BLE001 - 篡改 store 不崩
            logger.warning("workflow event_triggers failed")
            return []
        for trigger in triggers:
            raw_config = dict.get(trigger, "config")
            if type(raw_config) is not dict:
                continue
            if not self._matches(raw_config, judged_payload):
                continue
            config = judged_payload_dict(raw_config)
            def_id = label_or_empty(dict.get(trigger, "def_id"))
            if not def_id:
                continue
            try:
                record = self.store.get_definition(def_id)
            except Exception:  # noqa: BLE001
                continue
            if type(record) is not dict or not enabled_flag(
                    dict.get(record, "enabled")):
                continue
            try:
                run = self.runtime.start_run(
                    judged_payload_dict(record),
                    trigger_type="event",
                    trigger_payload={"event": judged_event,
                                     "payload": judged_payload},
                    inputs={"event": judged_payload},
                    submitted_by="system",
                    owner_account_id=label_or_empty(
                        dict.get(record, "owner_account_id")),
                    space_id=_trigger_space_id(config),
                )
                run_id = label_or_empty(
                    dict.get(run, "run_id")) \
                    if type(run) is dict else ""
                if run_id:
                    started.append({"def_id": def_id, "run_id": run_id})
            except Exception:  # noqa: BLE001
                logger.warning(
                    "workflow event trigger failed: %s",
                    label_or_empty(dict.get(trigger, "trigger_key")))
        return started

    @staticmethod
    def _matches(config: Dict[str, Any], payload: Dict[str, Any]) -> bool:
        return filter_matches(config, payload)

    def _ensure_event_subscriptions(self) -> None:
        """为出现过的每个事件名注册一次总线订阅（重复触发由查询结果兜底）。"""
        try:
            from src.kernels.event import subscribe_event
        except Exception:  # noqa: BLE001 - 事件内核不可用时事件触发退化
            return
        subscribed = self.__dict__.get("_subscribed")
        if type(subscribed) is not set:
            subscribed = set()
            self._subscribed = subscribed
        with self._subscribe_lock:
            try:
                triggers = trigger_rows(
                    self.store.list_triggers(kind="event"))
            except Exception:  # noqa: BLE001 - 篡改 store 不崩 tick
                logger.warning("workflow list_triggers failed")
                return
            for trigger in triggers:
                if len(subscribed) >= MAX_SUBSCRIPTIONS:
                    break
                config = dict.get(trigger, "config")
                event_name = label_or_empty(
                    dict.get(config, "event")) \
                    if type(config) is dict else ""
                if not event_name or event_name in subscribed:
                    continue
                try:
                    subscribe_event(
                        event_name,
                        lambda event, name=event_name: self._on_bus_event(name, event),
                    )
                except Exception:  # noqa: BLE001
                    continue
                subscribed.add(event_name)

    def _on_bus_event(self, event_name: str, event: Any) -> None:
        judged_event = label_or_empty(event_name)
        if not judged_event:
            return
        try:
            data = getattr(event, "data", None)
        except Exception:  # noqa: BLE001 - property 钩子不崩总线
            return
        if type(data) is dict:
            payload = data
        elif type(data) in (str, int, float, bool) or data is None:
            payload = {"value": data}
        else:
            payload = {}
        try:
            self.fire_event(judged_event, payload)
        except Exception:  # noqa: BLE001
            logger.warning(
                "workflow bus handler failed: %s", judged_event)


_scheduler: Optional[WorkflowScheduler] = None
_scheduler_lock = threading.Lock()


def get_workflow_scheduler() -> WorkflowScheduler:
    global _scheduler
    if _scheduler is None:
        with _scheduler_lock:
            if _scheduler is None:
                _scheduler = WorkflowScheduler()
    return _scheduler


def reset_workflow_scheduler() -> None:
    global _scheduler
    with _scheduler_lock:
        if _scheduler is not None:
            _scheduler.stop()
            thread = _scheduler.__dict__.get("_thread")
            if type(thread) is threading.Thread and thread.is_alive():
                # Previous loop still stopping: dropping the global
                # would let get_...() build a second scheduler beside
                # it.  Retain until it truly exits.
                return
        _scheduler = None
