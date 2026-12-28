"""Ops-console shape judgement sole authority (console-check 2026-12-27).

Residual ops-console surfaces took tampered shapes straight
through: duplicate state-file keys flipped the ops lock open,
container/evil provider names rode into the state ledger with
their secrets, stored balance extras (secret keys) survived
updates, self-heal incidents were stored and echoed raw and
unbounded, spaced bot ids bypassed pause/takeover checks, and
garbage store paths read as the working directory. Garbage now
fails closed: only exact plain shapes cross, nothing echoes.
State JSON duplicate-key refusal is local (see state_data_or_none
for the legacy NaN-constant carve-out); path text judgement
delegates to atomic_value/path_value.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from .atomic_value import atomic_path_or_none

__all__ = [
    "STATE_MAX_BYTES",
    "balance_cfg_or_empty",
    "bot_key_or_none",
    "control_action_or_none",
    "judged_name_list",
    "judged_self_heal_history",
    "provider_or_none",
    "self_heal_report_or_none",
    "state_data_or_none",
    "state_path_or_none",
    "takeover_at_or_none",
]

STATE_MAX_BYTES = 16 * 1024 * 1024
_NAME_CAP = 1000
_SELF_HEAL_CAP = 50
_INCIDENT_CAP = 64
_CONTROL_ACTIONS = frozenset({"pause", "resume", "add_budget"})
_OVERALL = frozenset({"ok", "degraded", "down"})
_STATES = frozenset({"ok", "degraded", "down", "unknown"})
_ACTIONS = frozenset({"none", "blocked_estop", "budget_exhausted",
                      "restarted", "restart_failed"})
_BALANCE_KEYS = frozenset({"alert_ratio", "spend_cap", "auto_recharge"})


def _exact_text(value: Any, cap: int, *, strip: bool = False) -> Optional[str]:
    if type(value) is not str:
        return None
    text = value.strip() if strip else value
    if not text or len(text) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def provider_or_none(value: Any) -> Optional[str]:
    """Canonical provider name; garbage None (cap-check-c).

    A fullwidth provider was a second balance identity beside
    the canonical one, hiding its spend cap from the real
    provider's read. Identity delegates to the usage-label
    authority, same as cap config ids.
    """
    from src.common.usage_value import usage_label_or_none

    return usage_label_or_none(value, 128) or None


def bot_key_or_none(value: Any) -> Optional[str]:
    """Exact bounded single-line bot id (stripped); garbage None."""
    return _exact_text(value, 256, strip=True)


def judged_name_list(mapping: Any, kind: str) -> List[str]:
    """Judged sorted names from a stored map; garbage keys dropped."""
    if type(mapping) is not dict:
        return []
    judge = provider_or_none if kind == "provider" else bot_key_or_none
    names = {name for key in mapping
             if (name := judge(key)) is not None}
    return sorted(names)[:_NAME_CAP]


def control_action_or_none(value: Any) -> Optional[str]:
    """Exact ops control action; garbage None (never echoed)."""
    if type(value) is str and value in _CONTROL_ACTIONS:
        return value
    return None


def state_path_or_none(value: Any) -> Optional[Path]:
    """Exact bounded state-file path; garbage/empty/dot None."""
    return atomic_path_or_none(value)


def state_data_or_none(text: Any) -> Optional[Dict[str, Any]]:
    """State JSON object; duplicate keys / syntax garbage None.

    Duplicate keys stay refused (they flipped the ops lock).
    NaN/Infinity constants and overflowing floats are legacy
    Python-json writes of poisoned numeric fields (a stored
    NaN spend_cap/alert_ratio): they parse to non-finite
    floats here and are judged per-field by the ratio/money
    authorities (fallback + invalid flag + repair on update).
    Refusing the whole file for one bad balance field bricked
    every ops mutation, including the repair write itself.
    """
    if type(text) is not str or len(text.encode("utf-8", "ignore")) \
            > STATE_MAX_BYTES:
        return None
    import json

    def no_duplicates(pairs: list) -> dict:
        out: dict = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    try:
        data = json.loads(
            text, object_pairs_hook=no_duplicates,
            parse_constant=lambda name: {
                "NaN": math.nan, "Infinity": math.inf,
                "-Infinity": -math.inf}[name],
            parse_float=float)
    except (ValueError, RecursionError):
        return None
    if type(data) is not dict:
        return None
    return data


def balance_cfg_or_empty(value: Any) -> Dict[str, Any]:
    """Stored balance config with only judged keys retained.

    Secret/extra keys and garbage-typed values never survive an
    update; numeric range judgement stays with the ratio/money
    authorities at the call site.
    """
    if type(value) is not dict:
        return {}
    # cap-check-c: a shadow-spelled spend_cap field was dropped
    # as unknown, reading as no cap and not invalid. Shadow
    # fields read true; exact+shadow conflict keeps the cap
    # present-but-invalid, never silently unlimited.
    from src.common.audit_value import _shadow_fields

    view = _shadow_fields(value, _BALANCE_KEYS)
    if view is None:
        return {"spend_cap": "invalid"}
    cfg: Dict[str, Any] = {}
    for key in _BALANCE_KEYS:
        if key not in view:
            continue
        item = view[key]
        if key == "auto_recharge":
            if type(item) is bool:
                cfg[key] = item
        elif type(item) in (int, float) and not isinstance(item, bool) \
                and math.isfinite(float(item)) and (
                    0 <= float(item) <= 1 if key == "alert_ratio"
                    else float(item) >= 0):
            cfg[key] = item
        elif key == "spend_cap":
            # A present-but-bad cap must stay visible as present:
            # dropping it here erased spend_cap_invalid and made a
            # poisoned cap indistinguishable from no cap. Scalar
            # raw crosses for the caller's money judgement (never
            # echoed: balance_config returns cap=None + invalid,
            # updates pop/overwrite it); a container cap crosses
            # only as a bounded sentinel, never its payload.
            cfg[key] = item if type(item) in (str, bool, int, float) \
                else "invalid"
    return cfg


def takeover_at_or_none(value: Any) -> Optional[float]:
    """Exact finite epoch seconds; garbage/inf None."""
    if type(value) in (int, float) and not isinstance(value, bool):
        stamp = float(value)
        if math.isfinite(stamp) and 0 <= stamp <= 4102444800:
            return stamp
    return None


def _incident_or_none(value: Any) -> Optional[Dict[str, Any]]:
    if type(value) is not dict:
        return None
    if not set(value) <= {"id", "label", "state", "detail", "action",
                          "auto_restarts_in_window", "restart_error",
                          "pid", "counts"}:
        return None
    ident = _exact_text(value.get("id"), 128, strip=True)
    state = value.get("state")
    action = value.get("action")
    if ident is None or state not in _STATES or action not in _ACTIONS:
        return None
    out: Dict[str, Any] = {"id": ident, "state": state, "action": action}
    label = _exact_text(value.get("label"), 128, strip=True)
    if label is not None:
        out["label"] = label
    detail = value.get("detail")
    if type(detail) is str and len(detail) <= 512:
        try:
            detail.encode("utf-8")
            out["detail"] = detail
        except UnicodeEncodeError:
            pass
    restarts = value.get("auto_restarts_in_window")
    if type(restarts) is int and 0 <= restarts <= 1000:
        out["auto_restarts_in_window"] = restarts
    error = _exact_text(value.get("restart_error"), 64, strip=True)
    if error is not None:
        out["restart_error"] = error
    pid = value.get("pid")
    if type(pid) is int and 0 < pid <= 4194304:
        out["pid"] = pid
    counts = value.get("counts")
    if type(counts) is dict and len(counts) <= 32:
        judged = {}
        for key, item in counts.items():
            name = _exact_text(key, 64, strip=True)
            if name is not None and type(item) is int \
                    and 0 <= item <= 1000000:
                judged[name] = item
        if judged:
            out["counts"] = judged
    # Preserve the emitter's field order for the common shape.
    order = ("id", "label", "state", "detail", "action",
             "auto_restarts_in_window", "restart_error", "pid", "counts")
    return {key: out[key] for key in order if key in out}


def self_heal_report_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Exact self-heal incident report; garbage/secret keys None."""
    if type(value) is not dict:
        return None
    if not set(value) <= {"at", "overall", "incidents"}:
        return None
    at = _exact_text(value.get("at"), 64, strip=True)
    overall = value.get("overall")
    incidents = value.get("incidents")
    if at is None or overall not in _OVERALL \
            or type(incidents) is not list \
            or len(incidents) > _INCIDENT_CAP:
        return None
    judged = []
    for item in incidents:
        entry = _incident_or_none(item)
        if entry is None:
            return None
        judged.append(entry)
    return {"at": at, "overall": overall, "incidents": judged}


def judged_self_heal_history(value: Any) -> List[Dict[str, Any]]:
    """Judged stored self-heal history, capped; garbage dropped."""
    if type(value) is not list:
        return []
    out = []
    for item in value:
        report = self_heal_report_or_none(item)
        if report is not None:
            out.append(report)
    return out[-_SELF_HEAL_CAP:]
