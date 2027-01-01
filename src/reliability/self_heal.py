"""故障自愈看护（capability v2 第17项续深化）：统一健康探针 + 有界自动拉起。

唯一权威：网关 / 员工运行时（双引擎 sidecar）/ worker / scheduler /
连接器五类对象的健康聚合与自愈动作只走本模块，不另建第二看护。

诚实边界（硬性）：
* 网关自身死亡时本模块随之死亡，拉起靠外层 supervisord / 安装器；
  本面只如实标注，绝不假装网关能自拉。
* sidecar 崩溃自动恢复已有 supervisor 内建 backoff；本看护只在
  supervisor 判 failed（预算耗尽）且非急停时做有界再拉起
  （窗口内上限 + 退避），急停期间永不自动拉起。
* worker / scheduler 由 process_supervisor + supervisord 拉起，
  本面读其状态文件如实呈现，不重复拉起（避免双权威）。
* 连接器只报计数（已连接/未连接/异常），不摊服务名与凭证；
  异常连接不自动重连（重连涉授权，须 Hughes 在连接中心操作），
  换路走既有 circuit_breaker / 成本路由，不在本面另造。
* 事故记录入 ops 单账本（OpsStateStore），不另建账本。
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from ..common.restart_value import (
    judged_flag, judged_restart_count, judged_state_label,
    restart_outcome_ok,
)
from ..common.reliability_value import (
    auto_states, clock_or_none, components_slice, counts_or_none,
    detail_text, estop_active as _estop_judged, identity_or,
    pid_or_none, restart_window_hist, state_or_unknown,
)

MAX_AUTO_RESTARTS = 3
RESTART_WINDOW_S = 600.0
BACKOFF_BASE_S = 5.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Component:
    id: str
    label: str
    probe: Callable[[], Dict[str, Any]]
    restart: Optional[Callable[[], Dict[str, Any]]] = None
    auto_restart_states: tuple = ("down",)


def _bounded_timeout(value: Any, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        return default
    return min(max(value, 0.01), 600.0)


@dataclass
class SelfHealWatchdog:
    components: List[Component] = field(default_factory=list)
    estop_active: Callable[[], bool] = lambda: False
    record: Optional[Callable[[Dict[str, Any]], Any]] = None
    clock: Callable[[], float] = time.monotonic
    # Every external callable is bounded (v25): a hung probe/restart/
    # record/estop must not stall the whole round or later components.
    probe_timeout_s: float = 10.0
    restart_timeout_s: float = 60.0
    record_timeout_s: float = 5.0
    _restarts: Dict[str, List[float]] = field(default_factory=dict)
    _last: Dict[str, Any] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _in_flight: Dict[str, threading.Thread] = field(default_factory=dict)

    def _call_bounded(self, key: str, fn: Callable[[], Any],
                      timeout: float):
        """Run ``fn`` in a daemon thread with a hard wait bound.

        Returns (status, value): status is ok/error/timeout/in_flight.
        A still-running earlier call for the same key is never duplicated
        (hung probes/restarts cannot pile up threads or double-restart);
        its eventual result is discarded, the round reports honestly.
        """
        prior = self._in_flight.get(key)
        if prior is not None and prior.is_alive():
            return "in_flight", None
        box: Dict[str, Any] = {}

        def _run() -> None:
            try:
                box["value"] = fn()
            except BaseException as exc:  # noqa: BLE001 reported to caller
                box["error"] = exc

        thread = threading.Thread(target=_run, daemon=True,
                                  name=f"self-heal-{key}"[:64])
        self._in_flight[key] = thread
        thread.start()
        thread.join(timeout)
        if thread.is_alive():
            return "timeout", None
        self._in_flight.pop(key, None)
        if "error" in box:
            return "error", box["error"]
        return "ok", box.get("value")

    def _budget_ok(self, cid: str, now: float) -> bool:
        hist = restart_window_hist(
            self._restarts.get(cid, []), now, RESTART_WINDOW_S)
        self._restarts[cid] = hist
        if len(hist) >= MAX_AUTO_RESTARTS:
            return False
        if hist and now - max(hist) < BACKOFF_BASE_S * (2 ** (len(hist) - 1)):
            return False
        return True

    def _clock_now(self):
        try:
            return clock_or_none(self.clock()) \
                if callable(self.clock) else None
        except Exception:  # noqa: BLE001
            return None

    def check_once(self) -> Dict[str, Any]:
        """探一轮：探针 -> 必要时有界自动拉起 -> 复探 -> 事故入账。"""
        with self._lock:
            results: List[Dict[str, Any]] = []
            incidents: List[Dict[str, Any]] = []
            seen_ids = set()
            for comp in components_slice(self.components):
                if not isinstance(comp, Component) \
                        or not callable(comp.probe):
                    continue
                cid = identity_or(comp.id, "")
                if not cid or cid in seen_ids:
                    continue  # one identity, one restart budget
                seen_ids.add(cid)
                status, raw = self._call_bounded(
                    f"probe:{cid}", comp.probe,
                    _bounded_timeout(self.probe_timeout_s, 10.0))
                if status == "ok":
                    snap = dict(raw) if isinstance(raw, dict) else {}
                elif status == "error" and isinstance(raw, Exception):
                    snap = {"state": "unknown",
                            "detail": f"探针失败：{type(raw).__name__}"}
                elif status == "error":  # BaseException: never swallow
                    raise raw
                else:  # timeout / in_flight: hung probe, round continues
                    snap = {"state": "unknown",
                            "detail": "探针超时（仍在途，未重复探）"}
                snap["state"] = state_or_unknown(snap.get("state"))
                action = "none"
                if (snap["state"] in auto_states(comp.auto_restart_states)
                        and callable(comp.restart)):
                    if callable(self.estop_active):
                        e_status, e_value = self._call_bounded(
                            "estop", self.estop_active,
                            _bounded_timeout(self.probe_timeout_s, 10.0))
                        if e_status == "error" \
                                and not isinstance(e_value, Exception):
                            raise e_value
                        # 急停读不到/超时不盲拉 (fail-closed)
                        stopped = _estop_judged(e_value) \
                            if e_status == "ok" else True
                    else:
                        stopped = True
                    now = self._clock_now()
                    restart_thread = self._in_flight.get(f"restart:{cid}")
                    if stopped:
                        action = "blocked_estop"
                    elif restart_thread is not None \
                            and restart_thread.is_alive():
                        action = "restart_in_flight"  # never double-restart
                    elif now is None or not self._budget_ok(cid, now):
                        action = "budget_exhausted"
                    else:
                        self._restarts.setdefault(cid, []).append(now)
                        r_status, outcome = self._call_bounded(
                            f"restart:{cid}", comp.restart,
                            _bounded_timeout(self.restart_timeout_s, 60.0))
                        if r_status == "ok" and restart_outcome_ok(outcome):
                            action = "restarted"
                        elif r_status == "error" \
                                and not isinstance(outcome, Exception):
                            raise outcome
                        else:
                            action = "restart_failed"
                            snap["restart_error"] = (
                                "RestartTimeout" if r_status != "ok"
                                else "BadRestartOutcome") \
                                if r_status != "error" \
                                else type(outcome).__name__
                        restart_error = snap.get("restart_error")
                        p_status, raw_after = self._call_bounded(
                            f"probe:{cid}", comp.probe,
                            _bounded_timeout(self.probe_timeout_s, 10.0))
                        if p_status == "ok" \
                                and isinstance(raw_after, dict):
                            snap = {**snap, **raw_after}
                            if restart_error:
                                snap["restart_error"] = restart_error
                            snap["state"] = state_or_unknown(
                                snap.get("state"))
                entry = {"id": cid,
                         "label": identity_or(comp.label, cid),
                         "state": snap["state"],
                         "detail": detail_text(snap.get("detail")),
                         "action": action,
                         "auto_restarts_in_window": len(
                             restart_window_hist(
                                 self._restarts.get(cid, []),
                                 self._clock_now() or 0.0,
                                 RESTART_WINDOW_S))}
                if isinstance(snap.get("restart_error"), str) \
                        and snap["restart_error"]:
                    entry["restart_error"] = snap["restart_error"][:64]
                pid = pid_or_none(snap.get("pid"))
                if pid is not None:
                    entry["pid"] = pid
                counts = counts_or_none(snap.get("counts"))
                if counts is not None:
                    entry["counts"] = counts
                results.append(entry)
                if snap["state"] in ("down", "degraded") or action != "none":
                    incidents.append(dict(entry))
            states = [r["state"] for r in results]
            overall = ("down" if "down" in states else
                       "degraded" if any(s in ("degraded", "unknown")
                                         for s in states) else "ok")
            report = {"checked_at": _now(), "overall": overall,
                      "components": results, "incidents": incidents}
            self._last = report
            if incidents and callable(self.record):
                payload = {"at": report["checked_at"],
                           "overall": overall,
                           "incidents": incidents}
                # 入账失败/挂死不拖垮看护
                rec_status, rec_value = self._call_bounded(
                    "record", lambda: self.record(payload),
                    _bounded_timeout(self.record_timeout_s, 5.0))
                if rec_status == "error" \
                        and not isinstance(rec_value, Exception):
                    raise rec_value
            return report

    def last_report(self) -> Dict[str, Any]:
        return dict(self._last)


# ─── 默认组件（生产接线） ──────────────────────────────────────────

def _probe_gateway() -> Dict[str, Any]:
    return {"state": "ok",
            "detail": "网关进程存活（本端点响应即证据）；网关自身死亡"
                      "由外层 supervisord/安装器拉起。"}


def _probe_sidecar() -> Dict[str, Any]:
    from src.dual_engine.computer import default_sidecar_status
    st = default_sidecar_status()
    if not isinstance(st, dict):
        st = {}
    state = judged_state_label(st.get("state"))
    mapped = {"running": "ok", "not_started": "ok",
              "starting": "degraded", "restarting": "degraded",
              "stopping": "degraded", "stopped": "down",
              "failed": "down"}.get(state, "unknown")
    detail = f"双引擎状态 {state}"
    if judged_flag(st.get("emergency_stopped")) \
            or judged_flag(st.get("global_emergency_stop")):
        detail += "（急停锁定，自动拉起已围栏）"
        if mapped == "down":
            mapped = "degraded"  # 急停是人为状态，不是故障
    return {"state": mapped, "detail": detail, "pid": st.get("pid")}


def _restart_sidecar() -> Dict[str, Any]:
    from src.dual_engine.computer import restart_default_sidecar
    return restart_default_sidecar()


def _probe_supervised(name: str, label: str) -> Dict[str, Any]:
    from src.workers.process_supervisor import default_state_dir, read_status
    st = read_status(default_state_dir(), name)
    if not st:
        return {"state": "ok",
                "detail": f"{label} 未由内层监管启动（单机形态可为"
                "网关内嵌运行）；无状态文件不冒充故障。"}
    if not isinstance(st, dict):
        st = {}
    state = judged_state_label(st.get("state"))
    mapped = {"running": "ok", "restarting": "degraded",
              "dead_letter": "down", "stopped": "down"}.get(state, "unknown")
    reason = detail_text(st.get("last_exit_reason"))
    return {"state": mapped,
            "detail": f"{label} 监管状态 {state}，累计重启 "
            f"{judged_restart_count(st.get('restart_count'))} 次"
            + (f"，最近原因 {reason}" if reason else ""),
            "pid": st.get("pid")}


def _probe_connectors() -> Dict[str, Any]:
    # 内部聚合改读账号面（旧单条目聚合已随 16 路由删除）：
    # 只数 connect-apps 账号状态，不读旧条目投影。
    from src.gateway.connect_apps import get_center
    from src.integrations.connect_apps import ConnectAppsService
    rows = ConnectAppsService(get_center()).list_accounts(is_root=True)
    counts: Dict[str, int] = {}
    for r in rows:
        s = str(r.get("status") or "unknown")
        counts[s] = counts.get(s, 0) + 1
    bad = sum(v for k, v in counts.items()
              if k in ("error", "revoked", "expired", "invalid",
                       "degraded"))
    return {"state": "degraded" if bad else "ok",
            "detail": f"连接账号共 {len(rows)} 项，异常 {bad} 项"
            "（异常不自动重连，授权须在连接应用中心操作）",
            "counts": counts}


def default_watchdog() -> SelfHealWatchdog:
    from src.ai.ops_console import OpsStateStore
    from src.automation.estop import get_emergency_stop
    store = OpsStateStore()
    return SelfHealWatchdog(
        components=[
            Component("gateway", "网关", _probe_gateway),
            Component("sidecar", "员工运行时（双引擎）", _probe_sidecar,
                      restart=_restart_sidecar),
            Component("worker", "后台员工进程",
                      lambda: _probe_supervised("jarvis-worker", "后台员工进程")),
            Component("scheduler", "排程进程",
                      lambda: _probe_supervised("jarvis-scheduler", "排程进程")),
            Component("connectors", "连接器", _probe_connectors),
        ],
        estop_active=lambda: bool(get_emergency_stop().active),
        record=store.record_self_heal,
    )


_watchdog: Optional[SelfHealWatchdog] = None
_watchdog_lock = threading.Lock()


def get_watchdog() -> SelfHealWatchdog:
    global _watchdog
    with _watchdog_lock:
        if _watchdog is None:
            _watchdog = default_watchdog()
        return _watchdog
