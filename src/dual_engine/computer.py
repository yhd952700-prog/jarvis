"""Python calling contract for the dual-engine computer cores.

Single-authority split (Hughes dual-engine ruling, 2026-12-19):
- Decisions (recovery transitions, lease expiry/fence rules, legal state
  graph, cross-Space refusal) live ONLY in the TypeScript core
  ``sidecar/src/computer-recovery.ts``, ported from Rakazo
  (Apache-2.0, commit 1cf4ae3349e602973d8212eb30edb941a26698b3).
- Python owns persistence and state: it passes snapshots in and stores the
  returned decision. This module deliberately does NOT reimplement the
  transition table or lease rules — a second Python copy would be exactly
  the patch-overlap / dual-truth the ruling forbids.
- If no transport is available the caller must fail closed; there is no
  Python fallback decision path here.

Transport: the default client is backed by the single persistent
sidecar supervisor (src.dual_engine.supervisor, HMAC loopback IPC).
``node_oneshot_transport`` remains an explicit test transport only —
it spawns Node 24 on the erasable-syntax TS file directly (no build
step, no mock) and speaks the same JSON envelope: request
``{method, space_id, params}``, response ``{ok: true, result}`` or
``{ok: false, error: {name, message}}``.
Dates cross the wire as epoch milliseconds; ``None`` is JSON null.
"""

from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import errno
import json
import os
import threading
import subprocess
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from src.common.restart_value import (
    clean_restart_status, judged_cancelled, judged_flag,
    judged_restart_count, judged_state_label,
)
from src.dual_engine.client import SidecarUnavailable as _ClientUnavailable
from src.dual_engine.protocol import ErrorCode as _ErrorCode

LEASE_METHODS = frozenset(
    {
        "lease_acquire",
        "lease_action",
        "lease_renew_decision",
        "lease_release_decision",
        "lease_transition",
        "lease_wake",
        "lease_replace",
        "lease_idle_sweep",
        "lease_live",
        "lease_desktop_gate",
        "lease_damage_recovery",
        "lease_abandoned_claim",
    }
)

#: Pure/system lease ops with no Space of their own (TS enforces the same).
SPACELESS_METHODS = frozenset(
    {"lease_idle_sweep", "lease_damage_recovery", "lease_abandoned_claim"}
)

METHODS = frozenset(
    {
        "damage_recovery",
        "provision_rollback",
        "failed_provision",
        "needs_workspace_restore",
        "failed_replacement_state",
        "assert_transition",
        "lease_check",
        "lease_renew",
        "lease_release",
        "lifecycle_claim",
    }
) | LEASE_METHODS

IDLE_METHODS = frozenset(
    {
        "idle_config",
        "sleep_decision",
        "schedule_sleep",
        "wake_decision",
        "stopped_fields",
        "control_after_pause",
        "parked_control_where",
        "sleep_defer_reason",
        "idle_sweep",
    }
)

Transport = Callable[[dict[str, Any]], dict[str, Any]]


class ComputerContractError(Exception):
    """Base for contract/transport failures. Fail closed on any of these."""


class MissingSpaceError(ComputerContractError):
    """space_id absent or blank — refused before anything is sent."""


class CrossSpaceError(ComputerContractError):
    """Computer/lease belongs to another Space; transfer refused by TS core."""


class IllegalTransitionError(ComputerContractError):
    """State transition outside the legal graph; refused by TS core."""


_sidecar_warmup_lock = threading.Lock()
_sidecar_warming: set = set()


class SidecarUnavailableError(ComputerContractError):
    """Transport failed; caller must not decide locally instead."""


_ERROR_BY_NAME: dict[str, type[ComputerContractError]] = {
    "MissingSpaceError": MissingSpaceError,
    "CrossSpaceError": CrossSpaceError,
    "IllegalTransitionError": IllegalTransitionError,
}


def require_space_id(space_id: object) -> str:
    if not isinstance(space_id, str) or not space_id.strip():
        raise MissingSpaceError("space_id is required")
    return space_id


def build_request(
    method: str,
    space_id: str,
    params: Mapping[str, Any] | None = None,
    methods: frozenset[str] = METHODS,
) -> dict[str, Any]:
    """Structural contract validation only; semantics are the TS core's."""
    if method not in methods:
        raise ComputerContractError(f"unknown computer method: {method}")
    if method in SPACELESS_METHODS:
        return {"method": method, "space_id": "", "params": dict(params or {})}
    return {
        "method": method,
        "space_id": require_space_id(space_id),
        "params": dict(params or {}),
    }


def unwrap_response(response: Mapping[str, Any]) -> Any:
    if response.get("ok") is True:
        return response.get("result")
    error = response.get("error") or {}
    name = str(error.get("name") or "Error")
    message = str(error.get("message") or "computer recovery core refused")
    raise _ERROR_BY_NAME.get(name, ComputerContractError)(message)


def _is_stdin_eagain_response(response: Any) -> bool:
    """True only for the TS entry's transient stdin-read EAGAIN envelope.

    Every one-shot core reads its request with ``readFileSync(0)``. When
    fd 0 is a non-blocking pipe and the request bytes (or EOF) have not
    landed yet -- a scheduling race under parallel CI load -- that read
    raises ``EAGAIN: resource temporarily unavailable, read`` instead of
    blocking, and the entry serialises it as ``{ok: false, error:
    {name: "Error", message: "EAGAIN: ..."}}``. That is a transport
    race, not a judgement: the core never saw the request. Domain
    refusals carry their own error names and never match this shape.
    """
    if not isinstance(response, dict) or response.get("ok") is not False:
        return False
    error = response.get("error") or {}
    return (
        error.get("name") == "Error"
        and str(error.get("message") or "").startswith(
            "EAGAIN: resource temporarily unavailable, read"
        )
    )


def node_oneshot_transport(
    module_path: str | Path, node: str = "node", timeout_s: float = 10.0
) -> Transport:
    """Real one-shot transport: one Node process per call, JSON in/out.

    Suitable for tests and pre-host integration. The persistent sidecar
    host replaces this with pooled IPC; the envelope does not change.

    One-shot cores are pure judgement over the request snapshot (no
    state between calls), so a transient EAGAIN -- spawn refused with
    EAGAIN/EWOULDBLOCK under process pressure, or the core's stdin
    read racing a non-blocking pipe (see ``_is_stdin_eagain_response``)
    -- is retried a bounded number of times with backoff. Every other
    failure (timeout, missing core, non-JSON, domain refusal envelope)
    is returned/raised exactly as before: fail closed, never a local
    decision, and a persistent EAGAIN still fails closed once the
    retry budget is spent.
    """
    path = str(module_path)
    max_attempts = 5

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(request)
        for attempt in range(max_attempts):
            last = attempt == max_attempts - 1
            try:
                proc = subprocess.run(
                    [node, path],
                    input=payload,
                    capture_output=True,
                    text=True, encoding="utf-8", errors="replace",
                    timeout=timeout_s,
                    check=False,
                )
            except OSError as exc:
                if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK) and not last:
                    time.sleep(0.05 * (2**attempt))
                    continue
                raise SidecarUnavailableError(
                    f"computer sidecar unavailable: {exc}") from exc
            except subprocess.TimeoutExpired as exc:
                raise SidecarUnavailableError(
                    f"computer sidecar unavailable: {exc}") from exc
            try:
                response = json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                if "EAGAIN" in proc.stderr and not last:
                    time.sleep(0.05 * (2**attempt))
                    continue
                raise SidecarUnavailableError(
                    f"computer sidecar returned non-JSON (exit {proc.returncode}): "
                    f"{proc.stdout[:200]!r} {proc.stderr[:200]!r}"
                ) from exc
            if _is_stdin_eagain_response(response) and not last:
                time.sleep(0.05 * (2**attempt))
                continue
            return response
        raise AssertionError("unreachable: retry loop always returns or raises")

    return transport


def sidecar_transport(sidecar: Any) -> Transport:
    """Adapt the single sidecar supervisor/client to the envelope.

    Routing (one IPC contract, sidecar/src/protocol.ts): lease_* ops go
    to ``computer.lease``, recovery ops to ``computer.recovery``, the
    spaceless idle sweep to the ``system.idle_sweep`` system op, and
    the spaceless pure lease helpers to ``system.lease_pure``. Denied
    lease verdicts return as results; transport failure raises and the
    caller fails closed — never a local decision."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        method = str(request["method"])
        payload = dict(request.get("params") or {})
        space_id = str(request.get("space_id") or "")
        if method == "lease_idle_sweep":
            outcome = sidecar.call(
                "system.idle_sweep", {"payload": payload})
        elif method in ("lease_damage_recovery", "lease_abandoned_claim"):
            outcome = sidecar.call(
                "system.lease_pure", {"op": method, "payload": payload})
        else:
            if not space_id:
                raise MissingSpaceError("space_id is required")
            ipc = "computer.lease" if method in LEASE_METHODS \
                else "computer.recovery"
            outcome = sidecar.call(
                ipc,
                {"space_id": space_id, "op": method, "payload": payload},
                space_id=space_id,
            )
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def default_ts_core_path() -> Path:
    """Locate sidecar/src/computer-recovery.ts (env override for packaging).

    Only the explicit one-shot test transport uses this; the default
    client is supervisor-backed (see default_client)."""
    override = (os.environ.get("JARVIS_DUAL_ENGINE_TS_CORE") or "").strip()
    if override:
        return Path(override)
    return (
        Path(__file__).resolve().parents[2]
        / "sidecar"
        / "src"
        / "computer-recovery.ts"
    )


_default_supervisor: Any = None
_default_client: "ComputerRecoveryClient | None" = None
# Guards creation/reset of the process-wide defaults: parallel first
# callers must share the ONE supervisor, never race-create two and
# orphan the loser outside supervision/health.
_default_lock = threading.RLock()
# Supervisors with a reset in flight: reset keeps the old
# supervisor as the default truth until its stop completes (a
# survivor must stay visible), so identity alone no longer
# proves "not being reset" — ensure/restart/facade checks also
# refuse a supervisor in this set instead of succeeding on one
# that is about to be stopped and forgotten.
_resetting_supervisors: set[int] = set()
_default_owner_pid: int | None = None


def _reset_defaults_after_fork() -> None:
    """Fork child: forget the parent's supervisor/client/lock.

    The inherited supervisor owns pipes/sockets to the parent's
    sidecar child; two forked children sharing it interleave IPC
    and every judgement times out fail-closed (approval consume
    race: both children approval_expired). Never stop() it here:
    it is the parent's sidecar, not ours. The child lazily
    creates its own supervisor on first use."""
    global _default_supervisor, _default_client, _default_lock
    global _resetting_supervisors, _default_owner_pid
    _default_supervisor = None
    _default_client = None
    _default_lock = threading.RLock()
    _resetting_supervisors = set()
    _default_owner_pid = None


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_defaults_after_fork)


def default_supervisor() -> Any:
    """Process-wide single sidecar supervisor (lazy: not started until
    first call, so importing/constructing registries spawns nothing)."""
    global _default_supervisor, _default_owner_pid
    if (_default_supervisor is not None
            and _default_owner_pid != os.getpid()):
        # Belt-and-braces beside register_at_fork (e.g. fork via
        # a path that skipped at-fork hooks): inherited defaults
        # belong to the parent process.
        _reset_defaults_after_fork()
    with _default_lock:
        if _default_supervisor is None:
            from src.dual_engine.supervisor import SidecarSupervisor

            # The default supervisor obeys the process-wide
            # emergency stop inside its own call fence: if
            # latching it at trigger time fails, in-flight and
            # later default-path verdicts still fail closed
            # instead of being delivered under the stop.
            _default_supervisor = SidecarSupervisor(
                global_estop_check=_global_estop_active)
            _default_owner_pid = os.getpid()
        return _default_supervisor


def _global_estop_active() -> bool:
    """The process-wide emergency stop (automation singleton)."""
    from src.automation.estop import get_emergency_stop

    return bool(get_emergency_stop().active)


def _raise_if_global_estop() -> None:
    # While the global emergency stop is active the sidecar must
    # not come up at all — not via lazy first start, not via the
    # manual restart button clearing the latch. Clearing the
    # emergency stop first, then explicit restart, is the one
    # recovery order; anything else resumes budget/lease/routine
    # decisions under an active emergency stop.
    if _global_estop_active():
        raise SidecarUnavailableError(
            "sidecar_emergency_stopped: global emergency stop "
            "active; 先解除急停，再重启双引擎")


def _raise_if_global_estop_after_start(supervisor: Any) -> None:
    """Post-start emergency-stop fence (first-start window).

    A caller can pass the pre-start global check, then the stop
    triggers while the supervisor is still STOPPED/never-started
    (so emergency_stop_default_sidecar correctly does not latch a
    never-started sidecar), and the first start then completes
    RUNNING unlatched under the active stop. Refusing the caller
    is not enough: the process must be latched stopped here, or
    it stays alive with needs_manual_restart=False and silently
    serves again once the stop clears. Latch-then-raise is the
    same state a started sidecar lands in when the stop triggers
    normally; clear-then-manual-restart recovers."""
    if _global_estop_active():
        # A queued latch can stand down (68B) when a manual
        # restart entered after it recovered while the global
        # stop was cleared, only for the stop to re-trigger
        # before this fence ran: that recovery predates the
        # standing global stop, so latch fresh (a new
        # generation the recovery cannot be blessed under)
        # instead of leaving it running unlatched under the
        # stop while this fence merely refuses the caller
        # (69B). A restart cannot recover past the fresh
        # latch while the global stop stands (entry fence),
        # so this converges.
        while not supervisor.emergency_stop():
            if not _global_estop_active():
                break
        _raise_if_global_estop()


def ensure_default_supervisor(
        *, cancel_event: Any = None,
        wait_for_warmup: bool = False) -> Any:
    """Running default supervisor via the supervisor's one recovery
   判定 (ensure_running): lazy first start only, waits out crash
    recovery (RESTARTING), and after an explicit/emergency stop or
    restart-budget exhaustion callers fail closed with the honest
    reason instead of silently respawning; restart_default_sidecar()
    is the explicit manual recovery."""
    _raise_if_global_estop()
    supervisor = default_supervisor()
    # Reset raced the capture: refuse before spawning the
    # forgotten supervisor beside the current default (the
    # post-start identity re-check below covers reset landing
    # during the start itself).
    _raise_if_supervisor_reset(supervisor)
    # 冷启动（2026-12-29 线3）：JARVIS_LAZY_ROUTES 开时首次拉起
    # 不在调用方线程同步重试——导入期 judged 调用曾在此堵门
    # 280s。改后台线程预热，调用方快速 fail-closed（判定读
    # 默认值），预热完成后续调用走正常 ensure。默认关不变。
    if (os.environ.get("JARVIS_LAZY_ROUTES", "").strip().lower()
            in TRUTHY_WORDS
            and not supervisor.ever_started):
        with _sidecar_warmup_lock:
            warming = id(supervisor) in _sidecar_warming
            if not warming:
                _sidecar_warming.add(id(supervisor))

        def _warm() -> None:
            try:
                supervisor.ensure_running(allow_start=True)
            except Exception:  # noqa: BLE001 - 预热失败后续调用如实拒
                pass
            finally:
                with _sidecar_warmup_lock:
                    _sidecar_warming.discard(id(supervisor))

        if not warming:
            threading.Thread(
                target=_warm, name="jarvis-sidecar-warmup",
                daemon=True).start()
        # health-next5(2026-12-29真测): 状态变更判定(内核
        # initialize)若是首个judged调用, 快速fail-closed直接崩
        # lifespan启动。wait_for_warmup调用方有界等预热收尾再走
        # 正常ensure(判定不伪造); 导入期判定读默认仍快速拒。
        if wait_for_warmup:
            _deadline = time.monotonic() + 180.0
            while time.monotonic() < _deadline:
                with _sidecar_warmup_lock:
                    if id(supervisor) not in _sidecar_warming:
                        break
                if cancel_event is not None and cancel_event.is_set():
                    break
                time.sleep(0.1)
            else:
                raise SidecarUnavailableError(
                    "sidecar warming up (lazy routes)")
            if cancel_event is not None and cancel_event.is_set():
                from src.dual_engine.client import SidecarCancelled

                raise SidecarCancelled()
        else:
            raise SidecarUnavailableError(
                "sidecar warming up (lazy routes)")
    try:
        # ever_started is the supervisor's own truth (no second flag
        # beside it): a failed first start is FAILED and refuses
        # here with the honest reason, it is not retried silently
        # and not hidden as not_started.
        supervisor.ensure_running(
            allow_start=not supervisor.ever_started,
            cancel_event=cancel_event)
    except Exception as exc:
        from src.dual_engine.client import SidecarCancelled

        if isinstance(exc, SidecarCancelled):
            # Cancellation stays a cancellation (35B, twin of the
            # 34B restart surface): never mapped to unavailable.
            raise
        # Reset landing during the spawn now aborts it promptly
        # with the stopped reason (58B) before the post-start
        # reset fence below can run: the reset is the true
        # later action for this caller (retry against the
        # current default), not a manual restart of the
        # forgotten supervisor.
        _raise_if_supervisor_reset(supervisor)
        raise SidecarUnavailableError(
            str(getattr(exc, "message", exc))) from exc
    # Emergency stop triggered while the first start was in flight
    # (including the window before STARTING, where the trigger
    # does not latch a never-started sidecar): latch-stop whatever
    # came up and refuse, never hand callers — or leave running —
    # a supervisor that came up under the emergency stop.
    _raise_if_global_estop_after_start(supervisor)
    if cancel_event is not None and cancel_event.is_set():
        # Caller cancelled while the restart respawned / before
        # this facade delivered (38B twin of the supervisor
        # delivery fence): abandon as cancelled, never report
        # running ok to a caller that already left. The estop
        # post-check above runs first, so a stop landing in the
        # same window still latch-stops the child before this
        # raise can skip it.
        from src.dual_engine.client import SidecarCancelled

        raise SidecarCancelled()
    _raise_if_supervisor_reset(supervisor)
    if cancel_event is not None and cancel_event.is_set():
        # Final delivery fence (40B): cancel landing during the
        # reset check above must not be delivered a running
        # supervisor. The estop post-check already ran, so a stop
        # in the same window still latch-stopped the child.
        from src.dual_engine.client import SidecarCancelled

        raise SidecarCancelled()
    return supervisor


def _raise_if_supervisor_reset(supervisor: Any) -> None:
    """Refuse a supervisor reset_default_client() forgot meanwhile.

    Reset racing an in-flight ensure/restart used to hand callers
    success on a forgotten (and stopped, or worse orphan-running)
    supervisor while health reported the new default not_started —
    two truths. The forgotten child is stopped so nothing runs
    unsupervised; callers retry against the current default."""
    global _default_supervisor
    if (peek_default_supervisor() is supervisor
            and id(supervisor) not in _resetting_supervisors):
        return
    supervisor.stop()
    if not supervisor.is_fully_stopped():
        # The forgotten supervisor still has a live survivor:
        # restore it as the default truth (when nothing replaced
        # it) instead of leaving the survivor invisible to health
        # beside a not_started report.
        with _default_lock:
            if _default_supervisor is None:
                _default_supervisor = supervisor
    raise SidecarUnavailableError(
        "sidecar supervisor was reset during startup; retry")


def _raise_if_restart_not_clean(supervisor: Any) -> dict[str, Any]:
    """One clean-result fence for both restart surfaces.

    supervisor.restart() already fences its own health result,
    but the surfaces above it (settings endpoint status, facade
    ok dict) must not report success over a child that crashed
    after that fence, a live kill survivor beside the new
    child, a landed latch, or failing health probes. Returns
    the clean status snapshot; otherwise fail closed with the
    honest state so the manual-restart surface stays."""
    return _raise_if_sidecar_not_clean(supervisor, "restart")


def _raise_if_sidecar_not_clean(
        supervisor: Any, action: str) -> dict[str, Any]:
    """The same clean truth for the facade health surface:
    health() used to return ok:true beside a live kill
    survivor and during consecutive probe failures, dressing
    a degraded sidecar up as healthy."""
    status = clean_restart_status(supervisor.status())
    if (status is not None
            and status["state"] == "running"
            and status["pid"] is not None
            and not status["emergency_stopped"]
            and not status["orphaned_pids"]
            and not status["health_probe_failures"]):
        return status
    detail = ("status shape unreadable" if status is None else
              f"state={status['state']}, pid={status['pid']}, "
              f"orphaned_pids={status['orphaned_pids']}, "
              f"health_probe_failures={status['health_probe_failures']}")
    raise SidecarUnavailableError(
        f"sidecar {action} not clean ({detail}); "
        "refresh status and retry manual restart")


def peek_default_supervisor() -> Any:
    """The default supervisor if created, else None (never creates)."""
    return _default_supervisor


def default_restart_probe_timeout_s() -> float:
    """Manual-restart endpoint probe budget, derived from the
    default supervisor's startup bound (never spawns/creates):
    widening startup_timeout_s must widen the probe with it, or
    a restart still inside its bound reports 503 first."""
    supervisor = _default_supervisor
    config = getattr(supervisor, "_config", None)
    if config is not None:
        return config.restart_probe_timeout_s()
    from src.dual_engine.supervisor import SidecarConfig

    return SidecarConfig().restart_probe_timeout_s()


def default_sidecar_status() -> dict[str, Any]:
    """Honest sidecar status for health surfaces; never spawns.

    Before first use the sidecar is lazy by design: reported as
    ``not_started`` (not dressed up as running/ok). Once a start
    has been attempted the supervisor snapshot is reported verbatim
    — in particular a failed first start is ``failed`` +
    ``needs_manual_restart`` (settings shows the restart button),
    never masked as ``not_started``."""
    supervisor = _default_supervisor
    # The global emergency stop is part of the honest status: while
    # it is active ensure/restart refuse, so a never-started or
    # unlatched-running sidecar must not read as "will auto-start"
    # or "running, decisions normal" on health surfaces.
    global_estop = _global_estop_active()
    if supervisor is None:
        return {
            "state": "not_started",
            "emergency_stopped": False,
            "global_emergency_stop": global_estop,
            "needs_manual_restart": False,
            "pid": None,
            "health_probe_failures": 0,
            "orphaned_pids": [],
            "survivor_auto_recovery": False,
            "node_version": None,
            "restarts_in_window": 0,
            "max_restarts": None,
            "restart_window_s": None,
            "last_error": None,
            "cold_start_ms": None,
        }
    return {**supervisor.status(), "global_emergency_stop": global_estop}


def sidecar_health_check() -> dict[str, Any]:
    """The one sidecar readiness classification (health surfaces).

    Advisory (``blocks_readiness=False``): a down sidecar fail-closes
    budget/lease/routine decisions but must not pull the whole
    gateway out of rotation. Every non-running state is ``degraded``
    with an honest Chinese user message — never dressed up as ok,
    including lazy ``not_started`` before first use."""
    status = default_sidecar_status()
    if not isinstance(status, dict):
        status = {}
    state = judged_state_label(status.get("state"))
    messages = {
        "running": "双引擎运行中，预算/租约/例行判定正常。",
        "starting": "双引擎正在启动，相关判定暂时会明确报错，稍候重试。",
        "restarting": "双引擎崩溃后正在自动恢复，相关判定暂时会明确报错，稍候重试。",
        "stopping": "双引擎正在停止，相关判定暂时会明确报错。",
        "not_started": "双引擎尚未启动，首次使用预算/租约/例行判定时自动启动；启动失败会明确报错。",
        "stopped": "双引擎已停止，预算/租约/例行判定已暂停（不会自动重启）；到设置 → 系统健康点「重启双引擎」恢复。",
        "failed": "双引擎启动失败或多次崩溃已停止自动恢复，预算/租约/例行判定已暂停；到设置 → 系统健康点「重启双引擎」恢复。",
    }
    probe_failures = judged_restart_count(
        status.get("health_probe_failures"))
    _orphans = status.get("orphaned_pids")
    orphaned_pids = [pid for pid in _orphans
                     if isinstance(pid, int)
                     and not isinstance(pid, bool) and pid > 0] \
        if isinstance(_orphans, (list, tuple)) else []
    survivor_auto_recovery = judged_flag(
        status.get("survivor_auto_recovery"))
    global_estop = judged_flag(status.get("global_emergency_stop"))
    emergency_stopped = judged_flag(status.get("emergency_stopped"))
    if emergency_stopped:
        message = ("双引擎已被急停锁定，预算/租约/例行判定已暂停"
                   "（解除急停不会自动重启）；先解除急停，再到设置 "
                   "→ 系统健康点「重启双引擎」恢复。")
    elif global_estop and state == "not_started":
        # Never started + stop active: first use refuses, it does
        # NOT auto-start; promising auto-start here was a lie.
        message = ("全局急停已触发，双引擎不会自动启动，预算/租约/例行"
                   "判定已暂停；先解除急停，首次使用时将自动启动。")
    elif global_estop and state == "running":
        # Latch failed (reported in the trigger report) or the stop
        # landed without latching: the process lives but every
        # default call refuses — degraded, never healthy/正常.
        message = ("全局急停已触发，预算/租约/例行判定已暂停（双引擎"
                   "进程仍在运行但不会被调用）；先解除急停恢复判定。")
    elif global_estop and state in ("starting", "restarting"):
        # Transient recovery with the latch failed: no manual
        # restart surface exists here (needs_manual_restart is
        # False, so the settings button is hidden) and recovery
        # continues automatically once the stop clears — the
        # generic click-restart instruction pointed at a button
        # that never appears.
        message = ("全局急停已触发，预算/租约/例行判定已暂停；先解除"
                   "急停，双引擎将继续自动启动或恢复，恢复后判定"
                   "自动继续。")
    elif global_estop and state == "stopping":
        message = ("全局急停已触发，预算/租约/例行判定已暂停；先解除"
                   "急停，停止完成后到设置 → 系统健康点"
                   "「重启双引擎」恢复。")
    elif global_estop:
        message = ("全局急停已触发，预算/租约/例行判定已暂停；先解除"
                   "急停，再到设置 → 系统健康点「重启双引擎」恢复。")
    elif survivor_auto_recovery and state == "failed":
        # The monitor is retrying the kill survivor and will
        # resume bounded recovery once it dies: promising a
        # manual-restart button (hidden while auto recovery is
        # owned) would point at a surface that does not appear.
        message = ("双引擎旧进程未能结束，正在自动重试结束并恢复，"
                   "相关判定暂时会明确报错，稍候重试。")
    elif orphaned_pids:
        # A kill survivor lives beside the reported child: never
        # healthy. When the monitor owns the reap it clears on
        # its own; otherwise the next stop/restart retries its
        # kill. Wording matches reality: beside a running child
        # the new process still serves decisions (claiming they
        # are paused contradicted the live state); otherwise
        # they are paused. Probe failures beside the survivor
        # mean decisions are erroring, not serving normally —
        # wording must not claim normal service in that window.
        if survivor_auto_recovery:
            serving = ("新进程仍在正常提供判定，旧进程正在自动结束"
                       if state == "running" and not probe_failures
                       else
                       "新进程健康探针连续失败，相关判定暂时会"
                       "明确报错，旧进程正在自动结束"
                       if state == "running"
                       else "相关判定已暂停，旧进程正在自动结束")
            message = ("双引擎有旧进程未能结束（pid "
                       + "、".join(str(pid) for pid in orphaned_pids)
                       + f"），{serving}。")
        else:
            serving = ("新进程仍在正常提供判定，但须手动重启结束旧进程"
                       if state == "running" and not probe_failures else
                       "新进程健康探针连续失败，相关判定暂时会明确报错，"
                       "但须手动重启结束旧进程"
                       if state == "running" else "相关判定已暂停")
            message = ("双引擎有旧进程未能结束（pid "
                       + "、".join(str(pid) for pid in orphaned_pids)
                       + f"），{serving}；到设置 → 系统健康点"
                       "「重启双引擎」重试结束旧进程。")
    elif state == "running" and probe_failures:
        # Alive but not answering health probes: degraded, never
        # healthy; the watchdog kills/restarts it if it stays wedged.
        message = ("双引擎进程存活但健康探针连续失败，相关判定暂时会"
                   "明确报错；看门狗确认挂死后会自动重启恢复。")
    else:
        message = messages.get(state, f"双引擎状态未知（{state}），相关判定会明确报错。")
    return {
        "status": ("healthy" if state == "running" and not probe_failures
                   and not orphaned_pids
                   and not global_estop
                   and not emergency_stopped
                   else "degraded"),
        "blocks_readiness": False,
        # Latch landed but stop still queued (state still
        # running) is emergency, never '运行中' beside a
        # degraded/paused message.
        "display_status": ("双引擎急停中" if global_estop
                           or emergency_stopped else
                           "双引擎自动恢复中"
                           if survivor_auto_recovery
                           and state == "failed" else
                           "双引擎旧进程未结束" if orphaned_pids else
                           "双引擎探针失败" if state == "running"
                           and probe_failures else {
                               "running": "双引擎运行中",
                               "starting": "双引擎启动中",
                               "restarting": "双引擎自动恢复中",
                               "stopping": "双引擎停止中",
                               "not_started": "双引擎待首次启动",
                               "stopped": "双引擎已停止",
                               "failed": "双引擎已失败",
                           }.get(state, "双引擎状态未知")),
        "user_message": message,
        **{k: v for k, v in status.items()
           if k not in ("status", "display_status", "user_message",
                        "blocks_readiness")},
        "state": state,
        "emergency_stopped": emergency_stopped,
        "global_emergency_stop": global_estop,
        "survivor_auto_recovery": survivor_auto_recovery,
        "health_probe_failures": probe_failures,
        "orphaned_pids": orphaned_pids,
        "needs_manual_restart": judged_flag(
            status.get("needs_manual_restart")),
    }


def emergency_stop_default_sidecar() -> dict[str, Any]:
    """Latch the default sidecar stopped (global emergency stop).

    Only a sidecar that has actually started is latched: emergency
    stop before first use must not poison lazy first start after the
    stop is cleared. A first start still in flight (STARTING,
    ever_started not yet True) IS latched: it must not finish
    coming up and serve decisions under the emergency stop. A
    latched sidecar never silently respawns; restart_default_
    sidecar() recovers explicitly after the stop is cleared."""
    supervisor = _default_supervisor
    if supervisor is None or (
        not supervisor.ever_started
        and supervisor.state.value in ("stopped", "failed")
        and supervisor.is_fully_stopped()
    ):
        # Never-started / failed-first-start with no live process
        # is not latched (no lazy-start poisoning). A failed first
        # start whose child survived the kill IS latched below:
        # a live process must not stay unlatched under the global
        # emergency stop just because it never came up cleanly.
        # Honest state: not_started before any attempt, failed after
        # a failed first start (manual restart already required).
        state = (supervisor.status()["state"]
                 if supervisor is not None else "not_started")
        return {"latched": False, "state": state}
    # Report the latch that actually landed (69B): a queued
    # stop standing down to a later manual recovery (68B)
    # must not report latched=True beside state=running.
    latched = supervisor.emergency_stop()
    return {"latched": bool(latched),
            "state": supervisor.state.value}


def restart_default_sidecar(*, cancel_event: Any = None) -> dict[str, Any]:
    """Explicit manual recovery of the default sidecar (settings UI).

    Clears the emergency latch / restart budget and respawns; raises
    SidecarUnavailableError with the honest reason on failure.
    Refused while the global emergency stop is still active:
    clearing the stop first is the one recovery order."""
    _raise_if_global_estop()
    supervisor = default_supervisor()
    # Reset raced the capture: never respawn the forgotten
    # supervisor beside the current default.
    _raise_if_supervisor_reset(supervisor)
    try:
        supervisor.restart(cancel_event=cancel_event)
    except Exception as exc:
        from src.dual_engine.client import SidecarCancelled

        if isinstance(exc, SidecarCancelled):
            raise
        # Reset-aborted spawn twin (58B, ensure surface above):
        # report the reset, not the stopped reason.
        _raise_if_supervisor_reset(supervisor)
        raise SidecarUnavailableError(
            str(getattr(exc, "message", exc))) from exc
    # Stop triggered in the never-started window (trigger does
    # not latch) while this restart respawned: latch-stop and
    # refuse instead of reporting running ok under the stop.
    _raise_if_global_estop_after_start(supervisor)
    _raise_if_supervisor_reset(supervisor)
    status = _raise_if_restart_not_clean(supervisor)
    if judged_cancelled(cancel_event):
        # Facade delivery fence (40B): supervisor.restart fences
        # cancel before its own delivery (38B), but a cancel
        # landing in the estop/reset/clean segment above was
        # still reported a successful restart. The estop
        # post-check ran first, so a stop in the same window
        # still latch-stopped the child; only this call's result
        # is abandoned.
        from src.dual_engine.client import SidecarCancelled

        raise SidecarCancelled()
    return status


def _supervisor_transport(request: dict[str, Any]) -> dict[str, Any]:
    return sidecar_transport(ensure_default_supervisor())(request)


def default_client() -> "ComputerRecoveryClient":
    """Default decision client: the one supervised sidecar.

    Convergence (backend five-fusion batch 4): the default registry
    auto-wires this supervisor-backed client; there is no second
    supervisor and no one-shot default. Node missing / sidecar down
    raises and guarded operations fail closed."""
    global _default_client
    with _default_lock:
        if _default_client is None:
            _default_client = ComputerRecoveryClient(
                _supervisor_transport, supervisor=default_supervisor())
        return _default_client


def reset_default_client() -> None:
    """Stop the default supervisor and forget the default clients.

    The supervisor is forgotten only once it is fully stopped:
    forgetting first used to hide a kill survivor behind a
    not_started health report while the next ensure spawned a
    second child beside it. While the stop is in flight the old
    supervisor stays the default truth, so concurrent ensure
    fail-closes on its stopping/stopped/failed state instead of
    creating a replacement beside it; identity re-checks in
    ensure/restart still refuse a supervisor forgotten meanwhile.
    If the stop cannot kill a survivor, the supervisor is kept
    as the default (FAILED + survivor pid on health, manual
    restart retries the kill) and a later reset forgets it once
    it is actually dead."""
    global _default_supervisor, _default_client
    global _default_sidecar_client
    with _default_lock:
        _default_sidecar_client = None
        supervisor = _default_supervisor
        _default_client = None
    if supervisor is None:
        return
    with _default_lock:
        _resetting_supervisors.add(id(supervisor))
    try:
        supervisor.stop()
        if supervisor.is_fully_stopped():
            with _default_lock:
                if _default_supervisor is supervisor:
                    _default_supervisor = None
    finally:
        with _default_lock:
            _resetting_supervisors.discard(id(supervisor))


def default_idle_ts_core_path() -> Path:
    """Locate sidecar/src/computer-idle.ts (env override for packaging)."""
    override = (os.environ.get("JARVIS_DUAL_ENGINE_IDLE_TS_CORE") or "").strip()
    if override:
        return Path(override)
    return (
        Path(__file__).resolve().parents[2]
        / "sidecar"
        / "src"
        / "computer-idle.ts"
    )


def sidecar_idle_transport(sidecar: Any) -> Transport:
    """Adapt a running sidecar to the idle envelope (IPC computer.idle)."""

    def transport(request: dict[str, Any]) -> dict[str, Any]:
        space_id = str(request.get("space_id") or "")
        if not space_id:
            raise SidecarUnavailableError(
                "idle op has no IPC envelope without a Space"
            )
        outcome = sidecar.call(
            "computer.idle",
            {
                "space_id": space_id,
                "op": request["method"],
                "payload": dict(request.get("params") or {}),
            },
            space_id=space_id,
        )
        return {"ok": True, "result": outcome["outcome"]}

    return transport


def default_idle_client() -> "ComputerIdleClient":
    return ComputerIdleClient(
        node_oneshot_transport(default_idle_ts_core_path()))


class ComputerRecoveryClient:
    """Typed-ish facade over the contract; every call is one dispatch."""

    def __init__(self, transport: Transport, *, supervisor: Any = None) -> None:
        self._transport = transport
        #: The backing SidecarSupervisor when supervisor-backed (default
        #: client / registry auto-wiring); None for explicit transports.
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(f"computer sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def lease_decide(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """One lease verdict from the TS core (allowed/reason dict)."""
        if not isinstance(method, str) or method not in LEASE_METHODS:
            raise ComputerContractError("unknown computer lease method")
        result = self.call(method, space_id, params)
        if not isinstance(result, dict) or "allowed" not in result:
            raise SidecarUnavailableError(
                "computer lease core returned malformed verdict"
            )
        return result

    def damage_recovery(
        self, space_id: str, computer: Mapping[str, Any], ref: Mapping[str, Any]
    ) -> str:
        result = self.call(
            "damage_recovery", space_id, {"computer": dict(computer), "ref": dict(ref)}
        )
        return str(result["decision"])

    def failed_provision(
        self, space_id: str, existing: Mapping[str, Any], provision_input: Mapping[str, Any]
    ) -> dict[str, Any]:
        return self.call(
            "failed_provision",
            space_id,
            {"existing": dict(existing), "input": dict(provision_input)},
        )

    def assert_transition(
        self,
        space_id: str,
        from_state: str,
        to_state: str,
        computer_space_id: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"from": from_state, "to": to_state}
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        return self.call("assert_transition", space_id, params)

    def lease_check(
        self,
        space_id: str,
        leases: list[Mapping[str, Any]],
        computer_id: str,
        bot_id: str,
        now_ms: int,
        own: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        from src.common.lease_value import (
            expiry_ms_or_none, id_or_none, mapping_list_or_none,
            mapping_or_none)
        judged_leases = mapping_list_or_none(leases)
        judged_own = mapping_or_none(own) if own is not None else None
        if judged_leases is None or id_or_none(computer_id) is None \
                or id_or_none(bot_id) is None \
                or expiry_ms_or_none(now_ms) is None \
                or (own is not None and judged_own is None):
            raise ComputerContractError("invalid computer lease check shape")
        return self.call(
            "lease_check",
            space_id,
            {
                "leases": judged_leases,
                "computerId": computer_id,
                "botId": bot_id,
                "nowMs": now_ms,
                "own": judged_own,
            },
        )

    def lease_renew(
        self,
        space_id: str,
        lease: Mapping[str, Any],
        now_ms: int,
        hold_for_takeover: bool = False,
    ) -> int | None:
        from src.common.lease_value import expiry_ms_or_none, mapping_or_none
        judged_lease = mapping_or_none(lease)
        if judged_lease is None \
                or expiry_ms_or_none(now_ms) is None:
            raise ComputerContractError("invalid computer lease renew shape")
        result = self.call(
            "lease_renew",
            space_id,
            {"lease": judged_lease, "nowMs": now_ms,
             "holdForTakeover": hold_for_takeover is True},
        )
        if not isinstance(result, dict) or "expiresAtMs" not in result:
            raise SidecarUnavailableError(
                "computer lease core returned malformed renew verdict")
        expiry = result["expiresAtMs"]
        if expiry is None:
            return None
        judged = expiry_ms_or_none(expiry)
        if judged is None:
            raise SidecarUnavailableError(
                "computer lease core returned malformed renew verdict")
        return judged

    def lease_release(
        self, space_id: str, lease: Mapping[str, Any], now_ms: int
    ) -> dict[str, Any]:
        from src.common.lease_value import expiry_ms_or_none, mapping_or_none
        judged_lease = mapping_or_none(lease)
        if judged_lease is None \
                or expiry_ms_or_none(now_ms) is None:
            raise ComputerContractError("invalid computer lease release shape")
        result = self.call(
            "lease_release", space_id,
            {"lease": judged_lease, "nowMs": now_ms}
        )
        if not isinstance(result, dict) \
                or not isinstance(result.get("lease"), dict):
            raise SidecarUnavailableError(
                "computer lease core returned malformed release verdict")
        return result["lease"]

    def lifecycle_claim(
        self,
        space_id: str,
        state: str,
        updated_at_ms: int | None,
        now_ms: int,
        computer_space_id: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "state": state,
            "updatedAtMs": updated_at_ms,
            "nowMs": now_ms,
        }
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        return self.call("lifecycle_claim", space_id, params)


class ComputerIdleClient:
    """Facade over sidecar/src/computer-idle.ts (Rakazo idle/wake core).

    Same envelope and fail-closed rule as ComputerRecoveryClient: if the
    transport is unavailable the caller must not decide locally instead.
    """

    def __init__(self, transport: Transport, *, supervisor: Any = None) -> None:
        self._transport = transport
        #: The backing SidecarSupervisor when supervisor-backed (default
        #: client / registry auto-wiring); None for explicit transports.
        self.supervisor = supervisor

    def call(
        self, method: str, space_id: str, params: Mapping[str, Any] | None = None
    ) -> Any:
        request = build_request(method, space_id, params, methods=IDLE_METHODS)
        try:
            response = self._transport(request)
        except ComputerContractError:
            raise
        except Exception as exc:  # transport boundary: fail closed, typed
            raise SidecarUnavailableError(f"computer sidecar unavailable: {exc}") from exc
        return unwrap_response(response)

    def idle_config(
        self, space_id: str, env: Mapping[str, str] | None = None, now_ms: int | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"env": dict(env) if env is not None else None}
        if now_ms is not None:
            params["nowMs"] = now_ms
        return self.call("idle_config", space_id, params)

    def sleep_decision(
        self,
        space_id: str,
        computer: Mapping[str, Any],
        env: Mapping[str, str] | None = None,
        now_ms: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "computer": dict(computer),
            "env": dict(env) if env is not None else None,
        }
        if now_ms is not None:
            params["nowMs"] = now_ms
        return self.call("sleep_decision", space_id, params)

    def wake_decision(
        self,
        space_id: str,
        state: str,
        computer_space_id: str | None = None,
        start_size: str | None = None,
        trial: bool = False,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"state": state, "trial": trial}
        if computer_space_id is not None:
            params["computer_space_id"] = computer_space_id
        if start_size is not None:
            params["startSize"] = start_size
        return self.call("wake_decision", space_id, params)


# ---------------------------------------------------------------------------
# Converged backend-five3 calling surface (2026-12-19).
#
# There is ONE sidecar process, ONE supervisor (supervisor.py) and ONE
# IPC (signed loopback). ComputerSidecarClient is only a calling
# facade over that supervisor: it translates the backend-five3 dotted
# method names (computer.transition, approval.validate, ...) onto the
# computer.lifecycle / approval.face op methods and maps refusals to
# SidecarRefused with the stable reason strings. It spawns nothing and
# decides nothing.
# ---------------------------------------------------------------------------

_LIFECYCLE_METHODS = {
    "computer.transition": "transition",
    "computer.wake": "wake",
    "computer.idleSweep": "idleSweep",
    "computer.damageRecovery": "damageRecovery",
    "computer.provisionRollback": "provisionRollback",
    "computer.failedProvision": "failedProvision",
    "computer.needsWorkspaceRestore": "needsWorkspaceRestore",
    "computer.failedReplacementState": "failedReplacementState",
    "computer.isAbandonedClaim": "isAbandonedClaim",
    "computer.isLiveSuspending": "isLiveSuspending",
    "computer.hasForeignLease": "hasForeignLease",
    "computer.screenLeaseId": "screenLeaseId",
    "computer.idlePolicy": "idlePolicy",
    "computer.mayNeedSleep": "mayNeedSleep",
}

_APPROVAL_METHODS = {
    "approval.validate": "validate",
    "approval.permissionCommand": "permissionCommand",
    "approval.shellRequest": "shellRequest",
    "approval.answersAlone": "answersAlone",
    "approval.acpPermissionCommand": "acpPermissionCommand",
    "approval.acpCarriesCommand": "acpCarriesCommand",
    "approval.acpAnswersAlone": "acpAnswersAlone",
    "approval.acpShellRequest": "acpShellRequest",
    "approval.acpSessionOperationKey": "acpSessionOperationKey",
    "approval.safetyFloor": "safetyFloor",
    "approval.heldAtSafetyFloor": "heldAtSafetyFloor",
    "approval.floorBlockForToolCall": "floorBlockForToolCall",
    "asks.parseDesktopPresence": "parseDesktopPresence",
}


class SidecarRefused(RuntimeError):
    """Sidecar answered and refused (Space/approval/transition verdict)."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


class ComputerSidecarUnavailable(SidecarUnavailableError, _ClientUnavailable):
    """Sidecar cannot answer; caller must fail closed (refuse).

    One exception, both public faces: contract callers catch
    ``SidecarUnavailableError``, supervisor/facade callers catch
    ``src.dual_engine.SidecarUnavailable`` (a ``SidecarError`` with
    code/message/retryable).  A separate RuntimeError twin made
    every fail-closed refusal escape both handlers.
    """

    def __init__(self, reason: str = "sidecar_unavailable", message: str = ""):
        self.reason = reason
        text = message or reason
        # SidecarError.__init__ sets code/message/retryable/status.
        Exception.__init__(self, text)
        self.code = _ErrorCode.SIDECAR_UNAVAILABLE
        self.message = text
        self.retryable = True
        self.status = None


class ComputerSidecarClient:
    """Facade over the single SidecarSupervisor (see module note)."""

    def __init__(
        self,
        supervisor: Any = None,
        *,
        node_binary: str | None = None,
        timeout_seconds: float = 10.0,
        obey_global_estop: bool = False,
    ) -> None:
        # Only the process-wide default facade obeys the global
        # emergency stop (same gate as ensure_default_supervisor);
        # an explicitly constructed supervisor is its owner's.
        self._obey_global_estop = obey_global_estop
        if supervisor is None:
            from .supervisor import SidecarConfig, SidecarSupervisor

            supervisor = SidecarSupervisor(
                SidecarConfig(
                    node_executable=node_binary,
                    request_timeout_s=timeout_seconds,
                )
            )
        self._supervisor = supervisor

    @property
    def supervisor(self) -> Any:
        return self._supervisor

    @property
    def cold_start_ms(self) -> float | None:
        return getattr(self._supervisor, "cold_start_ms", None)

    @property
    def pid(self) -> int | None:
        return self._supervisor.pid

    def _ensure_started(self, cancel_event: Any = None) -> None:
        # One recovery判定 in the supervisor: waits out crash
        # recovery, lazy-starts only on first use (ever_started is
        # the supervisor truth), and fail-closed on the emergency
        # latch / FAILED / stopped-after-start (never a silent
        # respawn or budget reset after close()/stop();
        # restart() is the explicit manual recovery).
        if self._obey_global_estop and _global_estop_active():
            raise ComputerSidecarUnavailable(
                "sidecar_emergency_stopped",
                "sidecar_emergency_stopped: global emergency stop "
                "active; 先解除急停，再重启双引擎")
        if self._obey_global_estop and (
                peek_default_supervisor() is not self._supervisor
                or id(self._supervisor) in _resetting_supervisors):
            # Default facade held across reset_default_client():
            # never start/serve the forgotten supervisor beside
            # the current default (two processes, health blind).
            raise ComputerSidecarUnavailable(
                "sidecar_unavailable",
                "sidecar supervisor was reset; retry")
        try:
            self._supervisor.ensure_running(
                allow_start=not self._supervisor.ever_started,
                cancel_event=cancel_event)
        except Exception as exc:
            from src.dual_engine.client import SidecarCancelled

            if isinstance(exc, SidecarCancelled):
                raise
            if self._obey_global_estop:
                # Reset-aborted spawn (58B): the reset reason
                # wins over the stopped reason, twin of the
                # post-start fence below.
                try:
                    _raise_if_supervisor_reset(self._supervisor)
                except SidecarUnavailableError as reset_exc:
                    raise self._map_unavailable(
                        reset_exc) from reset_exc
            raise self._map_unavailable(exc) from exc
        if self._obey_global_estop:
            try:
                # Stop triggered in the never-started window while
                # this first start respawned: latch-stop before
                # any call executes a decision under the stop.
                _raise_if_global_estop_after_start(self._supervisor)
                _raise_if_supervisor_reset(self._supervisor)
            except SidecarUnavailableError as exc:
                raise self._map_unavailable(exc) from exc
        if cancel_event is not None and cancel_event.is_set():
            # Delivery fence (45B): ensure_running fenced its own
            # delivery (44B), but a cancel landing during the
            # post-start estop/reset segment above was still
            # handed a started client (ensure_default_supervisor
            # twin fences this segment since 38B/40B). The estop
            # post-check ran first, so a stop in the same window
            # still latch-stopped the child; only this caller's
            # result is abandoned as cancelled.
            from src.dual_engine.client import SidecarCancelled

            raise SidecarCancelled()

    @staticmethod
    def _map_unavailable(exc: Exception) -> ComputerSidecarUnavailable:
        message = str(getattr(exc, "message", exc))
        if "sidecar_emergency_stopped" in message:
            return ComputerSidecarUnavailable("sidecar_emergency_stopped", message)
        return ComputerSidecarUnavailable("sidecar_unavailable", message)

    def call(
        self,
        method: str,
        params: Mapping[str, Any] | None = None,
        *,
        space_id: str | None = None,
        timeout_s: float | None = None,
        cancel_event: Any = None,
    ) -> dict[str, Any]:
        """Call the sidecar, spawning it on first use.

        Dotted backend-five3 names route to lifecycle/approval ops;
        raw IPC method names (computer.recovery, health, ...) pass
        through to the supervisor unchanged. Raises ComputerSidecarUnavailable
        (fail closed) or SidecarRefused (stable reason)."""
        params = dict(params or {})
        self._ensure_started(cancel_event=cancel_event)
        try:
            if method == "sidecar.health":
                result = self.health(cancel_event=cancel_event)
                if cancel_event is not None and cancel_event.is_set():
                    # Delivery fence (47B): health fenced its own
                    # delivery (41B) and the lifecycle/raw legs
                    # fence theirs (42B), but a cancel landing
                    # after health returned was still delivered
                    # ok:true on this leg.
                    from src.dual_engine.client import SidecarCancelled

                    raise SidecarCancelled()
                return result
            if method in _LIFECYCLE_METHODS or method in _APPROVAL_METHODS:
                ipc = (
                    "computer.lifecycle"
                    if method in _LIFECYCLE_METHODS
                    else "approval.face"
                )
                op = (_LIFECYCLE_METHODS | _APPROVAL_METHODS)[method]
                space = str(params.get("spaceId") or space_id or "")
                result = self._supervisor.call(
                    ipc,
                    {"space_id": space, "op": op, "payload": params},
                    space_id=space or None,
                    timeout_s=timeout_s,
                    cancel_event=cancel_event,
                )
                outcome = dict(result["outcome"])
                if cancel_event is not None and cancel_event.is_set():
                    # Delivery fence (42B): supervisor.call fenced
                    # its own delivery, but a cancel landing after
                    # it returned / during outcome conversion was
                    # still reported a successful decision.
                    from src.dual_engine.client import SidecarCancelled

                    raise SidecarCancelled()
                return outcome
            result = self._supervisor.call(
                method, params, space_id=space_id,
                timeout_s=timeout_s, cancel_event=cancel_event
            )
            if cancel_event is not None and cancel_event.is_set():
                # Delivery fence (42B): twin of the lifecycle leg
                # above for raw IPC methods.
                from src.dual_engine.client import SidecarCancelled

                raise SidecarCancelled()
            return result
        except ComputerSidecarUnavailable:
            raise
        except Exception as exc:
            # Cancellation is not unavailability: never dress it
            # up as retryable or the caller retries cancelled
            # work (33B).
            from src.dual_engine.client import SidecarCancelled

            if isinstance(exc, SidecarCancelled):
                raise
            message = str(getattr(exc, "message", exc))
            # Server dispatch encodes refusals as Name[reason]: message.
            import re

            match = re.search(r"\[([a-z_]+)\]:", message)
            if match:
                raise SidecarRefused(match.group(1)) from exc
            raise self._map_unavailable(exc) from exc

    def health(self, *, cancel_event: Any = None) -> dict[str, Any]:
        # Cancel threaded like call() (34B): a cancelled health
        # caller must not spawn/wait, and cancellation is never
        # dressed up as retryable unavailable.
        from src.dual_engine.client import SidecarCancelled

        if cancel_event is not None and cancel_event.is_set():
            raise SidecarCancelled()
        self._ensure_started(cancel_event=cancel_event)
        try:
            handshake = self._supervisor.handshake(cancel_event=cancel_event)
            if cancel_event is not None and cancel_event.is_set():
                raise SidecarCancelled()
            info = self.call("approval.face", {
                "space_id": "", "op": "info", "payload": {}},
                cancel_event=cancel_event)
            policy = self.call("computer.lifecycle", {
                "space_id": "", "op": "idlePolicy", "payload": {}},
                cancel_event=cancel_event)
        except (ComputerSidecarUnavailable, SidecarCancelled):
            raise
        except Exception as exc:
            raise self._map_unavailable(exc) from exc
        try:
            _raise_if_sidecar_not_clean(self._supervisor, "health")
        except Exception as exc:
            raise self._map_unavailable(exc) from exc
        if cancel_event is not None and cancel_event.is_set():
            # Delivery fence (41B): 34B fenced cancel after the
            # handshake only; a cancel landing during the policy
            # call / clean check segment was still delivered
            # ok:true. Abandon as cancelled, never report health
            # to a caller that already cancelled.
            raise SidecarCancelled()
        return {
            "ok": True,
            "engine": "node",
            "node": handshake["node_version"],
            "executionLeaseMs": policy["outcome"]["executionLeaseMs"],
            "safetyFloorOn": info["outcome"]["safetyFloorOn"],
        }

    def emergency_stop(self) -> None:
        self._supervisor.emergency_stop()

    def restart(self, *, cancel_event: Any = None) -> dict[str, Any]:
        from src.dual_engine.client import SidecarCancelled

        if judged_cancelled(cancel_event):
            raise SidecarCancelled()
        if self._obey_global_estop and _global_estop_active():
            raise ComputerSidecarUnavailable(
                "sidecar_emergency_stopped",
                "sidecar_emergency_stopped: global emergency stop "
                "active; 先解除急停，再重启双引擎")
        if self._obey_global_estop and (
                peek_default_supervisor() is not self._supervisor
                or id(self._supervisor) in _resetting_supervisors):
            # Default facade held across reset_default_client():
            # refuse before respawning the forgotten supervisor
            # beside the current default (health-blind second
            # process); the post-restart re-check covers reset
            # landing during the restart itself.
            raise ComputerSidecarUnavailable(
                "sidecar_unavailable",
                "sidecar supervisor was reset; retry")
        try:
            self._supervisor.restart(cancel_event=cancel_event)
            if self._obey_global_estop:
                _raise_if_global_estop_after_start(self._supervisor)
                _raise_if_supervisor_reset(self._supervisor)
            _raise_if_restart_not_clean(self._supervisor)
        except SidecarCancelled:
            raise
        except Exception as exc:
            if self._obey_global_estop:
                # Reset-aborted spawn (58B) twin of
                # _ensure_started: reset reason wins.
                try:
                    _raise_if_supervisor_reset(self._supervisor)
                except SidecarUnavailableError as reset_exc:
                    raise self._map_unavailable(
                        reset_exc) from reset_exc
            raise self._map_unavailable(exc) from exc
        result = self.health(cancel_event=cancel_event)
        if judged_cancelled(cancel_event):
            # Delivery fence (41B): 40B fenced the facade entry
            # above this client (restart_default_sidecar), but a
            # direct client caller whose cancel landed after
            # health returned was still reported a successful
            # restart. The respawned child stays up; only this
            # caller's result is abandoned as cancelled.
            raise SidecarCancelled()
        return result

    def kill_child_for_test(self) -> None:
        self._supervisor.kill_child_for_test()

    def close(self) -> None:
        self._supervisor.stop()


_default_sidecar_client: ComputerSidecarClient | None = None


def get_default_sidecar_client() -> ComputerSidecarClient:
    """Default facade over the ONE default supervisor (no second
    supervisor/process/truth beside default_supervisor())."""
    global _default_sidecar_client
    with _default_lock:
        if _default_sidecar_client is None:
            _default_sidecar_client = ComputerSidecarClient(
                supervisor=default_supervisor(),
                obey_global_estop=True)
        return _default_sidecar_client


def reset_default_sidecar_client() -> None:
    """Forget the default facade only; the shared default supervisor
    keeps its state (reset_default_client() stops it explicitly)."""
    global _default_sidecar_client
    _default_sidecar_client = None
