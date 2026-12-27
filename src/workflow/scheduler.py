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
    MAX_SUBSCRIPTIONS, enabled_flag, filter_matches, label_or_empty,
    tick_interval)
from src.common.worker_value import clean_flag

logger = logging.getLogger(__name__)


def _trigger_space_id(config: Any) -> str:
    """触发器 config.bot_id -> 员工 Space（服务端盖章，同 gateway 口径）。

    无确证员工/员工无 Space 返回 ""：run 如实登记 no_space
    走非 durable，不伪造 Space。
    """
    if not isinstance(config, dict):
        return ""
    raw = label_or_empty(config.get("bot_id"))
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
    if not isinstance(config, dict):
        return {}
    raw = label_or_empty(config.get("bot_id"))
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
        self._subscribe_lock = threading.Lock()
        self._tick_lock = threading.Lock()
        if clean_flag(autostart) and env_flag(SCHEDULER_ENV_VAR, True):
            self.start()

    # ── 生命周期 ────────────────────────────────────────────

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, name="workflow-scheduler", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)

    def _loop(self) -> None:
        # 首拍稍等，避免和网关启动抢 IO。
        if self._stop.wait(1.0):
            return
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - 调度线程不能死
                logger.exception("workflow scheduler tick failed")
            if self._stop.wait(self.interval_seconds):
                return

    # ── 单拍 ────────────────────────────────────────────────

    def tick(self) -> Dict[str, Any]:
        with self._tick_lock:
            expired_runs = self.runtime.expire_overdue()
            fired: List[Dict[str, str]] = []
            triggers = self.store.due_triggers()
            for trigger in triggers if isinstance(triggers, list) else []:
                if not isinstance(trigger, dict):
                    continue
                trigger_key = label_or_empty(trigger.get("trigger_key"))
                def_id = label_or_empty(trigger.get("def_id"))
                if not trigger_key or not def_id:
                    continue
                record = self.store.get_definition(def_id)
                if not isinstance(record, dict) or not enabled_flag(
                        record.get("enabled")):
                    self.store.mark_trigger_fired(trigger_key, retire=True)
                    continue
                config = trigger.get("config")
                config = config if isinstance(config, dict) else {}
                try:
                    run = self.runtime.start_run(
                        record,
                        trigger_type=label_or_empty(
                            trigger.get("trigger_type")) or "interval",
                        trigger_payload={
                            "trigger_key": trigger_key,
                            "config": config,
                        },
                        inputs=_trigger_avatar_inputs(config),
                        submitted_by="system",
                        owner_account_id=label_or_empty(
                            record.get("owner_account_id")),
                        space_id=_trigger_space_id(config),
                    )
                    run_id = label_or_empty(
                        run.get("run_id")) if isinstance(run, dict) else ""
                    if run_id:
                        fired.append({"def_id": def_id, "run_id": run_id})
                except Exception as exc:  # noqa: BLE001 - 单条触发失败不影响其它
                    logger.warning(
                        "workflow trigger failed: %s (%s)", trigger_key,
                        type(exc).__name__)
                finally:
                    self.store.mark_trigger_fired(trigger_key)
            self._ensure_event_subscriptions()
            return {"expired_runs": expired_runs, "fired": fired}

    # ── 事件触发 ────────────────────────────────────────────

    def fire_event(self, event_name: str, payload: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
        """按事件名启动所有匹配的流程；返回实际启动的运行。"""
        judged_event = label_or_empty(event_name)
        if not judged_event:
            return []
        judged_payload = payload if isinstance(payload, dict) else {}
        started: List[Dict[str, str]] = []
        triggers = self.store.event_triggers(judged_event)
        for trigger in triggers if isinstance(triggers, list) else []:
            if not isinstance(trigger, dict):
                continue
            config = trigger.get("config")
            if not isinstance(config, dict):
                continue
            if not self._matches(config, judged_payload):
                continue
            def_id = label_or_empty(trigger.get("def_id"))
            if not def_id:
                continue
            record = self.store.get_definition(def_id)
            if not isinstance(record, dict) or not enabled_flag(
                    record.get("enabled")):
                continue
            try:
                run = self.runtime.start_run(
                    record,
                    trigger_type="event",
                    trigger_payload={"event": judged_event,
                                     "payload": judged_payload},
                    inputs={"event": judged_payload},
                    submitted_by="system",
                    owner_account_id=label_or_empty(
                        record.get("owner_account_id")),
                    space_id=_trigger_space_id(config),
                )
                run_id = label_or_empty(
                    run.get("run_id")) if isinstance(run, dict) else ""
                if run_id:
                    started.append({"def_id": def_id, "run_id": run_id})
            except Exception:  # noqa: BLE001
                logger.exception(
                    "workflow event trigger failed: %s",
                    label_or_empty(trigger.get("trigger_key")))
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
        with self._subscribe_lock:
            triggers = self.store.list_triggers(kind="event")
            for trigger in triggers if isinstance(triggers, list) else []:
                if len(self._subscribed) >= MAX_SUBSCRIPTIONS:
                    break
                if not isinstance(trigger, dict):
                    continue
                config = trigger.get("config")
                event_name = label_or_empty(
                    config.get("event")) if isinstance(config, dict) else ""
                if not event_name or event_name in self._subscribed:
                    continue
                try:
                    subscribe_event(
                        event_name,
                        lambda event, name=event_name: self._on_bus_event(name, event),
                    )
                except Exception:  # noqa: BLE001
                    continue
                self._subscribed.add(event_name)

    def _on_bus_event(self, event_name: str, event: Any) -> None:
        data = getattr(event, "data", None)
        if isinstance(data, dict):
            payload = data
        elif isinstance(data, (str, int, float, bool)) or data is None:
            payload = {"value": data}
        else:
            payload = {}
        try:
            self.fire_event(event_name, payload)
        except Exception:  # noqa: BLE001
            logger.exception("workflow bus handler failed: %s", event_name)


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
        _scheduler = None
