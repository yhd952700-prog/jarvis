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
    space/agent/department, keyed by immutable IDs only; display
    names are never relationship keys. Every policy/evaluation/
    incident also carries space_id (upstream companyId): a space
    policy's scope_id must equal its space_id, and agent/department
    policies carry the owning Space so alerts/approvals can never
    leak across Spaces. Empty space_id means explicitly unbound.
  * Core-fusion B (2026-12-19): this engine is the single soft-budget
    evaluator for Jarvis (workbench advanced_config.budget_status is
    an adapter over evaluate_budget; the former a2a read-only view
    was deleted). Hughes boundary: no hard budget cap, over-limit is
    a soft reminder plus a real approval todo, never a pause/block.
    Jarvis wiring therefore always constructs hard_stop_enabled=False;
    the hard_stop status remains only as upstream shape fidelity for
    explicitly constructed policies in tests.
  * Unpriced usage is surfaced as a soft warning (never silently ok,
    never counted as 0, never blocked in Jarvis soft mode).
  * BudgetMetric.TOKENS is a Jarvis adaptation for the existing
    monthly_token_limit soft reminder (upstream: billed_cents /
    attempted_runs only).
  * Core-fusion batch2 B (2026-12-19): this engine is now the single
    budget evaluator for every Jarvis surface -- workbench soft
    limits, employee day/week/month limits (src/ai/budget.py), the
    src/cost/* managers/tracker, and a2a monthly caps. The former
    duplicate threshold comparisons in those modules were deleted;
    they are adapters that construct a policy and read the verdict.
    BudgetMetric.BILLED_MICRO_USD is a Jarvis adaptation preserving
    sub-cent precision (employee/cap limits are float USD rounded to
    1e-6 in their stores; cents would silently drop sub-cent limits
    and leak over-limit spend). Jarvis-adaptation metrics (tokens,
    billed_micro_usd) allow amounts up to 10**18; upstream metrics
    keep the upstream 2**31-1 validator bound. Evaluation never
    blocks work by itself: soft surfaces keep blocks_work=False;
    user-set employee/cap limits keep their caller-owned hard
    execution, decided from this engine's verdict.
  * No database, no second runtime, no new dependencies: pure
    standard-library dataclasses and functions. Persistence belongs
    to the existing Jarvis stores (a2a state dedup + workflow
    approvals).
  * JARVIS_PAPERCLIP_BUDGET_ENABLED defaults ON; explicit
    0/false/off/no is the rollback switch and disables only the
    true action (approval creation in config_consumption). The pure
    evaluation engine itself always runs -- it is the single
    evaluator, so disabling it would resurrect a duplicate engine.
    Passing enabled=False explicitly still raises
    PaperclipBudgetDisabled for callers that want the old gate.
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



class PaperclipBudgetDisabled(RuntimeError):
    """Raised when evaluation is attempted while the flag is off."""


def budget_enabled() -> bool:
    """True-action switch (approval creation); default ON.

    Explicit 0/false/off/no disables it (rollback to soft-notice
    only). Pure evaluation is not gated by this switch.
    """
    return os.environ.get(ENABLED_ENV, "").strip().lower() not in {
        "0", "false", "off", "no",
    }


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


#: Jarvis-adaptation metrics are not bound by the upstream cents
#: validator; token/micro amounts legitimately exceed 2**31-1.
_JARVIS_METRIC_MAX = 10 ** 18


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
        amount = _require_int("amount", self.amount)
        amount_max = (
            _JARVIS_METRIC_MAX
            if self.metric in (BudgetMetric.TOKENS, BudgetMetric.BILLED_MICRO_USD)
            else MAX_AMOUNT
        )
        if amount < 0 or amount > amount_max:
            raise ValueError(f"amount must be in [0, {amount_max}]")
        warn = _require_int("warn_percent", self.warn_percent)
        if warn < 1 or warn > 99:
            raise ValueError("warn_percent must be in [1, 99]")
        if self.reservation_cents is not None:
            reservation = _require_int("reservation_cents", self.reservation_cents)
            if reservation < 0:
                raise ValueError("reservation_cents must be nonnegative")
        scope_id = (self.scope_id or "").strip()
        space_id = (self.space_id or "").strip()
        if not scope_id or scope_id == "global":
            # "global" was the pre-fusion scope that dropped the
            # Space dimension; never accept it as an id again.
            raise ValueError(
                f"scope_id (immutable {self.scope_type.value} id) is required "
                f"for scope_type={self.scope_type.value}"
            )
        if self.scope_type is BudgetScopeType.SPACE:
            if space_id and space_id != scope_id:
                raise ValueError("space policy scope_id must equal space_id")
            space_id = scope_id
        object.__setattr__(self, "scope_id", scope_id)
        object.__setattr__(self, "space_id", space_id)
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
    space_id: str = ""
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
    space_id: str = ""

    @property
    def recommended_action(self) -> str:
        """Approval-facing recommendation; never an enforcement action."""
        if not self.is_active:
            return "none_inactive"
        if self.status is BudgetStatus.HARD_STOP:
            return "request_approval_to_pause_or_raise_budget"
        if self.status is BudgetStatus.WARNING:
            over_limit = self.observed_amount >= self.amount and (
                self.amount > 0 or self.observed_amount > 0)
            if over_limit:
                return "request_approval_soft_limit"
            if self.unpriced_event_count > 0:
                return "request_approval_unpriced_usage"
            return "notify"
        return "none"


def evaluate_budget(
    policy: BudgetPolicy,
    observed_amount: int,
    *,
    unpriced_event_count: int = 0,
    now: Optional[datetime] = None,
    enabled: Optional[bool] = None,
) -> BudgetEvaluation:
    """Evaluate observed usage against a policy. Read-only, no side effects.

    The engine always runs by default (single evaluator); only an
    explicit enabled=False raises, preserving the old gate for
    callers that ask for it. budget_enabled() gates the true action
    (approval creation), not evaluation.
    """
    if enabled is False:
        raise PaperclipBudgetDisabled(
            f"{ENABLED_ENV} gate explicitly closed by caller (enabled=False)"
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
        elif unpriced > 0:
            # Jarvis soft mode: unpriced usage is surfaced, never
            # silently ok and never blocked (unpriced_usage_blocked
            # still reports the upstream BLOCK policy verdict).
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
            space_id=policy.space_id,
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
        space_id=policy.space_id,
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


def usd_to_micro(value: float) -> int:
    """USD float -> micro-USD int, HALF_UP (banker's rounding misjudges)."""
    from decimal import ROUND_HALF_UP, Decimal

    return int((Decimal(str(value)) * 1_000_000).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))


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
    """Evaluate a float-USD limit through the single engine.

    Sub-cent precision is preserved via BILLED_MICRO_USD; unpriced
    usage surfaces as a soft warning, never silently ok and never
    counted as 0. The verdict never blocks by itself -- callers own
    enforcement (soft reminder vs user-set hard limit).
    """
    policy = BudgetPolicy(
        scope_type=scope_type,
        scope_id=scope_id,
        space_id=space_id,
        amount=max(0, usd_to_micro(limit_usd)),
        metric=BudgetMetric.BILLED_MICRO_USD,
        window_kind=window_kind,
        warn_percent=warn_percent,
        hard_stop_enabled=hard_stop_enabled,
        is_active=is_active,
    )
    return evaluate_budget(
        policy,
        max(0, usd_to_micro(observed_usd)),
        unpriced_event_count=max(0, int(unpriced_event_count or 0)),
        now=now,
    )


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
    """Upstream rule: raise_budget_and_resume requires the new amount."""
    resolved = BudgetIncidentResolutionAction(action)
    if resolved is BudgetIncidentResolutionAction.RAISE_BUDGET_AND_RESUME:
        if amount is None:
            raise ValueError("amount is required when raising a budget")
        value = _require_int("amount", amount)
        if value < 0 or value > MAX_AMOUNT:
            raise ValueError(f"amount must be in [0, {MAX_AMOUNT}]")
    return resolved
