"""S3-4 OPS core: operations-console backend data plane.

Spec: Season-3 final spec section 8 (S3-4) + section 3 item 32
(UI layer waits for A3; backend/data plane first). This module is the
single implementation place for the ops-console backend:

* Layer-0 four numbers (exactly four keys, nothing else)
* Fleet view (incl. probation state), aggregated pending inbox,
  per-unit cost, routing view (Key *status* only, never Key material)
* One-click control delegating to existing mechanisms (resident pump,
  probation/budget stores) -- no second execution path; actions audited
* A2 balance/quota low-water alerts (warn + per-provider flag only;
  auto top-up defaults off and is never executed here)
* A3 ledger multi-dimensional drilldown + CSV/JSON export
* A4 live observation + takeover/release (takeover blocks dispatch)
* A5 ops-console independent lock (password hash on disk; fingerprint
  is a platform hook only -- no real hardware is wired)
* Task replay (read-only, from the audit chain)
* Token efficiency: weekly report, Bot output/token ranking with
  downgrade/retire *suggestions only*, small-task batch merging

Data sources only: audit chain + usage ledger + existing stores.
No new statistics system is created. Owner-facing payloads never carry
developer metrics (latency / request counts / error-rate curves / raw
logs) -- FORBIDDEN_OWNER_KEYS is asserted by tests.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import logging
import os
import secrets
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from src.common.atomic_write import read_bounded_text
from src.common.ratio_value import ratio_or_default, unit_ratio
from src.common.money_amount import decimal_of_int as _overview_decimal_of_int
from src.common.singleton import LazySingleton
from src.common.bool_value import parse_bool
from src.common.owner_value import owner_actor_or_empty, owner_flag, stored_flag
from src.common.retry_value import retry_after_seconds_or_default
from src.common.console_value import (
    STATE_MAX_BYTES, balance_cfg_or_empty, bot_key_or_none,
    control_action_or_none, judged_name_list,
    judged_self_heal_history, provider_or_none,
    self_heal_report_or_none, state_data_or_none,
    state_path_or_none, takeover_at_or_none,
)

logger = logging.getLogger("jarvis.ai.ops_console")

FORBIDDEN_OWNER_KEYS = frozenset({
    "latency", "latency_ms", "p50", "p95", "p99", "request_count",
    "requests", "error_rate", "error_curve", "raw_log", "raw_logs",
    "logs", "stack_trace", "traceback",
})

STATE_ENV = "JARVIS_OPS_STATE"
DEFAULT_ALERT_RATIO = 0.85


def _audit(action: str, actor: str, outcome: str = "success", **fields: Any) -> None:
    try:
        from src.ai.audit import emit

        emit(action, module="src.ai.ops_console", outcome=outcome,
             actor=owner_actor_or_empty(actor) or "unknown", **fields)
    except Exception:  # noqa: BLE001 - audit failure must not break control
        logger.error("ops audit emit failed action=%s", action, exc_info=True)


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _row_day(row: Dict[str, Any]) -> str:
    return str(row.get("created_at") or "")[:10]


# ---------------------------------------------------------------------------
# Persistent ops state (paused / takeovers / balance flags / lock)
# ---------------------------------------------------------------------------

def default_state_path() -> Path:
    raw = (os.environ.get(STATE_ENV) or "").strip()
    if raw:
        return Path(raw).expanduser()
    try:
        from src.common.engines import data_dir

        return data_dir() / "ops_console_state.json"
    except Exception:  # noqa: BLE001
        return Path("data") / "ops_console_state.json"


class OpsStateStore:
    """Single JSON file for ops-console control state.

    Mutations are serialized in-process and cross-process
    (json_ledger_write_txn); reads see old or new file atomically.
    """

    def __init__(self, path: Optional[Path] = None) -> None:
        if path is None:
            self.path = default_state_path()
        else:
            judged = state_path_or_none(path)
            if judged is None:
                raise ValueError("ops state path is invalid")
            self.path = judged
        self._lock = threading.RLock()

    def _load_state(self) -> Optional[Dict[str, Any]]:
        """Strict state object; None = present but unreadable.

        Missing file reads empty; a present-but-corrupt file
        (duplicate keys flipping the lock, NaN, oversize) never
        reads as empty state -- callers fail closed.
        """
        try:
            if not self.path.exists():
                return {}
            if self.path.is_dir() or self.path.stat().st_size > STATE_MAX_BYTES:
                return None
            return state_data_or_none(
                read_bounded_text(self.path, STATE_MAX_BYTES))
        except Exception:  # noqa: BLE001 - unreadable = fail closed
            return None

    def _load(self) -> Dict[str, Any]:
        data = self._load_state()
        return data if data is not None else {}

    def _save(self, data: Dict[str, Any]) -> None:
        from src.common.atomic_write import atomic_write_text

        # Legacy poisoned fields parse to non-finite floats (see
        # state_data_or_none); a save must repair, never re-emit
        # NaN/Infinity tokens. Non-finite reads as absent (None)
        # for every judged reader of this file.
        def clean(value: Any) -> Any:
            if type(value) is float:
                import math

                return value if math.isfinite(value) else None
            if type(value) is dict:
                return {key: clean(item)
                        for key, item in value.items()}
            if type(value) is list:
                return [clean(item) for item in value]
            return value

        atomic_write_text(
            self.path, json.dumps(
                clean(data), ensure_ascii=False, indent=1,
                allow_nan=False))

    def _mutate(self, fn: Callable[[Dict[str, Any]], Any]) -> Any:
        # 读改写整段进跨进程写事务（进程内 RLock 只串行化同进程线程，
        # 两网关进程并发暂停/接管会互相覆盖）。
        from src.common.atomic_write import json_ledger_write_txn

        with json_ledger_write_txn(
                self.path, lock=self._lock, description="运营台状态"):
            data = self._load_state()
            if data is None:
                raise ValueError("ops state file is unreadable")
            result = fn(data)
            self._save(data)
            return result

    @staticmethod
    def _map(data: Dict[str, Any], key: str) -> Dict[str, Any]:
        raw = data.get(key)
        if not isinstance(raw, dict):
            raw = {}
            data[key] = raw
        return raw

    @staticmethod
    def _bot_id(bot_id: Any) -> str:
        judged = bot_key_or_none(bot_id)
        if judged is None:
            raise ValueError("bot_id is required")
        return judged

    # paused bots ------------------------------------------------------
    def set_paused(self, bot_id: str, paused: bool, actor: str) -> Dict[str, Any]:
        bot_id = self._bot_id(bot_id)
        if not isinstance(paused, bool):
            raise ValueError("paused must be a boolean")
        actor = owner_actor_or_empty(actor)

        def fn(data: Dict[str, Any]) -> Dict[str, Any]:
            paused_map = self._map(data, "paused")
            if paused:
                paused_map[bot_id] = {"by": actor, "at": time.time()}
            else:
                paused_map.pop(bot_id, None)
            return {"bot_id": bot_id, "paused": paused}
        return self._mutate(fn)

    def is_paused(self, bot_id: str) -> bool:
        judged = bot_key_or_none(bot_id)
        paused = self._load().get("paused")
        return judged is not None and isinstance(paused, dict) \
            and judged in paused

    def paused_bots(self) -> List[str]:
        return judged_name_list(self._load().get("paused"), "bot")

    # takeovers (A4) ---------------------------------------------------
    def takeover(self, bot_id: str, actor: str) -> Dict[str, Any]:
        bot_id = self._bot_id(bot_id)
        actor = owner_actor_or_empty(actor)

        def fn(data: Dict[str, Any]) -> Dict[str, Any]:
            entry = {"bot_id": bot_id, "by": actor, "at": time.time()}
            self._map(data, "takeovers")[bot_id] = entry
            return dict(entry)
        return self._mutate(fn)

    def release(self, bot_id: str) -> bool:
        judged = bot_key_or_none(bot_id)
        if judged is None:
            return False

        def fn(data: Dict[str, Any]) -> bool:
            return self._map(data, "takeovers").pop(judged, None) is not None

        return bool(self._mutate(fn))

    def takeover_of(self, bot_id: str) -> Optional[Dict[str, Any]]:
        judged = bot_key_or_none(bot_id)
        takeovers = self._load().get("takeovers")
        if judged is None or not isinstance(takeovers, dict):
            return None
        entry = takeovers.get(judged)
        if not isinstance(entry, dict):
            return None
        return {"bot_id": judged,
                "by": owner_actor_or_empty(entry.get("by")),
                "at": takeover_at_or_none(entry.get("at"))}

    def is_dispatch_blocked(self, bot_id: str) -> bool:
        """Dispatch is blocked while paused or taken over by the owner."""
        return self.is_paused(bot_id) or self.takeover_of(bot_id) is not None

    # balance flags (A2) ----------------------------------------------
    @staticmethod
    def _stored_cap(cfg: Dict[str, Any]) -> Any:
        """(usable cap or None, stored cap was present but bad).

        Stored/legacy bad caps (NaN/Inf/negative/bool/garbage)
        never echo raw: a NaN cap never alerts, an Inf cap is
        unlimited wearing a cap's clothes.
        """
        raw = cfg.get("spend_cap")
        if raw is None:
            return None, False
        # cap-check-c: delegate to the cap authority; an evil
        # float subclass hook used to forge the stored cap.
        from src.common.key_value import judged_spend_cap

        cap = judged_spend_cap(raw)
        return (cap, False) if cap is not None else (None, True)

    def balance_config(self, provider: str) -> Dict[str, Any]:
        judged = provider_or_none(provider)
        balance = self._load().get("balance")
        cfg = balance.get(judged) if judged is not None \
            and isinstance(balance, dict) else None
        cfg = balance_cfg_or_empty(cfg)
        cap, cap_invalid = self._stored_cap(cfg)
        return {
            "provider": judged or "",
            # Stored/legacy bad ratios fall back to the default alert
            # point instead of crashing or never alerting.
            "alert_ratio": ratio_or_default(
                cfg.get("alert_ratio"), DEFAULT_ALERT_RATIO),
            "spend_cap": cap,
            "spend_cap_invalid": cap_invalid,
            "auto_recharge": parse_bool(cfg.get("auto_recharge", False)),
        }

    def set_balance_config(self, provider: str, *, alert_ratio: Optional[float] = None,
                           spend_cap: Optional[float] = None,
                           auto_recharge: Optional[bool] = None) -> Dict[str, Any]:
        judged = provider_or_none(provider)
        if judged is None:
            raise ValueError("provider is invalid")

        def fn(data: Dict[str, Any]) -> Dict[str, Any]:
            balance = self._map(data, "balance")
            # Stored extras (secret keys, garbage-typed values)
            # never survive an update.
            cfg = balance_cfg_or_empty(balance.get(judged))
            if alert_ratio is not None:
                ratio = unit_ratio(alert_ratio)
                if ratio is None:
                    raise ValueError(
                        "alert_ratio must be a finite ratio in [0, 1]")
                cfg["alert_ratio"] = ratio
            if spend_cap is not None:
                from src.common.money_amount import finite_nonnegative
                cap = finite_nonnegative(spend_cap)
                if cap is None:
                    raise ValueError(
                        "spend_cap must be finite and >= 0")
                cfg["spend_cap"] = cap
            if auto_recharge is not None:
                if not isinstance(auto_recharge, bool):
                    raise ValueError("auto_recharge must be a boolean")
                cfg["auto_recharge"] = auto_recharge
            if alert_ratio is None and "alert_ratio" in cfg \
                    and unit_ratio(cfg.get("alert_ratio")) is None:
                # Updating another field must not preserve a
                # poisoned stored ratio either.
                cfg.pop("alert_ratio", None)
            if spend_cap is None:
                # Updating another field must not preserve a
                # poisoned stored cap (same calibre as ratio).
                stored_cap, cap_invalid = self._stored_cap(cfg)
                if cap_invalid:
                    cfg.pop("spend_cap", None)
                elif stored_cap is not None:
                    cfg["spend_cap"] = stored_cap
            balance[judged] = cfg
            # _mutate saves after fn returns; reading balance_config
            # here would return the pre-write file (stale defaults).
            cap, cap_invalid = self._stored_cap(cfg)
            return {
                "provider": judged,
                "alert_ratio": ratio_or_default(
                    cfg.get("alert_ratio"), DEFAULT_ALERT_RATIO),
                "spend_cap": cap,
                "spend_cap_invalid": cap_invalid,
                "auto_recharge": parse_bool(cfg.get("auto_recharge", False)),
            }
        return self._mutate(fn)

    def balance_providers(self) -> List[str]:
        return judged_name_list(self._load().get("balance"), "provider")

    # chaos drill reports (backend-D) -----------------------------------
    # 演练报告只进本单账本（同一 JSON 状态文件），不另建第二账本。
    def record_chaos_drill(self, report: Dict[str, Any]) -> Dict[str, Any]:
        # chaos-check: only the exact emitted report shape enters
        # the ledger (judged deep copy); fake/secret/garbage
        # reports are refused before any write.
        from src.common.simulation_value import (
            chaos_report_or_none, judged_chaos_history)
        judged = chaos_report_or_none(report)
        if judged is None:
            raise ValueError("chaos drill report shape is invalid")

        def fn(data: Dict[str, Any]) -> Dict[str, Any]:
            history = judged_chaos_history(data.get("chaos_drills"))
            # simulation-check-b: replaying one report replaces
            # its row, never stores a duplicate.
            # chaos-check-c: retention is by finished_at through
            # the sole history judge; recording an old replay
            # into a full ledger evicted a newer drill before.
            data["chaos_drills"] = judged_chaos_history(
                [*history, judged])
            return chaos_report_or_none(judged)
        return self._mutate(fn)

    def last_chaos_drill(self) -> Optional[Dict[str, Any]]:
        from src.common.simulation_value import judged_chaos_history
        history = judged_chaos_history(self._load().get("chaos_drills"))
        return history[-1] if history else None

    def chaos_drill_count(self) -> int:
        from src.common.simulation_value import judged_chaos_history
        return len(judged_chaos_history(
            self._load().get("chaos_drills")))

    # self-heal incidents (fault-selfheal) ------------------------------
    # 自愈事故只进本单账本，不另建第二账本。
    def record_self_heal(self, incident: Dict[str, Any]) -> Dict[str, Any]:
        judged = self_heal_report_or_none(incident)
        if judged is None:
            raise ValueError("self-heal report shape is invalid")

        def fn(data: Dict[str, Any]) -> Dict[str, Any]:
            history = judged_self_heal_history(
                data.get("self_heal_incidents"))
            history.append(judged)
            data["self_heal_incidents"] = history[-50:]
            return self_heal_report_or_none(judged)
        return self._mutate(fn)

    def last_self_heal(self) -> Optional[Dict[str, Any]]:
        history = judged_self_heal_history(
            self._load().get("self_heal_incidents"))
        return history[-1] if history else None

    def self_heal_count(self) -> int:
        return len(judged_self_heal_history(
            self._load().get("self_heal_incidents")))

    # lock (A5) ---------------------------------------------------------
    def lock_record(self) -> Dict[str, Any]:
        state = self._load_state()
        if state is None:
            # Present-but-corrupt state fails closed: locked.
            return {
                "locked": True,
                "password_set": False,
                "unlock_cooldown_seconds": 0,
                "fingerprint_hook": "platform_hook_only_not_connected",
                "fingerprint_enrolled": False,
            }
        rec = state.get("lock")
        if not isinstance(rec, dict):
            rec = {}
        raw_until = rec.get("cooldown_until")
        until = float(raw_until) if isinstance(raw_until, (int, float)) \
            and not isinstance(raw_until, bool) else 0.0
        import math
        if not math.isfinite(until):
            until = 0.0
        cooldown = max(0.0, until - time.time())
        return {
            "locked": stored_flag(rec.get("locked"), garbage=True)
            if "locked" in rec else False,
            "password_set": isinstance(rec.get("hash"), str) and bool(rec["hash"]),
            "unlock_cooldown_seconds": int(cooldown + 0.999) if cooldown else 0,
            # Fingerprint: platform hook only. No real hardware is wired;
            # this is stated honestly wherever the status is surfaced.
            "fingerprint_hook": "platform_hook_only_not_connected",
            "fingerprint_enrolled": False,
        }

    def note_unlock_failure(self) -> float:
        """Count a failed unlock; returns cooldown seconds now in force.

        Five consecutive failures start a 60s cooldown during which
        even the correct password is refused (brute-force brake on a
        >=6-char credential). Persisted with the lock record so a
        gateway restart does not reset the brake."""
        def fn(data: Dict[str, Any]) -> float:
            raw = data.get("lock")
            rec = dict(raw) if isinstance(raw, dict) else {}
            raw_fails = rec.get("unlock_fails")
            fails = (raw_fails if type(raw_fails) is int and 0 <= raw_fails <= 1000
                     else 0) + 1
            rec["unlock_fails"] = fails
            if fails >= UNLOCK_FAIL_LIMIT:
                rec["cooldown_until"] = time.time() + UNLOCK_COOLDOWN_SECONDS
            data["lock"] = rec
            raw_until = rec.get("cooldown_until")
            until = float(raw_until) if isinstance(raw_until, (int, float)) \
                and not isinstance(raw_until, bool) else 0.0
            return max(0.0, until - time.time())
        return float(self._mutate(fn))

    def reset_unlock_failures(self) -> None:
        def fn(data: Dict[str, Any]) -> None:
            raw = data.get("lock")
            rec = dict(raw) if isinstance(raw, dict) else {}
            rec.pop("unlock_fails", None)
            rec.pop("cooldown_until", None)
            data["lock"] = rec
        self._mutate(fn)

    def verify_password(self, password: str) -> bool:
        if not isinstance(password, str) or not password:
            return False
        rec = self._load().get("lock")
        if not isinstance(rec, dict) or not isinstance(rec.get("hash"), str) \
                or not rec["hash"]:
            return False
        try:
            salt = bytes.fromhex(str(rec.get("salt") or ""))
        except ValueError:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 120_000,
        ).hex()
        return secrets.compare_digest(
            digest.encode("utf-8"), str(rec.get("hash")).encode("utf-8"))

    def clear_legacy_password(self) -> None:
        """批3迁移：主人凭据接管解锁后清除旧独立锁密码哈希（保留 locked）。"""
        def fn(data: Dict[str, Any]) -> None:
            raw = data.get("lock")
            rec = dict(raw) if isinstance(raw, dict) else {}
            rec.pop("salt", None)
            rec.pop("hash", None)
            data["lock"] = rec
        self._mutate(fn)

    def set_locked(self, locked: bool) -> Dict[str, Any]:
        def fn(data: Dict[str, Any]) -> None:
            raw = data.get("lock")
            rec = dict(raw) if isinstance(raw, dict) else {}
            if not isinstance(locked, bool):
                raise ValueError("locked must be a boolean")
            rec["locked"] = locked
            data["lock"] = rec
        self._mutate(fn)
        return self.lock_record()


_store_singleton: LazySingleton[OpsStateStore] = LazySingleton(
    lambda: OpsStateStore())


def get_ops_store() -> OpsStateStore:
    return _store_singleton.get()


def set_ops_store(store: Optional[OpsStateStore]) -> None:
    _store_singleton.set(store)


# ---------------------------------------------------------------------------
# Default (real) data sources -- every one is best-effort and honest
# ---------------------------------------------------------------------------

def _default_pump_status() -> Dict[str, Any]:
    try:
        from src.ai.resident_pump import get_pump_status

        return get_pump_status()
    except Exception:  # noqa: BLE001
        return {"pumps": {}, "counts": {"running": 0, "suspended": 0, "stopped": 0}}


def _default_usage_rows() -> List[Dict[str, Any]]:
    try:
        from src.gateway.account_usage import usage_events

        result = usage_events("", include_callers=True, owners=None, limit=200)
        rows = list(result.get("events") or [])
        # usage_events caps a page at 200; the ops plane only needs
        # recent rows for today/weekly windows, which this covers in
        # practice; totals for layer-0 use the summary path below.
        # Cost-anomaly scans must NOT use this truncated window
        # (see _cost_anomaly_usage_rows).
        return rows
    except Exception:  # noqa: BLE001
        logger.warning("ops: usage rows unavailable", exc_info=True)
        return []


def _cost_anomaly_usage_rows(
    *, days: int = 30, cap: int = 10000,
) -> Any:
    """Full recent usage window for cost-anomaly scans.

    The 200-row ops window starved the scan: with more than a
    couple of active bots no per-bot daily series reached
    MIN_DAYS, so spikes were structurally undetectable. Page
    through ``usage_events`` (200/page) over the last ``days``
    UTC days instead; hitting ``cap`` is reported as truncated
    so the scan tier degrades instead of reading ready.
    Returns ``(rows, truncated)``; ledger failure raises
    (fail-closed: no fabricated empty scan).
    """
    from src.gateway.account_usage import usage_events

    since = (
        datetime.now(timezone.utc).date() - timedelta(days=max(1, days) - 1)
    ).isoformat()
    rows: List[Dict[str, Any]] = []
    offset = 0
    while len(rows) <= cap:
        result = usage_events(
            "", include_callers=True, owners=None,
            since=since, limit=200, offset=offset)
        page = list(result.get("events") or [])
        rows.extend(page)
        if len(page) < 200:
            return rows, False
        offset += len(page)
    return rows[:cap], True


def _default_bots() -> List[Dict[str, Any]]:
    bots: Dict[str, Dict[str, Any]] = {}
    try:
        from src.ai.employee_store import EmployeeStore

        store = EmployeeStore()
        for name in store.list_employees():
            emp = store.load(name)
            if emp is None:
                continue
            bots[str(name)] = {
                "bot_id": str(name),
                "name": str(getattr(emp, "name", name)),
                "probation": getattr(emp, "probation", None),
            }
    except Exception:  # noqa: BLE001
        logger.warning("ops: employee list unavailable", exc_info=True)
    return [bots[key] for key in sorted(bots)]


def _default_pending() -> Dict[str, List[Dict[str, Any]]]:
    pending: Dict[str, List[Dict[str, Any]]] = {
        "workflow": [], "gate": [], "probation": [],
    }
    try:
        from src.workflow.store import get_workflow_store

        for item in get_workflow_store().list_approvals(
            status="pending", owners=None, limit=200
        ):
            pending["workflow"].append({
                "id": str(item.get("id") or item.get("approval_id") or ""),
                "kind": "workflow", "title": str(item.get("title") or item.get("name") or ""),
                "bot_id": str(item.get("owner_account_id") or ""),
            })
    except Exception:  # noqa: BLE001
        logger.warning("ops: workflow approvals unavailable", exc_info=True)
    try:
        from src.ai.probation import get_default_gate

        for req in get_default_gate().workflow.pending():
            entry = {
                "id": str(getattr(req, "id", "")),
                "kind": "gate", "title": str(getattr(req, "subject", "") or ""),
                "bot_id": str(getattr(req, "requester", "") or ""),
            }
            pending["gate"].append(entry)
            pending["probation"].append(dict(entry, kind="probation"))
    except Exception:  # noqa: BLE001
        logger.warning("ops: gate approvals unavailable", exc_info=True)
    return pending


def _default_audit_events(limit: int = 500) -> List[Dict[str, Any]]:
    try:
        from src.kernels.audit import audit_query

        return list(audit_query(reverse=True, limit=limit))
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------------------
# Ops overview judgement adapter (dual-engine fifty-sixth A): the
# layer-0 four-number and inbox de-duplication judgement lives ONLY
# in the TS core sidecar/src/ops-overview.ts; this module keeps the
# data sources and item id/title/bot id as single truth and passes
# typed facts only (numeric value facts, is-today booleans, system
# outcome/event-type strings, bucket counts, identity-encoded id
# codes) -- never an item id, title, bot id or credential. Core
# unavailable fails closed (raises); no verdict is fabricated and
# no Python fallback judgement runs.
# ---------------------------------------------------------------------------


def _overview_int_from_decimal(text: str) -> int:
    sign = -1 if text.startswith("-") else 1
    digits = text.lstrip("+-").lstrip("0") or "0"
    value = 0
    for start in range(0, len(digits), 9):
        chunk = digits[start:start + 9]
        value = value * (10 ** len(chunk)) + int(chunk)
    return sign * value


def _overview_fact(value: Any) -> Dict[str, Any]:
    """Shape conversion: Python value -> typed fact, no judgement.

    Exact types only, bounded payloads (dashboard/push
    precedent): evil subclass hooks never run, giant
    int/string payloads read "other" for the TS core to
    refuse fail-closed instead of echoing across IPC.
    """
    import math

    if value is None:
        return {"kind": "null", "value": None, "truthy": False}
    if type(value) is bool:
        return {"kind": "bool", "value": value, "truthy": value}
    if type(value) is int:
        if abs(value) > 10 ** 40:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "int", "value": _overview_decimal_of_int(value),
                "truthy": value != 0}
    if type(value) is float:
        if math.isfinite(value):
            payload: Any = value
        else:
            payload = "nan" if math.isnan(value) else (
                "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": payload, "truthy": value != 0.0}
    if type(value) is str:
        if len(value) > 256:
            return {"kind": "other", "value": None,
                    "truthy": bool(value)}
        return {"kind": "string", "value": value, "truthy": bool(value)}
    if type(value) in (bytes, bytearray):
        if len(value) > 256:
            return {"kind": "other", "value": None, "truthy": True}
        return {"kind": "bytes", "value": bytes(value).decode("latin-1"),
                "truthy": bool(value)}
    if type(value) in (list, tuple, dict, set, frozenset):
        return {"kind": "other", "value": None,
                "truthy": len(value) > 0}
    return {"kind": "other", "value": None, "truthy": True}


def _overview_call(method: str, params: Dict[str, Any]) -> Any:
    from src.dual_engine.ops_overview import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, params)


# ---------------------------------------------------------------------------
# 1. Layer-0 four numbers -- payload has EXACTLY these four keys
# ---------------------------------------------------------------------------

LAYER0_KEYS = frozenset({
    "running_bots", "today_outputs", "today_tokens", "pending_approvals",
})


def layer0(*, pump_status: Optional[Dict[str, Any]] = None,
           usage_rows: Optional[List[Dict[str, Any]]] = None,
           pending: Optional[Dict[str, List[Dict[str, Any]]]] = None,
           audit_events: Optional[List[Dict[str, Any]]] = None,
           day: Optional[date] = None) -> Dict[str, Any]:
    day = day or _today()
    pumps = pump_status if pump_status is not None else _default_pump_status()
    running = (pumps.get("counts") or {}).get("running")
    rows = usage_rows if usage_rows is not None else _default_usage_rows()
    row_facts = [{
        "is_today": _row_day(row) == day.isoformat(),
        "total": _overview_fact(row.get("total_tokens")),
        "tokens_in": _overview_fact(row.get("tokens_in")),
        "tokens_out": _overview_fact(row.get("tokens_out")),
    } for row in rows]
    events = audit_events if audit_events is not None else _default_audit_events()
    event_facts = []
    for event in events:
        try:
            event_day = datetime.fromtimestamp(
                float(event.get("timestamp")), tz=timezone.utc).date()
            is_today = event_day == day
        except Exception:  # noqa: BLE001
            is_today = False
        outcome = event.get("outcome")
        event_type = event.get("event_type")
        event_facts.append({
            "is_today": is_today,
            "outcome": outcome if isinstance(outcome, str) else "",
            "event_type": event_type if isinstance(event_type, str) else "",
        })
    pend = pending if pending is not None else _default_pending()
    counts = {kind: (len(pend[kind]) if kind in pend else 0)
              for kind in ("workflow", "gate", "probation")}
    verdict = _overview_call("layer0", {
        "running": _overview_fact(running),
        "rows": row_facts,
        "events": event_facts,
        "pending_counts": counts,
    })
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError}.get(error, ValueError)(
                   f"layer0 numeric conversion failed: {error}")
    return {key: _overview_int_from_decimal(str(verdict[key]))
            for key in ("running_bots", "today_outputs", "today_tokens",
                        "pending_approvals")}


# ---------------------------------------------------------------------------
# 2. Fleet / inbox / unit cost / routing / control
# ---------------------------------------------------------------------------

# Fleet-view judgement sole authority is the TS core
# sidecar/src/ops-fleet.ts (dual66 A): this adapter only
# identity-encodes str() forms to codes with truthiness
# facts, asks the core for the judged bot_id codes (so
# pump/store lookups key on the judged id), then passes
# the looked-up paused/taken-over/probation facts back
# for the row verdicts, so no bot id, bot name, pump
# state text, probation level/pending value, current
# item id or credential crosses IPC. Core unavailable
# fails closed (raises); no Python fallback judgement
# runs and no fleet view is fabricated. Bot/pump/store/
# probation reads and row rendering stay Python.

def fleet_view(*, bots: Optional[List[Dict[str, Any]]] = None,
               pump_status: Optional[Dict[str, Any]] = None,
               store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    from itertools import islice

    from src.common.report_value import (
        _squashed, judged_report_identity, report_count,
        report_text)
    from src.dual_engine.ops_fleet import GLOBAL_SPACE, default_client

    store = store or get_ops_store()
    # fleet-check: case-shadow bots double-counted, secret/
    # container name and current-item rode, probation counts
    # rode raw, and a tampered verdict count fabricated the
    # fleet size.  Identities/counts judge by the report
    # authority; fallback/state judgement stays the TS core.
    raw_pumps = (pump_status if pump_status is not None
                 else _default_pump_status())
    raw_pumps = raw_pumps.get("pumps") \
        if type(raw_pumps) is dict else None
    pumps: dict[str, Dict[str, Any]] = {}
    pump_seen: set = set()
    if type(raw_pumps) is dict:
        for raw_key, raw_row in islice(raw_pumps.items(), 100000):
            key = judged_report_identity(raw_key)
            if not key or type(raw_row) is not dict \
                    or _squashed(key) in pump_seen:
                continue
            pump_seen.add(_squashed(key))
            pumps[key] = {
                "state": judged_report_identity(
                    raw_row.get("state")),
                "current_item_id": judged_report_identity(
                    raw_row.get("current_item_id")) or None,
            }
            if len(pumps) >= 10000:
                break
    raw_bots = bots if bots is not None else _default_bots()
    bot_rows: list[Dict[str, Any]] = []
    seen: set = set()
    if type(raw_bots) in (list, tuple):
        for raw in islice(raw_bots, 100000):
            if type(raw) is not dict:
                continue
            bot = {
                **raw,
                "bot_id": judged_report_identity(
                    raw.get("bot_id")),
                "name": report_text(raw.get("name")),
            }
            key = _squashed(bot["bot_id"] or bot["name"])
            if key in seen:
                continue
            seen.add(key)
            bot_rows.append(bot)
            if len(bot_rows) >= 10000:
                break
    codes: dict[str, int] = {}
    texts: list[str] = []

    def code_of(text: str) -> int:
        if text not in codes:
            codes[text] = len(texts)
            texts.append(text)
        return codes[text]

    def fact(value: Any) -> dict[str, Any]:
        """Shape conversion: truthiness + judged-text code."""
        text = value if type(value) is str else ""
        if not text:
            return {"truthy": False, "code": None}
        return {"truthy": True, "code": code_of(text)}

    empty_code = code_of("")
    paused_code = code_of("paused")
    idle_code = code_of("idle")
    promoted_code = code_of("promoted")
    encoded = [{"id": fact(bot.get("bot_id")), "name": fact(bot.get("name"))}
               for bot in bot_rows]
    ids = default_client().call("fleet_ids", GLOBAL_SPACE, {
        "bots": encoded, "empty_code": empty_code,
    })
    bot_id_codes = ids.get("bot_id_codes") \
        if type(ids) is dict else None
    if type(bot_id_codes) is not list \
            or len(bot_id_codes) != len(bot_rows) or any(
            type(code) is not int or not 0 <= code < len(texts)
            or texts[code] not in (bot["bot_id"], bot["name"], "")
            for bot, code in zip(bot_rows, bot_id_codes)):
        raise RuntimeError("ops fleet core verdict invalid")
    facts: list[dict[str, Any]] = []
    passthrough: list[dict[str, Any]] = []
    for bot, bot_id_code in zip(bot_rows, bot_id_codes, strict=True):
        bot_id = texts[bot_id_code]
        probation: dict[str, Any] = {}
        probation_error = False
        try:
            from src.ai.probation import probation_state

            judged = probation_state(bot)
            if type(judged) is not dict:
                raise TypeError("probation state shape")
            probation = {
                "state": judged_report_identity(judged.get("state")),
                "level": report_count(judged.get("level")),
                "pending_approvals": report_count(
                    judged.get("pending_approvals")),
            }
        except Exception:  # noqa: BLE001
            probation_error = True
        pump = next(
            (row for name, row in pumps.items()
             if _squashed(name) == _squashed(bot_id)), {})
        facts.append({
            "bot_id_code": bot_id_code,
            "name": fact(bot.get("name")),
            "pump_state": fact(pump.get("state")),
            "paused": store.is_paused(bot_id) is True,
            "taken_over": store.takeover_of(bot_id) is not None,
            "probation_state": fact(probation.get("state")),
            "probation_error": probation_error,
        })
        passthrough.append({"probation": probation, "pump": pump})
    verdict = default_client().call("fleet_rows", GLOBAL_SPACE, {
        "rows": facts,
        "paused_code": paused_code,
        "idle_code": idle_code,
        "promoted_code": promoted_code,
    })
    rows = verdict.get("rows") if type(verdict) is dict else None
    if type(rows) is not list or len(rows) != len(bot_rows) \
            or verdict.get("count") != len(bot_rows) or any(
            type(row) is not dict or set(row) != {
                "name_code", "state_code", "probation_state_code",
                "level_from_probation", "pending_from_probation",
                "paused", "taken_over"}
            or any(type(row[key]) is not int
                   or not 0 <= row[key] < len(texts)
                   for key in ("name_code", "state_code",
                               "probation_state_code"))
            or any(type(row[key]) is not bool
                   for key in ("level_from_probation",
                               "pending_from_probation",
                               "paused", "taken_over"))
            for row in rows):
        raise RuntimeError("ops fleet core verdict invalid")
    items: list[dict[str, Any]] = []
    for bot_id_code, row, extra in zip(bot_id_codes, rows,
                                       passthrough, strict=True):
        probation = extra["probation"]
        pump = extra["pump"]
        items.append({
            "bot_id": texts[bot_id_code],
            "name": texts[row["name_code"]],
            "state": texts[row["state_code"]],
            "probation_state": texts[row["probation_state_code"]],
            "probation_level": (probation.get("level")
                                if row["level_from_probation"] else None),
            "pending_approvals": (probation.get("pending_approvals", 0)
                                  if row["pending_from_probation"] else 0),
            "paused": row["paused"],
            "taken_over": row["taken_over"],
            "current_item_id": pump.get("current_item_id"),
        })
    return {"bots": items, "count": len(items)}


def inbox_view(*, pending: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> Dict[str, Any]:
    pend = pending if pending is not None else _default_pending()
    flat: List[Dict[str, Any]] = []
    entries: List[Dict[str, Any]] = []
    codes: Dict[str, int] = {}
    for kind in ("workflow", "gate", "probation"):
        for entry in pend.get(kind) or []:
            item = {
                "id": str(entry.get("id") or ""), "kind": kind,
                "title": str(entry.get("title") or ""),
                "bot_id": str(entry.get("bot_id") or ""),
                "read_only": True,
            }
            if item["id"] not in codes:
                codes[item["id"]] = len(codes)
            entries.append({"kind": kind, "id_code": codes[item["id"]]})
            flat.append(item)
    verdict = _overview_call("inbox", {"entries": entries})
    items = [flat[index] for index in verdict["kept"]]
    return {"items": items, "count": len(items), "read_only": True}


# ---------------------------------------------------------------------------
# Token report judgement adapter (dual-engine thirtieth A): the
# aggregation / waste-point / ranking judgement lives ONLY in the TS
# core sidecar/src/ops-token-report.ts; this module keeps the usage
# rows as single truth and identity-encodes Bot/model names to
# integer codes (first-appearance order, plus Bot sort rank) and day
# strings to lexicographic ranks, so only codes, ranks and numeric
# facts cross IPC -- never a name, user content or a credential.
# Core unavailable fails closed (raises); no report is fabricated
# and no Python fallback judgement runs.
# ---------------------------------------------------------------------------

def _ops_report_call(method: str, rows: List[Dict[str, Any]],
                     *, start_day: str = "", end_day: str = "") -> Any:
    from src.common.descriptive_stats import numeric_element_fact
    from src.dual_engine.ops_token_report import GLOBAL_SPACE, default_client

    bots: Dict[str, int] = {}
    models: Dict[str, int] = {}
    bot_names: List[str] = []
    model_names: List[str] = []
    days = sorted({_row_day(r) for r in rows} | {start_day, end_day})
    day_rank = {day: i for i, day in enumerate(days)}
    facts = []
    for row in rows:
        bot = str(row.get("actor") or "")
        model = str(row.get("model") or "")
        if bot not in bots:
            bots[bot] = len(bot_names)
            bot_names.append(bot)
        if model not in models:
            models[model] = len(model_names)
            model_names.append(model)
        facts.append({
            "bot": bots[bot], "model": models[model],
            "day_rank": day_rank[_row_day(row)],
            "total_tokens": numeric_element_fact(
                row.get("total_tokens"), include_repr=False),
            "tokens_in": numeric_element_fact(
                row.get("tokens_in"), include_repr=False),
            "tokens_out": numeric_element_fact(
                row.get("tokens_out"), include_repr=False),
            "cost": numeric_element_fact(
                row.get("cost"), include_repr=False),
            "estimated": bool(row.get("estimated")),
        })
    bot_sort_rank = {name: i for i, name in enumerate(sorted(bot_names))}
    for fact in facts:
        fact["bot_rank"] = bot_sort_rank[bot_names[fact["bot"]]]
    params: Dict[str, Any] = {"rows": facts}
    if method == "weekly":
        params["start_rank"] = day_rank[start_day]
        params["end_rank"] = day_rank[end_day]
    result = default_client().call(method, GLOBAL_SPACE, params)
    return result, bot_names, model_names


def _unit_items_out(items: List[Dict[str, Any]],
                    bot_names: List[str]) -> List[Dict[str, Any]]:
    return [{
        "bot_id": bot_names[item["bot"]],
        "outputs": item["outputs"],
        "total_tokens": item["total_tokens"],
        "cost": item["cost"],
        "cost_complete": item["cost_complete"],
        "tokens_per_output": item["tokens_per_output"],
        "cost_per_output": item["cost_per_output"],
    } for item in items]


def unit_cost_view(*, usage_rows: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    rows = usage_rows if usage_rows is not None else _default_usage_rows()
    result, bot_names, _ = _ops_report_call("unit_cost", rows)
    items = _unit_items_out(result["items"], bot_names)
    return {"items": items, "count": len(items)}


def routing_view(*, key_statuses: Optional[List[Dict[str, Any]]] = None,
                 router_enabled: Optional[bool] = None) -> Dict[str, Any]:
    """V9 routing status. Keys: status fields only -- Key material and
    even masked fragments are stripped here as a second line of defence."""
    if router_enabled is None:
        try:
            from src.ai.model_router import _router_enabled

            router_enabled = bool(_router_enabled())
        except Exception:  # noqa: BLE001
            router_enabled = False
    statuses = key_statuses
    if statuses is None:
        statuses = []
        try:
            from src.ai.key_limits import key_status_payload
            from src.ai.model_config import get_model_config_store

            for config in get_model_config_store().list_configs():
                statuses.append(key_status_payload(config))
        except Exception:  # noqa: BLE001
            logger.warning("ops: key statuses unavailable", exc_info=True)
    safe_keys = []
    for status in statuses:
        safe_keys.append({
            "id": status.get("id"), "name": status.get("name"),
            "provider": status.get("provider") or status.get("vendor"),
            "model": status.get("model"), "enabled": status.get("enabled"),
            "key_present": status.get("key_present"),
            "validity": status.get("validity"),
            "limit_status": status.get("limit_status"),
            "spend_cap": status.get("spend_cap"),
            "last_used_at": status.get("last_used_at"),
        })
    return {"router_enabled": bool(router_enabled), "keys": safe_keys}


def control_bot(bot_id: str, action: str, *, actor: str = "owner",
                amount: Optional[float] = None,
                store: Optional[OpsStateStore] = None,
                pumps: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """One-click control delegating to existing mechanisms.

    pause/resume: resident pump stop/start when a pump is registered;
    otherwise the ops paused-flag (checked by dispatch via
    is_dispatch_blocked). add_budget: delegates to the employee budget
    store (src.ai.budget.set_employee_budget). Every action is audited.
    """
    store = store or get_ops_store()
    bot_id = OpsStateStore._bot_id(bot_id)
    judged_action = control_action_or_none(action)
    if judged_action is None:
        raise ValueError("unknown control action")
    action = judged_action
    if amount is not None:
        from src.common.money_amount import finite_positive
        if finite_positive(amount) is None:
            raise ValueError("amount must be a positive finite number")
    actor = owner_actor_or_empty(actor)
    result: Dict[str, Any] = {"bot_id": bot_id, "action": action}
    if action == "pause":
        store.set_paused(bot_id, True, actor)
        pump = (pumps or _live_pumps()).get(bot_id)
        if pump is not None:
            try:
                import asyncio

                asyncio.get_event_loop().create_task(pump.stop())
                result["delegated_to"] = "resident_pump.stop"
            except Exception:  # noqa: BLE001
                result["delegated_to"] = "ops_paused_flag"
        else:
            result["delegated_to"] = "ops_paused_flag"
        result["paused"] = True
    elif action == "resume":
        store.set_paused(bot_id, False, actor)
        result["delegated_to"] = "ops_paused_flag"
        result["paused"] = False
    elif action == "add_budget":
        from src.common.money_amount import finite_positive
        if finite_positive(amount) is None:
            raise ValueError("add_budget requires a positive amount")
        from src.ai.budget import get_employee_budget, set_employee_budget

        current = get_employee_budget(bot_id)
        policy = dict(current.get("policy") or {})
        current_cap = policy.get("cost_cap") or policy.get("max_cost") or 0
        new_cap = float(current_cap or 0) + float(amount)
        patch = {"cost_cap": new_cap}
        try:
            view = set_employee_budget(bot_id, patch)
        except Exception:
            # Budget policy field names vary by version; fall back to a
            # token-cap patch shape the store normaliser accepts.
            view = set_employee_budget(bot_id, {"max_cost": new_cap})
        result["delegated_to"] = "employee_budget.set_employee_budget"
        result["budget"] = view
    else:
        raise ValueError("unknown control action")
    _audit(f"ops.control.{action}", actor, bot_id=bot_id, amount=amount)
    if action in ("pause", "resume"):
        from ..avatar_state_adapters import (
            notify_agent_paused,
            notify_agent_resumed,
        )

        (notify_agent_paused if action == "pause"
         else notify_agent_resumed)(bot_id)
    return result


def _live_pumps() -> Dict[str, Any]:
    try:
        from src.ai.resident_pump import PUMPS

        return dict(PUMPS)
    except Exception:  # noqa: BLE001
        return {}


# ---------------------------------------------------------------------------
# 3. A2 balance / quota low-water alerts (warn + flag only, never recharge)
# ---------------------------------------------------------------------------
# The aggregation / ratio / threshold judgement lives ONLY in the TS
# core sidecar/src/balance-alerts.ts (IPC ops.balance_alerts,
# global_legacy bucket, dual-engine fifty-eighth batch A); this
# section is the adapter -- the ops state store, usage rows and
# provider names stay Python single truth, provider names are
# identity-encoded to integer codes with sort ranks and only typed
# numeric facts cross IPC, never a provider name or credential.
# Core unavailable fails closed (call raises); no alert verdict is
# fabricated and no Python fallback judgement runs.

def balance_alerts(*, store: Optional[OpsStateStore] = None,
                   spends: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, Any]:
    from src.dual_engine.balance_alerts import GLOBAL_SPACE, default_client

    store = store or get_ops_store()
    configured_names = list(store.balance_providers())
    names: List[str] = []
    codes: Dict[str, int] = {}

    def code_of(name: str) -> int:
        if name not in codes:
            codes[name] = len(names)
            names.append(name)
        return codes[name]

    for name in configured_names:
        code_of(name)
    row_facts: list[dict[str, Any]] = []
    spend_facts: List[Dict[str, Any]] = []
    local_spend: Dict[int, Any] = {}
    if spends is None:
        mode = "rows"
        try:
            for row in _default_usage_rows():
                provider = str(row.get("provider") or row.get("model")
                               or "unknown")
                row_facts.append({
                    "code": code_of(provider),
                    "cost": _overview_fact(row.get("cost")),
                })
        except Exception:  # noqa: BLE001 - old aggregation failure shape
            row_facts = []
    else:
        mode = "spends"
        for provider, raw_spend in dict(spends or {}).items():
            spend = raw_spend or {}
            cost = spend.get("cost")
            code = code_of(provider)
            local_spend[code] = cost
            spend_facts.append({
                "code": code,
                "cost": _overview_fact(cost),
                "cost_complete_truthy": bool(
                    spend.get("cost_complete", True)),
            })
    rank = {name: index for index, name in enumerate(sorted(names))}
    for fact in row_facts + spend_facts:
        fact["rank"] = rank[names[fact["code"]]]
    configured_facts: List[Dict[str, Any]] = []
    local_cap: Dict[int, Any] = {}
    for name in configured_names:
        cfg = store.balance_config(name)
        code = codes[name]
        local_cap[code] = cfg.get("spend_cap")
        configured_facts.append({
            "code": code,
            "rank": rank[name],
            "alert_ratio": _overview_fact(cfg["alert_ratio"]),
            "spend_cap": _overview_fact(cfg.get("spend_cap")),
            "auto_recharge": bool(cfg["auto_recharge"]),
        })
    verdict = default_client().call("judge", GLOBAL_SPACE, {
        "mode": mode,
        "rows": row_facts,
        "spends": spend_facts,
        "configured": configured_facts,
    })
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError}.get(error, ValueError)(
                   f"balance alerts numeric conversion failed: {error}")
    items: List[Dict[str, Any]] = []
    for item in verdict["items"]:
        code = item["code"]
        if item["spend_source"] == "aggregated":
            spend_value: Any = float(item["spend"])
        elif item["spend_source"] == "provided":
            spend_value = local_spend.get(code)
        else:
            spend_value = None
        items.append({
            "provider": names[code],
            "spend": spend_value,
            "spend_cap": local_cap.get(code),
            "used_ratio": (float(item["used_ratio"])
                           if item["used_ratio"] is not None else None),
            "alert_ratio": float(item["alert_ratio"]),
            "alert": item["alert"],
            "pricing_status": item["pricing_status"],
            # Auto top-up is a flag only: this plane never recharges.
            "auto_recharge": item["auto_recharge"],
            "auto_recharge_executed": item["auto_recharge_executed"],
        })
    return {"items": items, "count": verdict["count"],
            "alerting": verdict["alerting"]}


# ---------------------------------------------------------------------------
# 4. A3 ledger drilldown + export
# ---------------------------------------------------------------------------

_DRILL_FIELDS = ("actor", "model", "key_id", "session_id", "correlation_id",
                 "route_grade", "created_at", "tokens_in", "tokens_out",
                 "total_tokens", "cost", "pricing_status")


def _drill_int_fact(value: Any) -> dict[str, Any]:
    """Shape conversion: int(value) outcome fact, no judgement.

    Which outcome applies (truthy total vs in/out fallback,
    limit after a kept row) is judged only in the TS core.
    Shape judgement (exact types, magnitude bound, no
    object hooks) is ledger_value's (ledger-check-d).
    """
    from src.common.ledger_value import drill_int_fact

    return drill_int_fact(value)


def drilldown(*, usage_rows: Optional[List[Dict[str, Any]]] = None,
              bot: Optional[str] = None, task: Optional[str] = None,
              model: Optional[str] = None, key_id: Optional[str] = None,
              since: Optional[str] = None, until: Optional[str] = None,
              limit: int = 200) -> Dict[str, Any]:
    # Drilldown judgement sole authority is the TS core
    # sidecar/src/ledger-drilldown.ts (dual63 A): this adapter
    # only identity-encodes actor/session/correlation/model/
    # key strings to codes, created-at strings to ranks and
    # token/limit values to int-conversion outcome facts, so
    # no name, id, timestamp or credential crosses IPC. Core
    # unavailable fails closed (raises); no Python fallback
    # judgement runs and no drilldown is fabricated.
    # Python-side shape (rows/identity/fields/filters and
    # the verdict backfill) is judged by the sole authority
    # src/common/ledger_value.py (ledger-check-d): garbage
    # rows refuse before IPC, a container identity never
    # matches its repr filter, secret fields never ride the
    # output, and a tampered verdict (index -1 wrap, count
    # or total not reconciling) fails closed neutral.
    from src.common.ledger_value import (
        drill_field_or_none, drill_rows_or_none,
        drill_text_or_none, drill_truthy,
        drill_verdict_or_none)
    from src.dual_engine.ledger_drilldown import (
        GLOBAL_SPACE, default_client)

    rows = usage_rows if usage_rows is not None \
        else _default_usage_rows()
    row_list = drill_rows_or_none(rows)
    if row_list is None:
        raise ValueError("ledger drilldown rows rejected")
    spaces: dict[str, dict[str, int]] = {
        name: {} for name in ("actor", "task", "model", "key")}
    garbage_code = [0]

    def code_of(space: str, value: Any) -> int:
        # Missing/falsy scalar identity is the empty identity
        # (legacy口径); any other garbage gets a unique
        # negative code that matches no filter and no other
        # garbage field.
        if value is None or value is False \
                or type(value) in (int, float) and value == 0:
            value = ""
        text = drill_text_or_none(value)
        if text is None:
            garbage_code[0] -= 1
            return garbage_code[0]
        codes = spaces[space]
        if text not in codes:
            codes[text] = len(codes)
        return codes[text]

    def filter_fact(value: Any, space: str) -> dict[str, Any]:
        text = drill_text_or_none(value)
        if text is not None:
            return {"truthy": bool(text), "kind": "str",
                    "code": code_of(space, text)}
        return {"truthy": drill_truthy(value),
                "kind": "other", "code": None}

    bot_fact = filter_fact(bot, "actor")
    task_fact = filter_fact(task, "task")
    model_fact = filter_fact(model, "model")
    key_fact = filter_fact(key_id, "key")

    def created_text(row: Any) -> str:
        if type(row) is not dict:
            return ""
        return drill_text_or_none(row.get("created_at")) or ""

    created_texts = {created_text(row) for row in row_list}
    for bound in (since, until):
        text = drill_text_or_none(bound)
        if text is not None:
            created_texts.add(text)
    created_rank = {text: index for index, text in
                    enumerate(sorted(created_texts))}

    def bound_fact(value: Any) -> dict[str, Any]:
        text = drill_text_or_none(value)
        if text is not None:
            return {"truthy": bool(text), "kind": "str",
                    "code": created_rank[text]}
        return {"truthy": drill_truthy(value),
                "kind": "other", "code": None}

    row_facts: list[dict[str, Any]] = []
    for row in row_list:
        if type(row) is not dict:
            row_facts.append({"bad": "row"})
            continue
        row_facts.append({
            "bad": None,
            "actor_code": code_of("actor", row.get("actor")),
            "session_code": code_of(
                "task", row.get("session_id")),
            "correlation_code": code_of(
                "task", row.get("correlation_id")),
            "model_code": code_of("model", row.get("model")),
            "key_code": code_of("key", row.get("key_id")),
            "created_rank": created_rank[created_text(row)],
            "total": _drill_int_fact(row.get("total_tokens")),
            "tokens_in": _drill_int_fact(row.get("tokens_in")),
            "tokens_out": _drill_int_fact(
                row.get("tokens_out")),
        })
    verdict = drill_verdict_or_none(
        default_client().call("judge", GLOBAL_SPACE, {
            "rows": row_facts,
            "bot": bot_fact,
            "task": task_fact,
            "model": model_fact,
            "key_id": key_fact,
            "since": bound_fact(since),
            "until": bound_fact(until),
            "limit": _drill_int_fact(limit),
        }), len(row_list))
    if verdict is None:
        raise ValueError("ledger drilldown verdict rejected")
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}[error](
                   f"ledger drilldown conversion failed: {error}")
    out: list[dict[str, Any]] = []
    for kept in verdict["items"]:
        row = row_list[kept["index"]]
        item = {field: drill_field_or_none(field, row.get(field))
                for field in _DRILL_FIELDS}
        item["total_tokens"] = kept["total_tokens"]
        out.append(item)
    return {"items": out, "count": verdict["count"],
            "total_tokens": verdict["total_tokens"],
            "filters": {
                "bot": drill_text_or_none(bot),
                "task": drill_text_or_none(task),
                "model": drill_text_or_none(model),
                "key_id": drill_text_or_none(key_id),
                "since": drill_text_or_none(since),
                "until": drill_text_or_none(until)}}


# Owner-clean / export-format / batch-merge judgement sole
# authority is the TS core sidecar/src/ops-guard.ts
# (dual65 A): this adapter only identity-encodes payload
# key strings to codes, passes the system format string,
# queue/result counts and the int(max_batch) conversion
# outcome, so no payload key/value, prompt, result or
# credential crosses IPC. Core unavailable fails closed
# (raises); no Python fallback judgement runs and no
# clean verdict, export or batch decision is fabricated.
# Payload/drilldown rendering, the prompt queue and the
# caller stay Python.

def _guard_raise(verdict: dict[str, Any]) -> None:
    # gate-check-c: verdict is judged before this runs, so
    # error is None or a known conversion error name; a
    # container error crashed unhashable / echoed raw before.
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}[error](
                   f"ops guard conversion failed: {error}")


def _guard_verdict(method: str, verdict: Any,
                   facts: dict[str, Any]) -> dict[str, Any]:
    """gate-check-c: verdict backfill judged fail-closed.

    forbidden_entry=-1 wrapped to an innocent key, flush /
    empty / ok "false" read truthy, container format rode
    the export. Only the exact TS shape consistent with
    the staged facts passes; garbage raises neutral.
    """
    from src.common.gate_value import ops_verdict_or_none

    judged = ops_verdict_or_none(method, verdict, facts)
    if judged is None:
        raise ValueError("ops guard verdict rejected")
    _guard_raise(judged)
    return judged


def export_drilldown(fmt: str, **kwargs: Any) -> Dict[str, Any]:
    from src.dual_engine.ops_guard import GLOBAL_SPACE, default_client

    data = drilldown(**kwargs)
    fmt_text = fmt if type(fmt) is str else ""
    verdict = _guard_verdict(
        "export_format",
        default_client().call("export_format", GLOBAL_SPACE, {
            "fmt_text": fmt_text,
        }),
        {"fmt_text": fmt_text})
    if verdict["format"] == "csv":
        # CSV formula injection: model/key/session text starting
        # =,+,-,@ executes on spreadsheet open; judgement sole
        # authority csv_guard (export-check-d).
        from src.common.csv_guard import csv_safe_cell

        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(_DRILL_FIELDS))
        writer.writeheader()
        for item in data["items"]:
            writer.writerow({field: csv_safe_cell(item.get(field))
                             for field in _DRILL_FIELDS})
        return {"format": verdict["format"],
                "content_type": verdict["content_type"],
                "content": buffer.getvalue(), "count": data["count"]}
    return {"format": verdict["format"],
            "content_type": verdict["content_type"],
            "content": json.dumps(data, ensure_ascii=False), "count": data["count"],
            "data": data}


# ---------------------------------------------------------------------------
# 5. A4 observe / takeover / release + task replay
# ---------------------------------------------------------------------------

# Observe / replay judgement sole authority is the TS core
# sidecar/src/ops-activity.ts (dual64 A): this adapter only
# identity-encodes principal/actor/bot/correlation/task
# strings to codes, passes the system event_type string or
# its non-string kind, and captures float(timestamp)
# conversion outcome facts, so no bot id, principal or
# correlation id, timestamp, outcome or credential crosses
# IPC. Core unavailable fails closed (raises); no Python
# fallback judgement runs and no activity view is fabricated.
# Pump/store reads and item rendering stay Python.

def _activity_who_fact(value: Any, code_of: Any) -> dict[str, Any]:
    """Shape conversion: truthiness + str-form code, no judgement."""
    if not value:
        return {"truthy": False, "code": None}
    return {"truthy": True, "code": code_of(str(value))}


def _activity_stamp_fact(value: Any) -> dict[str, Any]:
    """Shape conversion: float(value or 0) outcome fact.

    A falsy timestamp never converts and sorts as 0; which
    outcome applies, in which order, is judged only in TS.
    """
    if not value:
        return {"truthy": False, "kind": "finite", "value": 0.0,
                "error": None}
    try:
        converted = float(value)
    except Exception as exc:  # noqa: BLE001 - error name is the fact
        return {"truthy": True, "kind": "finite", "value": None,
                "error": type(exc).__name__}
    if converted != converted:
        kind, number = "nan", None
    elif converted in (float("inf"), float("-inf")):
        kind = "inf" if converted > 0 else "-inf"
        number = None
    else:
        kind, number = "finite", converted
    return {"truthy": True, "kind": kind, "value": number, "error": None}


def _activity_raise(verdict: dict[str, Any]) -> None:
    error = verdict.get("error")
    if error:
        raise {"ValueError": ValueError, "TypeError": TypeError,
               "OverflowError": OverflowError,
               "AttributeError": AttributeError}.get(
                   error, ValueError)(
                       f"ops activity conversion failed: {error}")


def observe_bot(bot_id: str, *, pump_status: Optional[Dict[str, Any]] = None,
                audit_events: Optional[List[Dict[str, Any]]] = None,
                store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    from collections.abc import Mapping

    from src.dual_engine.ops_activity import GLOBAL_SPACE, default_client

    store = store or get_ops_store()
    pumps = (pump_status if pump_status is not None else _default_pump_status()).get("pumps") or {}
    pump = pumps.get(str(bot_id)) or {}
    events = audit_events if audit_events is not None else _default_audit_events(limit=200)
    event_list = list(events)
    codes: dict[str, int] = {}

    def code_of(text: str) -> int:
        if text not in codes:
            codes[text] = len(codes)
        return codes[text]

    bot_code = code_of(str(bot_id))
    empty_code = code_of("")
    event_facts: list[dict[str, Any]] = []
    for e in event_list:
        if not isinstance(e, Mapping):
            event_facts.append({"bad": type(e).__name__})
            continue
        event_type = e.get("event_type")
        event_facts.append({
            "bad": None,
            "principal": _activity_who_fact(e.get("principal_id"), code_of),
            "actor": _activity_who_fact(e.get("actor"), code_of),
            "event_type": {
                "is_str": isinstance(event_type, str),
                "value": event_type if isinstance(event_type, str) else None,
            },
        })
    verdict = default_client().call("observe", GLOBAL_SPACE, {
        "bot_code": bot_code, "empty_code": empty_code,
        "events": event_facts,
    })
    _activity_raise(verdict)
    activity = [
        {"event_type": event_list[i].get("event_type"),
         "outcome": event_list[i].get("outcome"),
         "timestamp": event_list[i].get("timestamp"),
         "correlation_id": event_list[i].get("correlation_id")}
        for i in verdict["kept"]
    ]
    return {
        "bot_id": str(bot_id), "mode": "live",
        "state": pump.get("state"), "current_item_id": pump.get("current_item_id"),
        "taken_over": store.takeover_of(str(bot_id)) is not None,
        "dispatch_blocked": store.is_dispatch_blocked(str(bot_id)),
        "recent_activity": activity,
    }


def takeover_bot(bot_id: str, *, actor: str = "owner",
                 store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    store = store or get_ops_store()
    bot_id = OpsStateStore._bot_id(bot_id)
    actor = owner_actor_or_empty(actor)
    entry = store.takeover(bot_id, actor)
    _audit("ops.takeover", actor, bot_id=bot_id)
    return {"bot_id": bot_id, "taken_over": True, "takeover": entry,
            "dispatch_blocked": True}


def release_bot(bot_id: str, *, actor: str = "owner",
                store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    store = store or get_ops_store()
    bot_id = OpsStateStore._bot_id(bot_id)
    actor = owner_actor_or_empty(actor)
    released = store.release(bot_id)
    _audit("ops.release", actor, bot_id=bot_id, released=released)
    return {"bot_id": bot_id, "taken_over": False, "released": released,
            "dispatch_blocked": store.is_dispatch_blocked(bot_id)}


def replay_task(task_id: str, *, audit_events: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Read-only replay of a finished task from the audit chain."""
    from collections.abc import Mapping

    from src.dual_engine.ops_activity import GLOBAL_SPACE, default_client

    from src.common.replay_value import (
        clean_label, clean_timestamp, identity_or_none,
        judged_history, judged_verdict_steps,
    )

    task_id = identity_or_none(task_id) or ""
    events = audit_events
    if events is None:
        try:
            from src.kernels.audit import audit_query

            events = list(audit_query(correlation_id=task_id, limit=1000))
        except Exception:  # noqa: BLE001
            events = []
    event_list = judged_history(events)
    codes: dict[str, int] = {}

    def code_of(text: str) -> int:
        if text not in codes:
            codes[text] = len(codes)
        return codes[text]

    task_code = code_of(task_id)
    event_facts: list[dict[str, Any]] = []
    for e in event_list:
        if not isinstance(e, Mapping):
            event_facts.append({"bad": type(e).__name__})
            continue
        event_facts.append({
            "bad": None,
            "correlation_code": code_of(
                identity_or_none(e.get("correlation_id")) or ""),
            "timestamp": _activity_stamp_fact(e.get("timestamp")),
        })
    verdict = default_client().call("replay", GLOBAL_SPACE, {
        "task_code": task_code,
        "include_all": audit_events is None,
        "events": event_facts,
    })
    _activity_raise(verdict)
    steps = []
    for step_no, index in judged_verdict_steps(
            verdict.get("steps"), len(event_list)):
        row = event_list[index]
        if not isinstance(row, Mapping):
            continue
        steps.append({
            "step": step_no,
            "event_type": clean_label(row.get("event_type"), 64),
            "outcome": clean_label(row.get("outcome"), 64),
            "timestamp": clean_timestamp(row.get("timestamp")),
            "principal": identity_or_none(
                row.get("principal_id")) or ""})
    return {"task_id": task_id, "mode": "replay", "read_only": True,
            "steps": steps, "count": len(steps)}


# ---------------------------------------------------------------------------
# 6. A5 lock operations
# ---------------------------------------------------------------------------

UNLOCK_FAIL_LIMIT = 5
UNLOCK_COOLDOWN_SECONDS = 60


class OpsLockRateLimited(PermissionError):
    """Unlock refused during the post-failure cooldown."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__("ops-console unlock rate limited")
        # retry-check-b: int() crashed on garbage / negative / huge.
        self.retry_after_seconds = retry_after_seconds_or_default(
            retry_after_seconds, UNLOCK_COOLDOWN_SECONDS)


def lock_status(*, store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    return (store or get_ops_store()).lock_record()


def lock_console(*, actor: str = "owner", can_unlock: bool = False,
                 store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    store = store or get_ops_store()
    # Anti-lockout: locking requires a way back in -- the owner
    # credential (batch3 single authority) or a not-yet-migrated
    # legacy ops password. Neither -> refuse, never brick.
    actor = owner_actor_or_empty(actor)
    if not owner_flag(can_unlock) and not store.lock_record()["password_set"]:
        _audit("ops.lock.lock", actor, outcome="denied")
        raise ValueError("set an owner credential before locking")
    result = store.set_locked(True)
    _audit("ops.lock.lock", actor)
    return result


def unlock_console(password: str, *, actor: str = "owner", verifier=None,
                   store: Optional[OpsStateStore] = None) -> Dict[str, Any]:
    """Unlock with the owner credential (verifier injected by gateway).

    Batch3: the independent ops password is retired. A legacy hash
    still on disk is accepted once (migration path, no lockout) and
    cleared on any successful unlock.
    """
    store = store or get_ops_store()
    actor = owner_actor_or_empty(actor)
    cooldown = store.lock_record()["unlock_cooldown_seconds"]
    if cooldown > 0:
        _audit("ops.lock.unlock", actor, outcome="denied")
        raise OpsLockRateLimited(cooldown)
    ok = False
    if verifier is not None:
        try:
            ok = owner_flag(verifier(password if isinstance(password, str) else ""))
        except Exception:  # noqa: BLE001 - verifier failure is a refusal
            ok = False
    if not ok:
        ok = store.verify_password(password if isinstance(password, str) else "")
    if not ok:
        store.note_unlock_failure()
        _audit("ops.lock.unlock", actor, outcome="denied")
        raise PermissionError("wrong owner credential")
    store.reset_unlock_failures()
    store.clear_legacy_password()
    result = store.set_locked(False)
    _audit("ops.lock.unlock", actor)
    return result


# ---------------------------------------------------------------------------
# 9. Token efficiency: weekly report, ranking/suggestions, batch merging
# ---------------------------------------------------------------------------

def weekly_token_report(*, usage_rows: Optional[List[Dict[str, Any]]] = None,
                        week_end: Optional[date] = None) -> Dict[str, Any]:
    rows = usage_rows if usage_rows is not None else _default_usage_rows()
    end = week_end or _today()
    start = end - timedelta(days=6)
    result, bot_names, model_names = _ops_report_call(
        "weekly", rows,
        start_day=start.isoformat(), end_day=end.isoformat())
    waste = []
    for point in result["waste_points"]:
        point = dict(point)
        if "bot" in point:
            point["bot_id"] = bot_names[point.pop("bot")]
        waste.append(point)
    return {
        "week_start": start.isoformat(), "week_end": end.isoformat(),
        "total_tokens": result["total_tokens"],
        "by_model": [{"name": model_names[b["code"]], "calls": b["calls"],
                      "total_tokens": b["total_tokens"]}
                     for b in result["by_model"]],
        "by_bot": [{"name": bot_names[b["code"]], "calls": b["calls"],
                    "total_tokens": b["total_tokens"]}
                   for b in result["by_bot"]],
        "unit_cost": _unit_items_out(result["unit_cost"], bot_names),
        "waste_points": waste,
    }


def bot_ranking(*, usage_rows: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Output/token ranking + downgrade/retire suggestions. Suggestions
    only -- this function never changes any real Bot."""
    rows = usage_rows if usage_rows is not None else _default_usage_rows()
    result, bot_names, _ = _ops_report_call("ranking", rows)
    suggestions = []
    for item in result["suggestions"]:
        item = dict(item)
        item["bot_id"] = bot_names[item.pop("bot")]
        suggestions.append(item)
    return {"ranking": _unit_items_out(result["ranking"], bot_names),
            "suggestions": suggestions,
            "automatic_action_taken": False}


class BatchMerger:
    """Merge small tasks into one model call.

    Tasks are queued; when the batch reaches ``max_batch`` (or flush()
    is called) the injected caller is invoked exactly once with all
    prompts and must return one result per prompt, in order.
    """

    def __init__(self, caller: Callable[[List[str]], List[str]], *, max_batch: int = 8) -> None:
        from src.dual_engine.ops_guard import GLOBAL_SPACE, default_client

        self._caller = caller
        try:
            fact: dict[str, Any] = {"value": str(int(max_batch)),
                                    "error": None}
        except Exception as exc:  # noqa: BLE001 - error name is the fact
            fact = {"value": None, "error": type(exc).__name__}
        verdict = _guard_verdict(
            "batch_init",
            default_client().call("batch_init", GLOBAL_SPACE, {
                "max_batch": fact,
            }),
            fact)
        self._max_batch = int(verdict["max_batch"])
        self._queue: List[str] = []
        self.calls_made = 0

    def add(self, prompt: str) -> Optional[List[str]]:
        from src.dual_engine.ops_guard import GLOBAL_SPACE, default_client

        self._queue.append(str(prompt))
        verdict = _guard_verdict(
            "batch_add",
            default_client().call("batch_add", GLOBAL_SPACE, {
                "queue_len": len(self._queue),
                "max_batch": str(self._max_batch),
            }),
            {"queue_len": len(self._queue),
             "max_batch": self._max_batch})
        if verdict["flush"]:
            return self.flush()
        return None

    def flush(self) -> List[str]:
        from src.dual_engine.ops_guard import GLOBAL_SPACE, default_client

        verdict = _guard_verdict(
            "batch_flush",
            default_client().call("batch_flush", GLOBAL_SPACE, {
                "queue_len": len(self._queue),
            }),
            {"queue_len": len(self._queue)})
        if verdict["empty"]:
            return []
        batch, self._queue = self._queue, []
        self.calls_made += 1
        results = list(self._caller(list(batch)))
        check = _guard_verdict(
            "batch_validate",
            default_client().call("batch_validate", GLOBAL_SPACE, {
                "batch_size": len(batch),
                "result_count": len(results),
            }),
            {"batch_size": len(batch),
             "result_count": len(results)})
        if not check["ok"]:
            raise ValueError("batch caller must return one result per prompt")
        return results

    @property
    def pending(self) -> int:
        return len(self._queue)


# ---------------------------------------------------------------------------
# Backend-D five-item status (single channel for the settings ops surface)
# ---------------------------------------------------------------------------
# 五项 = 文档生成 / 语音深化 / 数据留存与删除 / 成本异常 / 故障演练。
# 设置运维面只读这一个聚合通道，不再逐项各拉一路、更不写死假状态。
# 诚实分档：ready / degraded / unavailable / not_configured / not_run /
# error；探针失败 count=None（读不到），绝不冒充 0。

BACKEND_D_TIERS = ("ready", "degraded", "unavailable",
                   "not_configured", "not_run", "error")

#: 五项分档判定唯一权威是双引擎 TS 核心
#: ``sidecar/src/backend-d-status.ts``（IPC ``ops.backend_d``，
#: global_legacy 桶，第五十五批 A）；本节只是适配层，不再保留
#: Python 判定副本——探针只采 typed facts（存在/就绪布尔、类别
#: 天数、告警/异常/未知价计数、扫描系统 tier 串、演练通过/总数），
#: 标签/来源/人话 detail 文案留 Python 本地回填，bot 名/路径/
#: 凭证不进 IPC。核心不可用时调用抛错 fail-closed，绝不回落
#: 本地判定编造状态；单项探针失败仍诚实 error 档、count=None。


def _d_item(item_id: str, label: str, tier: str,
            count: Optional[int], count_label: str, detail: str,
            source: str) -> Dict[str, Any]:
    return {"id": item_id, "label": label, "tier": tier,
            "count": count, "count_label": count_label,
            "detail": detail, "source": source}


def _facts_document_generation() -> Dict[str, Any]:
    import importlib.util

    formats = [("PDF", "reportlab"), ("演示文稿", "pptx"),
               ("表格", "openpyxl"), ("文档", "docx")]
    present = [importlib.util.find_spec(mod) is not None
               for _name, mod in formats]
    names = [name for name, _mod in formats]
    return {"facts": {"present": present},
            "local": {"present_names": [n for n, ok in zip(names, present, strict=True)
                                        if ok],
                      "missing_names": [n for n, ok in zip(names, present, strict=True)
                                        if not ok]},
            "source": "installed document libraries (importlib probe)"}


def _facts_voice() -> Dict[str, Any]:
    from src.voice.providers import voice_pipeline_status

    status = voice_pipeline_status()
    parts = [("识别", bool((status.get("stt") or {}).get("available"))),
             ("合成", bool((status.get("tts") or {}).get("available"))),
             ("唤醒", bool((status.get("wake") or {}).get("available")))]
    return {"facts": {"ready": [ok for _name, ok in parts]},
            "local": {"ready_names": [n for n, ok in parts if ok],
                      "missing_names": [n for n, ok in parts if not ok]},
            "source": "voice_pipeline_status"}


def _facts_retention() -> Dict[str, Any]:
    from src.data_retention import retention_settings
    from src.reliability.deletion_proof import deletion_proof_status

    settings = retention_settings()
    values = [int(settings.get(k) or 0) for k in
              ("conversation_days", "knowledge_days",
               "workflow_days", "brief_days")]
    proofs = deletion_proof_status()
    enabled = parse_bool(settings.get("enabled"))
    return {"facts": {"enabled": enabled, "category_values": values},
            "local": {
                "proof_detail": (
                    f"删除回执 {proofs['proof_count']} 份"
                    + (f"（最近分档 {proofs['last_tier']}）"
                       if proofs["last_tier"] else "")),
                # 旧口径：max_delete 只在启用分支读，禁用时畸形值不抛错
                "max_delete": (int(settings.get("max_delete") or 0)
                               if enabled else 0)},
            "source": "data_retention + deletion_proof audit ledger"}


def _facts_cost_anomaly(store: OpsStateStore) -> Dict[str, Any]:
    from src.ai.cost_anomaly import scan_cost_anomaly

    view = balance_alerts(store=store)
    rows, truncated = _cost_anomaly_usage_rows()
    scan = scan_cost_anomaly(rows, rows_truncated=truncated)
    anomalies = scan["anomalies"]
    latest = (max(anomalies,
                  key=lambda a: (str(a.get("day") or ""),
                                 str(a.get("bot_id") or "")))
              if anomalies else None)
    return {"facts": {
        "alerting": int(view.get("alerting") or 0),
        "total": int(view.get("count") or 0),
        "anomalies": int(scan["counts"]["anomalies"]),
        "unknown": int(scan["unknown_price_rows"]),
        "scan_tier": str(scan["tier"]),
        "scan_bots": int(scan["counts"]["bots"])},
        "local": {
        "alerting": int(view.get("alerting") or 0),
        "total": int(view.get("count") or 0),
        "anomalies": int(scan["counts"]["anomalies"]),
        "unknown": int(scan["unknown_price_rows"]),
        "names": "、".join(a["bot_id"] for a in anomalies),
        "latest_bot": latest["bot_id"] if latest else "",
        "latest_day": latest["day"] if latest else ""},
        "source": "balance_alerts + cost_anomaly scan "
        "(descriptive-stats core)"}


def _facts_chaos(store: OpsStateStore) -> Dict[str, Any]:
    last = store.last_chaos_drill()
    if not last:
        return {"facts": {"has_last": False, "passed": 0, "total": 0},
                "local": {},
                "source": "ops ledger chaos_drills"}
    # last is a judged report (chaos-check): counts/finished_at
    # are exact shapes agreeing with the scenarios.
    counts = last["counts"]
    return {"facts": {"has_last": True,
                      "passed": counts["passed"],
                      "total": counts["total"]},
            "local": {"finished_at": last["finished_at"][:19],
                      "drill_count": store.chaos_drill_count()},
            "source": "ops ledger chaos_drills"}


def _backend_d_detail(verdict: Dict[str, Any],
                      local: Dict[str, Any]) -> str:
    """detail 文案本地回填：分支选择已由 TS detail_code/parts 裁定。"""
    code = verdict.get("detail_code")
    if code == "doc_present":
        detail = "可生成：" + "、".join(local["present_names"])
        if verdict.get("show_missing"):
            detail += "；未装：" + "、".join(local["missing_names"])
        return detail
    if code == "doc_none":
        detail = "尚无可用生成格式"
        if verdict.get("show_missing"):
            detail += "；未装：" + "、".join(local["missing_names"])
        return detail
    if code == "voice_ready":
        detail = "可用：" + "、".join(local["ready_names"])
        if verdict.get("show_missing"):
            detail += "；未就绪：" + "、".join(local["missing_names"])
        return detail
    if code == "voice_none":
        detail = "语音引擎均未就绪"
        if verdict.get("show_missing"):
            detail += "；未就绪：" + "、".join(local["missing_names"])
        return detail
    if code == "retention_disabled":
        return "自动留存清理未启用；" + local["proof_detail"]
    if code == "retention_enabled":
        return (f"自动清理已启用，单次上限 {local['max_delete']} 条；"
                + local["proof_detail"])
    if code == "cost_not_configured":
        return "尚无服务纳入余额监控，且无已知价用量可判突增"
    if code == "cost_monitoring":
        return "监控中"
    if code == "cost_parts":
        parts = []
        for part in verdict.get("parts") or []:
            if part == "balance":
                parts.append(
                    f"{local['alerting']}/{local['total']} 个服务达余额告警线")
            elif part == "anomalies":
                parts.append(
                    f"{local['anomalies']} 名员工花费突增（{local['names']}）；"
                    f"最近异常：{local['latest_bot']}（{local['latest_day']}）")
            elif part == "no_anomaly":
                parts.append("员工日花费无突增")
            elif part == "unknown":
                parts.append(
                    f"{local['unknown']} 笔未知价不作 0、未纳入判定")
        return "；".join(parts)
    if code == "chaos_not_run":
        return "尚未运行隔离演练（杀进程/断网/磁盘满/数据库锁）"
    if code == "chaos_last":
        return (f"最近演练 {local['finished_at']}"
                f"，共 {local['drill_count']} 份报告"
                "（隔离替身，真数据零触碰）")
    return ""


def backend_d_status(*, store: Optional[OpsStateStore] = None,
                     probes: Optional[Dict[str, Callable[[], Dict[str, Any]]]] = None,
                     ) -> Dict[str, Any]:
    """后端 D 五项状态计数单通道聚合（设置运维面唯一读口）。"""
    store = store or get_ops_store()
    defaults: Dict[str, Callable[[], Dict[str, Any]]] = {
        "document_generation": _facts_document_generation,
        "voice": _facts_voice,
        "retention_deletion": _facts_retention,
        "cost_anomaly": lambda: _facts_cost_anomaly(store),
        "chaos_drill": lambda: _facts_chaos(store),
    }
    labels = {"document_generation": "文档生成", "voice": "语音",
              "retention_deletion": "数据留存与删除",
              "cost_anomaly": "成本异常", "chaos_drill": "故障自愈演练"}
    facts: Dict[str, Any] = {}
    locals_: Dict[str, Dict[str, Any]] = {}
    sources: Dict[str, str] = {}
    custom_items: Dict[str, Dict[str, Any]] = {}
    errors: Dict[str, str] = {}
    for item_id, probe in defaults.items():
        custom = (probes or {}).get(item_id)
        try:
            if custom is not None:
                item = custom()
                custom_items[item_id] = item
                facts[item_id] = {"custom_tier": str(item.get("tier") or "")}
            else:
                collected = probe()
                facts[item_id] = collected["facts"]
                locals_[item_id] = collected["local"]
                sources[item_id] = collected["source"]
        except Exception as exc:  # noqa: BLE001 - 探针失败诚实分档
            logger.warning("backend-d probe %s failed: %s", item_id, exc)
            facts[item_id] = {"probe_error": True}
            errors[item_id] = type(exc).__name__
    from src.dual_engine import backend_d_status as _core

    outcome = _core.default_client().call(
        "status", _core.envelope_space_id(None), facts)
    items: List[Dict[str, Any]] = []
    for verdict in outcome["items"]:
        item_id = verdict["id"]
        if item_id in custom_items:
            items.append(custom_items[item_id])
        elif item_id in errors:
            items.append(_d_item(
                item_id, labels[item_id], verdict["tier"],
                verdict["count"], verdict["count_label"],
                f"状态读取失败：{errors[item_id]}", "probe error"))
        else:
            items.append(_d_item(
                item_id, labels[item_id], verdict["tier"],
                verdict["count"], verdict["count_label"],
                _backend_d_detail(verdict, locals_[item_id]),
                ("balance_alerts + cost_anomaly scan"
                 if verdict.get("detail_code") == "cost_not_configured"
                 else sources[item_id])))
    return {"schema": "jarvis.backend-d-status/v1", "items": items,
            "counts": outcome["counts"],
            "channel": "GET /v1/ops/backend-d-status"}


def run_and_record_chaos_drill(*, store: Optional[OpsStateStore] = None,
                               actor: str = "owner") -> Dict[str, Any]:
    """跑隔离演练、报告入 ops 单账本、审计留痕。"""
    from src.reliability.chaos_drill import run_chaos_drill

    store = store or get_ops_store()
    raw_report = run_chaos_drill()
    # drill-check-b: only the judged report shape reaches the
    # ledger/audit; garbage fails neutrally, never echoing raw.
    from src.common.simulation_value import chaos_report_or_none
    report = chaos_report_or_none(raw_report)
    if report is None:
        raise ValueError("chaos drill report shape is invalid")
    store.record_chaos_drill(report)
    _audit("ops.chaos_drill.run", actor,
           outcome="success" if report["tier"] == "ready" else "failure",
           drill_id=report["drill_id"],
           passed=report["counts"]["passed"],
           failed=report["counts"]["failed"])
    return report


def assert_owner_clean(payload: Any) -> None:
    """Raise if any forbidden developer-metric key appears anywhere."""
    from src.dual_engine.ops_guard import GLOBAL_SPACE, default_client

    codes: dict[str, int] = {}
    entry_keys: list[Any] = []
    entry_texts: list[str] = []

    def code_of(text: str) -> int:
        if text not in codes:
            codes[text] = len(codes)
        return codes[text]

    # gate-check-c: encode was unbounded recursion over
    # evil dict/list subclasses (hooks crash, deep payload
    # RecursionError); exact containers, bounded depth/nodes,
    # garbage fails closed instead of judging a partial tree.
    nodes = [0]

    def encode(node: Any, depth: int = 0) -> dict[str, Any]:
        nodes[0] += 1
        if 200000 < nodes[0] or depth > 32:
            raise ValueError("owner payload too deep or large")
        if type(node) is dict:
            entries = []
            for key, value in dict.items(node):
                entry_id = len(entry_keys)
                entry_keys.append(key)
                text = key if type(key) is str else str(key)
                entry_texts.append(text)
                entries.append({"id": entry_id,
                                "key_code": code_of(text),
                                "value": encode(value, depth + 1)})
            return {"kind": "dict", "entries": entries}
        if type(node) is list:
            return {"kind": "list",
                    "items": [encode(item, depth + 1)
                              for item in list.__iter__(node)]}
        return {"kind": "other"}

    root = encode(payload)
    forbidden = frozenset(FORBIDDEN_OWNER_KEYS)
    first = next(
        (i for i, text in enumerate(entry_texts)
         if text in forbidden), None)
    verdict = _guard_verdict(
        "owner_clean",
        default_client().call("owner_clean", GLOBAL_SPACE, {
            "root": root,
            "forbidden_codes": [code_of(name)
                                for name in FORBIDDEN_OWNER_KEYS],
        }),
        {"forbidden_first": first})
    forbidden_entry = verdict.get("forbidden_entry")
    if forbidden_entry is not None:
        raise ValueError(
            f"forbidden owner-facing key: {entry_keys[forbidden_entry]}")


__all__ = [
    "FORBIDDEN_OWNER_KEYS", "LAYER0_KEYS", "BatchMerger", "OpsStateStore",
    "assert_owner_clean", "balance_alerts", "bot_ranking", "control_bot",
    "drilldown", "export_drilldown", "fleet_view", "get_ops_store",
    "inbox_view", "layer0", "lock_console", "lock_status", "observe_bot",
    "OpsLockRateLimited", "BACKEND_D_TIERS",
    "backend_d_status", "run_and_record_chaos_drill",
    "release_bot", "replay_task", "routing_view", "set_ops_store", "takeover_bot", "unit_cost_view", "unlock_console",
    "weekly_token_report",
]
