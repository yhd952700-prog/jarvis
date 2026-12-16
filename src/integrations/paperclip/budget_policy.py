"""Budget policy evaluation, adapted for Jarvis from Paperclip.

Provenance
----------
Upstream project : Paperclip (paperclipai/paperclip)
Upstream commit  : 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
Upstream paths   : packages/shared/src/types/budget.ts,
                   packages/shared/src/validators/budget.ts,
                   packages/shared/src/constants.ts (budget enums)
License          : MIT, Copyright (c) 2025 Paperclip AI
                   (full text in THIRD_PARTY_NOTICES.md beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

What was ported (behaviour, re-implemented for Jarvis; no upstream code
copied verbatim and no upstream code executed):
  * a budget policy shape: scope, metric, window kind, amount,
    warnPercent, hardStopEnabled, unpricedUsagePolicy (block|allow),
    notifyEnabled, isActive;
  * validator bounds: amount is an integer in [0, 2**31 - 1],
    warnPercent is an integer in [1, 99], defaults metric=billed_cents
    and windowKind=calendar_month_utc;
  * a policy summary evaluation: observed amount, remaining amount,
    utilization percent, status ok|warning|hard_stop, soft|hard
    threshold, unpriced-usage blocked flag, window bounds;
  * an incident record shape (open|resolved|dismissed, soft|hard
    threshold, keep_paused|raise_budget_and_resume resolutions, the
    latter requiring a new amount);
  * window kinds calendar_month_utc / lifetime / rolling_24h /
    rolling_72h / rolling_7d.

Jarvis adaptations (modification record):
  * Upstream scopes company/agent/project become Jarvis scopes
    global/agent/department, keyed by immutable IDs only (agent_id /
    department_id); display names are never relationship keys. The
    global scope uses the fixed scope_id "global".
  * Read-only metering first: evaluation only produces a summary and,
    when a threshold is crossed, an incident *suggestion* record. It
    never pauses an agent, blocks a run, or writes anywhere. Turning
    hard_stop into real interception requires integration review and
    Hughes acceptance; until then hard_stop is a reported status plus
    an approval recommendation, not an enforcement action.
  * No database, no second runtime, no new dependencies: pure
    standard-library dataclasses and functions. Persistence, if ever
    enabled, belongs to the existing Jarvis cost/budget stores.
  * Feature flag JARVIS_PAPERCLIP_BUDGET_ENABLED, default OFF.
    Evaluating while the flag is off raises PaperclipBudgetDisabled
    unless the caller passes enabled=True explicitly (tests / approved
    wiring). Policy validation itself is pure and always available.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional

ENABLED_ENV = "JARVIS_PAPERCLIP_BUDGET_ENABLED"

# Upstream validator bound: amount int, nonnegative, max 2_147_483_647.
MAX_AMOUNT = 2_147_483_647
GLOBAL_SCOPE_ID = "global"


class PaperclipBudgetDisabled(RuntimeError):
    """Raised when evaluation is attempted while the flag is off."""


def budget_enabled() -> bool:
    return os.environ.get(ENABLED_ENV, "").strip().lower() in {"1", "true", "yes", "on"}


class BudgetScopeType(str, Enum):
    GLOBAL = "global"
    AGENT = "agent"
    DEPARTMENT = "department"


class BudgetMetric(str, Enum):
    BILLED_CENTS = "billed_cents"
    ATTEMPTED_RUNS = "attempted_runs"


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


_ROLLING_DELTAS = {
    BudgetWindowKind.ROLLING_24H: timedelta(hours=24),
    BudgetWindowKind.ROLLING_72H: timedelta(hours=72),
    BudgetWindowKind.ROLLING_7D: timedelta(days=7),
}


def _require_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


@dataclass(frozen=True)
class BudgetPolicy:
    """One budget policy (upstream BudgetPolicy, Jarvis scope adaptation)."""

    scope_type: BudgetScopeType
    amount: int
    scope_id: str = GLOBAL_SCOPE_ID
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
        amount = _require_int("amount", self.amount)
        if amount < 0 or amount > MAX_AMOUNT:
            raise ValueError(f"amount must be in [0, {MAX_AMOUNT}]")
        warn = _require_int("warn_percent", self.warn_percent)
        if warn < 1 or warn > 99:
            raise ValueError("warn_percent must be in [1, 99]")
        if self.reservation_cents is not None:
            reservation = _require_int("reservation_cents", self.reservation_cents)
            if reservation < 0:
                raise ValueError("reservation_cents must be nonnegative")
        scope_id = (self.scope_id or "").strip()
        if self.scope_type is BudgetScopeType.GLOBAL:
            scope_id = GLOBAL_SCOPE_ID
        elif not scope_id or scope_id == GLOBAL_SCOPE_ID:
            raise ValueError(
                f"scope_id (immutable {self.scope_type.value} id) is required "
                f"for scope_type={self.scope_type.value}"
            )
        object.__setattr__(self, "scope_id", scope_id)
        if not self.policy_id:
            object.__setattr__(self, "policy_id", uuid.uuid4().hex)


def window_bounds(
    window_kind: BudgetWindowKind, now: Optional[datetime] = None
) -> tuple[Optional[datetime], Optional[datetime]]:
    """Return (window_start, window_end) in UTC; lifetime is unbounded."""
    kind = BudgetWindowKind(window_kind)
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc)
    if kind is BudgetWindowKind.LIFETIME:
        return None, None
    if kind is BudgetWindowKind.CALENDAR_MONTH_UTC:
        start = moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if start.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)
        return start, end
    delta = _ROLLING_DELTAS[kind]
    return moment - delta, moment


@dataclass(frozen=True)
class BudgetIncident:
    """Incident suggestion record (upstream BudgetIncident shape).

    Produced by evaluation only; nothing is persisted or enforced here.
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
    status: BudgetIncidentStatus = BudgetIncidentStatus.OPEN
    incident_id: str = ""

    def __post_init__(self) -> None:
        if not self.incident_id:
            object.__setattr__(self, "incident_id", uuid.uuid4().hex)


@dataclass(frozen=True)
class BudgetEvaluation:
    """Policy summary (upstream BudgetPolicySummary, read-only)."""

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

    @property
    def recommended_action(self) -> str:
        """Approval-facing recommendation; never an enforcement action."""
        if not self.is_active:
            return "none_inactive"
        if self.status is BudgetStatus.HARD_STOP:
            return "request_approval_to_pause_or_raise_budget"
        if self.unpriced_usage_blocked:
            return "request_approval_unpriced_usage"
        if self.status is BudgetStatus.WARNING:
            return "notify" if self.amount else "request_approval_to_raise_budget"
        return "none"


def evaluate_budget(
    policy: BudgetPolicy,
    observed_amount: int,
    *,
    unpriced_event_count: int = 0,
    now: Optional[datetime] = None,
    enabled: Optional[bool] = None,
) -> BudgetEvaluation:
    """Evaluate observed usage against a policy. Read-only, no side effects."""
    if enabled is None:
        enabled = budget_enabled()
    if not enabled:
        raise PaperclipBudgetDisabled(
            f"{ENABLED_ENV} is off; pass enabled=True only for tests or approved wiring"
        )
    observed = _require_int("observed_amount", observed_amount)
    if observed < 0:
        raise ValueError("observed_amount must be nonnegative")
    unpriced = _require_int("unpriced_event_count", unpriced_event_count)
    if unpriced < 0:
        raise ValueError("unpriced_event_count must be nonnegative")

    start, end = window_bounds(policy.window_kind, now)
    remaining = policy.amount - observed
    if policy.amount > 0:
        utilization: Optional[float] = round(observed * 100.0 / policy.amount, 4)
    else:
        utilization = None

    unpriced_blocked = bool(
        policy.is_active
        and policy.unpriced_usage_policy is UnpricedUsagePolicy.BLOCK
        and unpriced > 0
    )

    status = BudgetStatus.OK
    threshold: Optional[BudgetThresholdType] = None
    if policy.is_active:
        over_limit = observed >= policy.amount and (policy.amount > 0 or observed > 0)
        if over_limit and policy.hard_stop_enabled:
            status = BudgetStatus.HARD_STOP
            threshold = BudgetThresholdType.HARD
        elif over_limit or (
            utilization is not None and utilization >= policy.warn_percent
        ):
            status = BudgetStatus.WARNING
            threshold = BudgetThresholdType.SOFT
        elif unpriced_blocked:
            status = BudgetStatus.WARNING
            threshold = BudgetThresholdType.SOFT

    incident = None
    if threshold is not None:
        incident = BudgetIncident(
            policy_id=policy.policy_id,
            scope_type=policy.scope_type,
            scope_id=policy.scope_id,
            metric=policy.metric,
            window_kind=policy.window_kind,
            threshold_type=threshold,
            amount_limit=policy.amount,
            amount_observed=observed,
            window_start=start,
            window_end=end,
        )

    return BudgetEvaluation(
        policy_id=policy.policy_id,
        scope_type=policy.scope_type,
        scope_id=policy.scope_id,
        metric=policy.metric,
        window_kind=policy.window_kind,
        amount=policy.amount,
        observed_amount=observed,
        remaining_amount=remaining,
        utilization_percent=utilization,
        warn_percent=policy.warn_percent,
        hard_stop_enabled=policy.hard_stop_enabled,
        unpriced_usage_policy=policy.unpriced_usage_policy,
        unpriced_event_count=unpriced,
        unpriced_usage_blocked=unpriced_blocked,
        is_active=policy.is_active,
        status=status,
        threshold_type=threshold,
        window_start=start,
        window_end=end,
        incident=incident,
    )


def validate_incident_resolution(
    action: BudgetIncidentResolutionAction, amount: Optional[int] = None
) -> BudgetIncidentResolutionAction:
    """Upstream rule: raise_budget_and_resume requires the new amount."""
    resolved = BudgetIncidentResolutionAction(action)
    if resolved is BudgetIncidentResolutionAction.RAISE_BUDGET_AND_RESUME:
        if amount is None:
            raise ValueError("amount is required when raising a budget")
        value = _require_int("amount", amount)
        if value < 0 or value > MAX_AMOUNT:
            raise ValueError(f"amount must be in [0, {MAX_AMOUNT}]")
    return resolved
