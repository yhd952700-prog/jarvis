"""Budget policy shapes + adapter over the TS budget core.

Provenance
----------
Upstream project : Paperclip (paperclipai/paperclip)
Upstream commit  : 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
Upstream paths   : packages/shared/src/types/budget.ts,
                   packages/shared/src/validators/budget.ts,
                   packages/shared/src/constants.ts (budget enums),
                   server/src/services/budgets.ts (pure judgement:
                   currentUtcMonthWindow/resolveWindow,
                   budgetStatusFromObserved, hardStopReached,
                   unpricedUsageBlocks)
License          : MIT, Copyright (c) 2025 Paperclip AI
                   (full text in THIRD_PARTY_NOTICES.md beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

Dual-engine fifth batch (2026-12-19): budget judgement lives ONLY
in the TypeScript core ``sidecar/src/budget-policy.ts`` (IPC
``budget.policy``, adapter ``src/dual_engine/budget.py``). The
former Python engine in this module — policy validator bounds,
window bounds, status/threshold/unpriced evaluation, incident
suggestion, recommended action, incident-resolution validation,
USD->micro conversion — was deleted; keeping a second Python copy
would be exactly the patch-overlap / dual-truth the dual-engine
ruling forbids. What remains here is shape only: enums, frozen
dataclasses, the JSON view, the true-action env switch, and
structural wire encoding (enum coercion, int type shape, decimal
string amounts). Every verdict comes from the TS core; if the
sidecar is unavailable the call raises and fails closed — no
fallback judgement, never a fabricated "ok".

Jarvis adaptations (registered in the TS core header): scopes
space/agent/department keyed by immutable IDs with space_id on
every policy/evaluation/incident (empty = explicitly unbound,
global_legacy envelope); Hughes soft boundary (Jarvis wiring
hard_stop_enabled=False, over-limit is a soft reminder plus a
real approval todo, never a pause/block by the engine; user-set
employee/cap limits keep caller-owned hard execution decided
from the engine verdict); unpriced usage surfaced as soft
warning, never silently ok; tokens/billed_micro_usd metrics with
10**18 bound; rolling windows and lifetime-null bounds.

JARVIS_PAPERCLIP_BUDGET_ENABLED defaults ON; explicit
0/false/off/no is the rollback switch and disables only the true
action (approval creation in config_consumption). Evaluation
itself always runs through the TS core — disabling it would
resurrect a duplicate engine. Passing enabled=False explicitly
still raises PaperclipBudgetDisabled for callers that want the
old gate.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional

ENABLED_ENV = "JARVIS_PAPERCLIP_BUDGET_ENABLED"

# Upstream validator bound, mirrored for shape documentation only;
# the TS core is the authority that enforces it.
MAX_AMOUNT = 2_147_483_647


class PaperclipBudgetDisabled(RuntimeError):
    """Raised when evaluation is attempted while the flag is off."""


def budget_enabled() -> bool:
    """True-action switch (approval creation); default ON.

    Explicit 0/false/off/no disables it (rollback to soft-notice
    only). Evaluation is not gated by this switch.
    """
    from src.common.env_parse import env_flag
    return env_flag(ENABLED_ENV)


class BudgetScopeType(str, Enum):
    SPACE = "space"
    AGENT = "agent"
    DEPARTMENT = "department"


class BudgetMetric(str, Enum):
    BILLED_CENTS = "billed_cents"
    ATTEMPTED_RUNS = "attempted_runs"
    TOKENS = "tokens"  # Jarvis adaptation: monthly_token_limit soft reminder
    # Jarvis adaptation: float-USD limits at 1e-6 precision (sub-cent).
    BILLED_MICRO_USD = "billed_micro_usd"


class BudgetWindowKind(str, Enum):
    CALENDAR_MONTH_UTC = "calendar_month_utc"
    LIFETIME = "lifetime"
    ROLLING_24H = "rolling_24h"
    ROLLING_72H = "rolling_72h"
    ROLLING_7D = "rolling_7d"


class UnpricedUsagePolicy(str, Enum):
    BLOCK = "block"
    ALLOW = "allow"


class BudgetStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    HARD_STOP = "hard_stop"


class BudgetThresholdType(str, Enum):
    SOFT = "soft"
    HARD = "hard"


class BudgetIncidentStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class BudgetIncidentResolutionAction(str, Enum):
    KEEP_PAUSED = "keep_paused"
    RAISE_BUDGET_AND_RESUME = "raise_budget_and_resume"


def _require_int(name: str, value: object) -> int:
    """Structural wire shape only; bounds are the TS core's verdict."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _client() -> Any:
    from src.dual_engine.budget import default_client

    return default_client()


def _call(method: str, space_id: str, params: dict[str, Any]) -> Any:
    """One TS dispatch; refusal maps to ValueError (the historical
    API contract), transport failure propagates fail-closed."""
    from src.dual_engine.budget import BudgetRefusalError, envelope_space_id

    try:
        return _client().call(method, envelope_space_id(space_id), params)
    except BudgetRefusalError as exc:
        raise ValueError(str(exc)) from exc


def _policy_payload(policy: "BudgetPolicy") -> dict[str, Any]:
    return {
        "policy_id": policy.policy_id,
        "scope_type": policy.scope_type.value,
        "scope_id": policy.scope_id,
        "space_id": policy.space_id,
        "metric": policy.metric.value,
        "window_kind": policy.window_kind.value,
        "amount": str(_require_int("amount", policy.amount)),
        "warn_percent": _require_int("warn_percent", policy.warn_percent),
        "hard_stop_enabled": bool(policy.hard_stop_enabled),
        "unpriced_usage_policy": policy.unpriced_usage_policy.value,
        "notify_enabled": bool(policy.notify_enabled),
        "is_active": bool(policy.is_active),
        "reservation_cents": (
            None
            if policy.reservation_cents is None
            else str(_require_int("reservation_cents", policy.reservation_cents))
        ),
    }


@dataclass(frozen=True)
class BudgetPolicy:
    """One budget policy (upstream BudgetPolicy, Jarvis scope adaptation).

    Construction validates through the TS core (validator bounds +
    scope/Space rules) and writes back the normalized ids; an
    invalid policy raises ValueError, an unavailable core raises
    fail-closed. No bound is judged in Python.
    """

    scope_type: BudgetScopeType
    amount: int
    scope_id: str = ""
    space_id: str = ""
    metric: BudgetMetric = BudgetMetric.BILLED_CENTS
    window_kind: BudgetWindowKind = BudgetWindowKind.CALENDAR_MONTH_UTC
    warn_percent: int = 80
    hard_stop_enabled: bool = False
    unpriced_usage_policy: UnpricedUsagePolicy = UnpricedUsagePolicy.ALLOW
    notify_enabled: bool = True
    is_active: bool = True
    reservation_cents: Optional[int] = None
    policy_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "scope_type", BudgetScopeType(self.scope_type))
        object.__setattr__(self, "metric", BudgetMetric(self.metric))
        object.__setattr__(self, "window_kind", BudgetWindowKind(self.window_kind))
        object.__setattr__(
            self, "unpriced_usage_policy", UnpricedUsagePolicy(self.unpriced_usage_policy)
        )
        for _flag in ("hard_stop_enabled", "notify_enabled", "is_active"):
            if not isinstance(getattr(self, _flag), bool):
                # A stored "false" must never construct an active /
                # hard-stopping policy (policy-check 20261226).
                raise ValueError(f"{_flag} must be a boolean")
        _require_int("amount", self.amount)
        _require_int("warn_percent", self.warn_percent)
        if self.reservation_cents is not None:
            _require_int("reservation_cents", self.reservation_cents)
        if not self.policy_id:
            object.__setattr__(self, "policy_id", uuid.uuid4().hex)
        result = _call(
            "validate_policy", self.space_id,
            {"policy": _policy_payload(self)})
        normalized = result["policy"]
        object.__setattr__(self, "scope_id", normalized["scope_id"])
        object.__setattr__(self, "space_id", normalized["space_id"])
        object.__setattr__(self, "amount", int(normalized["amount"]))
        object.__setattr__(self, "warn_percent", int(normalized["warn_percent"]))
        object.__setattr__(
            self, "reservation_cents",
            None if normalized["reservation_cents"] is None
            else int(normalized["reservation_cents"]))


def _moment_ms(now: Optional[datetime]) -> int:
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (moment.astimezone(timezone.utc) - epoch) // timedelta(milliseconds=1)


def _from_ms(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)


def window_bounds(
    window_kind: BudgetWindowKind, now: Optional[datetime] = None
) -> tuple[Optional[datetime], Optional[datetime]]:
    """Return (window_start, window_end) in UTC; lifetime is unbounded.

    Judged by the TS core; this adapter only converts timestamps.
    """
    kind = BudgetWindowKind(window_kind)
    result = _call("window_bounds", "", {
        "window_kind": kind.value,
        "now_ms": _moment_ms(now),
    })
    return _from_ms(result["window_start_ms"]), _from_ms(result["window_end_ms"])


@dataclass(frozen=True)
class BudgetIncident:
    """Incident suggestion record (upstream BudgetIncident shape).

    Produced by TS evaluation only; nothing is persisted or
    enforced here.
    """

    policy_id: str
    scope_type: BudgetScopeType
    scope_id: str
    metric: BudgetMetric
    window_kind: BudgetWindowKind
    threshold_type: BudgetThresholdType
    amount_limit: int
    amount_observed: int
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None
    space_id: str = ""
    status: BudgetIncidentStatus = BudgetIncidentStatus.OPEN
    incident_id: str = ""

    def __post_init__(self) -> None:
        if not self.incident_id:
            object.__setattr__(self, "incident_id", uuid.uuid4().hex)


@dataclass(frozen=True)
class BudgetEvaluation:
    """Policy summary (upstream BudgetPolicySummary, read-only).

    Every field is the TS core's verdict, including
    ``recommended_action``; Python computes none of it.
    """

    policy_id: str
    scope_type: BudgetScopeType
    scope_id: str
    metric: BudgetMetric
    window_kind: BudgetWindowKind
    amount: int
    observed_amount: int
    remaining_amount: int
    utilization_percent: Optional[float]
    warn_percent: int
    hard_stop_enabled: bool
    unpriced_usage_policy: UnpricedUsagePolicy
    unpriced_event_count: int
    unpriced_usage_blocked: bool
    is_active: bool
    status: BudgetStatus
    threshold_type: Optional[BudgetThresholdType]
    window_start: Optional[datetime]
    window_end: Optional[datetime]
    incident: Optional[BudgetIncident] = None
    space_id: str = ""
    recommended_action: str = "none"


def _evaluation_from(raw: dict[str, Any]) -> BudgetEvaluation:
    incident_raw = raw.get("incident")
    incident = None
    if incident_raw is not None:
        incident = BudgetIncident(
            policy_id=incident_raw["policy_id"],
            scope_type=BudgetScopeType(incident_raw["scope_type"]),
            scope_id=incident_raw["scope_id"],
            metric=BudgetMetric(incident_raw["metric"]),
            window_kind=BudgetWindowKind(incident_raw["window_kind"]),
            threshold_type=BudgetThresholdType(incident_raw["threshold_type"]),
            amount_limit=int(incident_raw["amount_limit"]),
            amount_observed=int(incident_raw["amount_observed"]),
            space_id=incident_raw["space_id"],
            window_start=_from_ms(incident_raw["window_start_ms"]),
            window_end=_from_ms(incident_raw["window_end_ms"]),
            status=BudgetIncidentStatus(incident_raw["status"]),
        )
    return BudgetEvaluation(
        policy_id=raw["policy_id"],
        scope_type=BudgetScopeType(raw["scope_type"]),
        scope_id=raw["scope_id"],
        metric=BudgetMetric(raw["metric"]),
        window_kind=BudgetWindowKind(raw["window_kind"]),
        amount=int(raw["amount"]),
        space_id=raw["space_id"],
        observed_amount=int(raw["observed_amount"]),
        remaining_amount=int(raw["remaining_amount"]),
        utilization_percent=raw["utilization_percent"],
        warn_percent=int(raw["warn_percent"]),
        hard_stop_enabled=raw["hard_stop_enabled"] is True,
        unpriced_usage_policy=UnpricedUsagePolicy(raw["unpriced_usage_policy"]),
        unpriced_event_count=int(raw["unpriced_event_count"]),
        unpriced_usage_blocked=raw["unpriced_usage_blocked"] is True,
        is_active=raw["is_active"] is True,
        status=BudgetStatus(raw["status"]),
        threshold_type=(
            None if raw["threshold_type"] is None
            else BudgetThresholdType(raw["threshold_type"])),
        window_start=_from_ms(raw["window_start_ms"]),
        window_end=_from_ms(raw["window_end_ms"]),
        incident=incident,
        recommended_action=str(raw["recommended_action"]),
    )


def evaluate_budget(
    policy: BudgetPolicy,
    observed_amount: int,
    *,
    unpriced_event_count: int = 0,
    now: Optional[datetime] = None,
    enabled: Optional[bool] = None,
) -> BudgetEvaluation:
    """Evaluate observed usage against a policy via the TS core.

    Read-only, no side effects. The engine always runs by default
    (single evaluator); only an explicit enabled=False raises,
    preserving the old gate for callers that ask for it.
    budget_enabled() gates the true action (approval creation),
    not evaluation. Core unavailable raises fail-closed.
    """
    if enabled is False:
        raise PaperclipBudgetDisabled(
            f"{ENABLED_ENV} gate explicitly closed by caller (enabled=False)"
        )
    observed = _require_int("observed_amount", observed_amount)
    unpriced = _require_int("unpriced_event_count", unpriced_event_count)
    result = _call("evaluate", policy.space_id, {
        "policy": _policy_payload(policy),
        "observed_amount": str(observed),
        "unpriced_event_count": str(unpriced),
        "now_ms": _moment_ms(now),
    })
    return _evaluation_from(result["evaluation"])


def usd_to_micro(value: float) -> int:
    """USD float -> micro-USD int, HALF_UP (TS core judgement).

    The Python float repr is sent as decimal text so the TS core
    rounds exactly the decimal the former Python Decimal(str())
    contract rounded.
    """
    result = _call("usd_to_micro", "", {"usd": str(value)})
    return int(result["micro"])


def evaluate_usd_budget(
    *,
    limit_usd: float,
    observed_usd: float,
    scope_type: BudgetScopeType,
    scope_id: str,
    space_id: str = "",
    warn_percent: int = 80,
    unpriced_event_count: int = 0,
    window_kind: BudgetWindowKind = BudgetWindowKind.CALENDAR_MONTH_UTC,
    hard_stop_enabled: bool = False,
    is_active: bool = True,
    now: Optional[datetime] = None,
) -> BudgetEvaluation:
    """Evaluate a float-USD limit through the single TS engine.

    Sub-cent precision is preserved via BILLED_MICRO_USD; unpriced
    usage surfaces as a soft warning, never silently ok and never
    counted as 0. The verdict never blocks by itself -- callers own
    enforcement (soft reminder vs user-set hard limit).
    """
    result = _call("evaluate_usd", space_id, {
        "limit_usd": str(limit_usd),
        "observed_usd": str(observed_usd),
        "scope_type": BudgetScopeType(scope_type).value,
        "scope_id": scope_id,
        "space_id": space_id,
        "warn_percent": _require_int("warn_percent", warn_percent),
        "unpriced_event_count": int(unpriced_event_count or 0),
        "window_kind": BudgetWindowKind(window_kind).value,
        "hard_stop_enabled": bool(hard_stop_enabled),
        "is_active": bool(is_active),
        "policy_id": uuid.uuid4().hex,
        "now_ms": _moment_ms(now),
    })
    return _evaluation_from(result["evaluation"])


def evaluation_view(result: BudgetEvaluation) -> dict:
    """JSON-ready view of an evaluation (single shape for all surfaces)."""
    return {
        "source": "paperclip_budget_policy",
        "status": result.status.value,
        "threshold_type": (
            result.threshold_type.value if result.threshold_type else None),
        "scope_type": result.scope_type.value,
        "scope_id": result.scope_id,
        "space_id": result.space_id,
        "metric": result.metric.value,
        "window_kind": result.window_kind.value,
        "amount": result.amount,
        "observed_amount": result.observed_amount,
        "remaining_amount": result.remaining_amount,
        "utilization_percent": result.utilization_percent,
        "warn_percent": result.warn_percent,
        "hard_stop_enabled": result.hard_stop_enabled,
        "unpriced_event_count": result.unpriced_event_count,
        "unpriced_usage_blocked": result.unpriced_usage_blocked,
        "recommended_action": result.recommended_action,
        "window_start": (
            result.window_start.isoformat() if result.window_start else None),
        "window_end": (
            result.window_end.isoformat() if result.window_end else None),
    }


def validate_incident_resolution(
    action: BudgetIncidentResolutionAction, amount: Optional[int] = None
) -> BudgetIncidentResolutionAction:
    """Upstream rule, judged by the TS core: raise_budget_and_resume
    requires the new amount within the validator bound."""
    resolved = BudgetIncidentResolutionAction(action)
    result = _call("validate_incident_resolution", "", {
        "action": resolved.value,
        "amount": None if amount is None else str(_require_int("amount", amount)),
    })
    return BudgetIncidentResolutionAction(result["action"])
