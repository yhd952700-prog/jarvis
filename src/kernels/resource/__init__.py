"""Resource Kernel — CPU/Mem/Storage/Token/Time/$ Quotas

The Resource Kernel manages resource quotas and lifecycle across all kernels.
Handles allocation, release, monitoring, and enforcement of resource limits.

依据 Definition Lock §112: Resource Kernel 必须能够
- Define resource types (CPU, Memory, Storage, Token, Time, $)
- Allocate quotas with scope awareness
- Track usage and enforce limits
- Support quota inheritance and delegation
- Provide real-time usage metrics
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import logging
import os
import threading
import uuid

from src.kernels._crosscutting import kernel_action, mark_action_denied

_log = logging.getLogger(__name__)

# The system-wide default COST budget. It is deliberately overridable: the
# point of the cost guard is to have a budget that an operator can tighten,
# and "edit the source" is not an operator interface. The default value is
# unchanged so nothing moves until someone sets the variable.
DEFAULT_SYSTEM_COST_QUOTA = 100.0
COST_QUOTA_ENV = "JARVIS_DEFAULT_COST_QUOTA"


def default_system_cost_quota() -> float:
    """Read the system-wide default COST budget (env-overridable).

    Malformed or negative values fall back to :data:`DEFAULT_SYSTEM_COST_QUOTA`
    **with a warning** -- silently ignoring a typo'd budget would leave the
    guard running on a number nobody chose.
    """
    raw = os.environ.get(COST_QUOTA_ENV)
    if raw is None or not raw.strip():
        return DEFAULT_SYSTEM_COST_QUOTA
    from src.common.money_amount import finite_nonnegative
    value = finite_nonnegative(raw.strip())
    from src.common.limit_value import judged_quota_cost
    value = judged_quota_cost(value) if value is not None else None
    if value is None:
        # quota-check-d: the raw env value echoed verbatim
        # into the log (secret-shaped / 100k-char values
        # included); name the variable, never its content.
        _log.warning(
            "%s is not a finite non-negative number; "
            "falling back to the default COST quota %.1f",
            COST_QUOTA_ENV, DEFAULT_SYSTEM_COST_QUOTA,
        )
        return DEFAULT_SYSTEM_COST_QUOTA
    return value


class ResourceType(str, Enum):
    """Resource types managed by the kernel."""
    CPU = "cpu"           # CPU cores/percentage
    MEMORY = "memory"     # Memory in bytes
    STORAGE = "storage"   # Disk storage in bytes
    TOKEN = "token"       # LLM token budget
    TIME = "time"         # Time budget in seconds
    COST = "cost"         # Monetary cost in USD


class ResourceScope(str, Enum):
    """Resource quota scope L0-L7."""
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"
    L4 = "L4"
    L5 = "L5"
    L6 = "L6"
    L7 = "L7"


def _judged_owner(value: Any) -> Optional[str]:
    from src.common.limit_value import judged_quota_owner
    return judged_quota_owner(value)


def _judged_metadata(value: Any) -> Dict[str, Any]:
    from src.common.limit_value import judged_quota_metadata
    return judged_quota_metadata(value)


def _scope_or_none(value: Any) -> Optional["ResourceScope"]:
    return value if isinstance(value, ResourceScope) else None


def _type_or_none(value: Any) -> Optional["ResourceType"]:
    return value if isinstance(value, ResourceType) else None


def _quota_number(value: Any) -> Optional[float]:
    """Normalized quota number via the money-amount authority.

    Finite and >= 0, never bool/NaN/Inf/negative; numeric strings
    convert (existing setter contract). ``None`` means unusable.
    """
    from src.common.money_amount import finite_nonnegative

    return finite_nonnegative(value)


@dataclass
class Quota:
    """Resource quota definition."""
    resource_type: ResourceType
    scope: ResourceScope
    owner: str  # kernel, agent, or component
    limit: float  # Maximum allowed
    used: float = 0.0  # Currently used
    reserved: float = 0.0  # Reserved but not yet used
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def __post_init__(self) -> None:
        if _scope_or_none(self.scope) is None:
            raise ValueError("quota scope is invalid")
        if _type_or_none(self.resource_type) is None:
            raise ValueError("quota resource type is invalid")
        owner = _judged_owner(self.owner)
        if owner is None:
            raise ValueError("quota owner is invalid")
        self.owner = owner
        self.metadata = _judged_metadata(self.metadata)
        # quota-check-d: garbage timestamps (secret-shaped
        # strings included) rode a directly built quota and
        # echoed in repr/snapshots; exact datetime only.
        for name in ("created_at", "updated_at"):
            if type(getattr(self, name)) is not datetime:
                raise ValueError(f"quota {name} is invalid")
        # A NaN/Inf/negative/bool limit is not an unlimited quota and
        # a negative used/reserved must not grant capacity.
        for name in ("limit", "used", "reserved"):
            value = _quota_number(getattr(self, name))
            if value is None:
                raise ValueError(
                    f"quota {name} must be finite and >= 0")
            setattr(self, name, value)
        # quota-check-d: a 1e308 limit is unlimited wearing a
        # number for every resource type; per-type ceiling
        # judgement delegates to the limit authority.
        from src.common.limit_value import judged_quota_limit
        if judged_quota_limit(
                self.limit, self.resource_type.value) is None:
            raise ValueError("quota limit exceeds its ceiling")

    @property
    def available(self) -> float:
        from src.common.limit_value import judged_quota_limit
        limit = judged_quota_limit(
            _quota_number(self.limit),
            self.resource_type.value
            if _type_or_none(self.resource_type) else None)
        used = _quota_number(self.used)
        reserved = _quota_number(self.reserved)
        if limit is None or used is None or reserved is None:
            return 0.0  # mutated bad stored value reads exhausted
        return max(0.0, min(limit, limit - used - reserved))

    @property
    def utilization(self) -> float:
        from src.common.limit_value import judged_quota_limit
        limit = judged_quota_limit(
            _quota_number(self.limit),
            self.resource_type.value
            if _type_or_none(self.resource_type) else None)
        used = _quota_number(self.used)
        reserved = _quota_number(self.reserved)
        if limit is None or used is None or reserved is None:
            return 1.0
        if limit <= 0:
            return 0.0
        # resource-check: used+reserved overflowed to inf for
        # huge buckets; ratio per bucket saturates finite.
        ratio = used / limit + reserved / limit
        return ratio if ratio == ratio and ratio != float("inf") else 1e308

    @property
    def is_exhausted(self) -> bool:
        return self.available <= 0

    def can_allocate(self, amount: float) -> bool:
        value = _quota_number(amount)
        if value is None or value <= 0:
            return False
        return self.available >= value


@dataclass
class Allocation:
    """Active resource allocation."""
    id: str
    quota_id: str  # References the quota
    amount: float
    owner: str
    purpose: str
    created_at: datetime = field(default_factory=utc_now)
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    #: True once ``commit`` has moved this allocation's amount from the quota's
    #: ``reserved`` bucket into ``used``. ``release`` needs it to know which
    #: bucket actually holds the capacity -- see the release() docstring.
    committed: bool = False


@dataclass
class ResourceUsage:
    """Resource usage snapshot."""
    resource_type: ResourceType
    scope: ResourceScope
    owner: str
    limit: float
    used: float
    reserved: float
    available: float
    utilization: float
    allocations: List[Allocation]
    timestamp: datetime = field(default_factory=utc_now)


class ResourceQuotaManager(Kernel):
    """Manages resource quotas and allocations."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self):
        self._quotas: Dict[str, Quota] = {}  # key: {scope}:{owner}:{resource_type}
        self._allocations: Dict[str, Allocation] = {}  # allocation_id -> Allocation
        self._owner_quotas: Dict[str, Set[str]] = {}  # owner -> set of quota_keys
        self._lock = threading.RLock()

        # Initialize default system quotas
        self._init_default_quotas()

    def _quota_key(self, scope: ResourceScope, owner: str, resource_type: ResourceType) -> str:
        return f"{scope.value}:{owner}:{resource_type.value}"

    def _init_default_quotas(self) -> None:
        """Initialize default system quotas."""
        defaults = [
            # System-wide defaults
            (ResourceScope.L3, "system", ResourceType.CPU, 16.0),
            (ResourceScope.L3, "system", ResourceType.MEMORY, 32 * 1024**3),  # 32 GB
            (ResourceScope.L3, "system", ResourceType.STORAGE, 500 * 1024**3),  # 500 GB
            (ResourceScope.L3, "system", ResourceType.TOKEN, 1_000_000),
            (ResourceScope.L3, "system", ResourceType.TIME, 3600.0),  # 1 hour
            (ResourceScope.L3, "system", ResourceType.COST, default_system_cost_quota()),
        ]

        for scope, owner, rtype, limit in defaults:
            self.create_quota(scope, owner, rtype, limit)

    @kernel_action("resource.create_quota")
    def create_quota(
        self,
        scope: ResourceScope,
        owner: str,
        resource_type: ResourceType,
        limit: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Quota:
        """Create or update a resource quota."""
        normalized = _quota_number(limit)
        if normalized is None:
            raise ValueError("quota limit must be finite and >= 0")
        limit = normalized
        if _scope_or_none(scope) is None:
            raise ValueError("quota scope is invalid")
        if _type_or_none(resource_type) is None:
            raise ValueError("quota resource type is invalid")
        judged_owner = _judged_owner(owner)
        if judged_owner is None:
            raise ValueError("quota owner is invalid")
        owner = judged_owner
        from src.common.limit_value import judged_quota_limit
        if judged_quota_limit(limit, resource_type.value) is None:
            raise ValueError("quota limit exceeds its ceiling")
        clean_metadata = _judged_metadata(metadata)
        key = self._quota_key(scope, owner, resource_type)

        with self._lock:
            if key in self._quotas:
                quota = self._quotas[key]
                quota.limit = limit
                quota.metadata = clean_metadata
                quota.updated_at = utc_now()
            else:
                quota = Quota(
                    resource_type=resource_type,
                    scope=scope,
                    owner=owner,
                    limit=limit,
                    metadata=clean_metadata,
                )
                self._quotas[key] = quota

                # Update owner index
                if owner not in self._owner_quotas:
                    self._owner_quotas[owner] = set()
                self._owner_quotas[owner].add(key)

            return quota

    def get_quota(
        self,
        scope: ResourceScope,
        owner: str,
        resource_type: ResourceType
    ) -> Optional[Quota]:
        """Get quota by scope, owner, and resource type."""
        if _scope_or_none(scope) is None or _type_or_none(resource_type) is None:
            return None
        judged_owner = _judged_owner(owner)
        if judged_owner is None:
            return None
        key = self._quota_key(scope, judged_owner, resource_type)
        with self._lock:
            return self._quotas.get(key)

    @kernel_action("resource.allocate")
    def allocate(
        self,
        resource_type: ResourceType,
        amount: float,
        scope: ResourceScope,
        owner: str,
        purpose: str = "",
        expires_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Allocation]:
        """Allocate resources from quota."""
        normalized = _quota_number(amount)
        if normalized is None or normalized <= 0:
            mark_action_denied("allocate rejected: amount must be finite and > 0")
            return None
        amount = normalized
        if _scope_or_none(scope) is None or _type_or_none(resource_type) is None:
            mark_action_denied("allocate rejected: scope or resource type is invalid")
            return None
        judged_owner = _judged_owner(owner)
        if judged_owner is None:
            mark_action_denied("allocate rejected: owner is invalid")
            return None
        owner = judged_owner
        from src.common.limit_value import (
            judged_quota_expiry, judged_quota_purpose)
        purpose = judged_quota_purpose(purpose)
        expiry = judged_quota_expiry(expires_at, utc_now())
        if expiry is False:
            mark_action_denied("allocate rejected: expiry is invalid or past")
            return None
        expires_at = expiry
        clean_metadata = _judged_metadata(metadata)

        quota = self.get_quota(scope, owner, resource_type)
        if not quota:
            # Try to find parent scope quota (L3 -> L2 -> L1 -> L0)
            quota = self._find_parent_quota(scope, owner, resource_type, amount)
            if not quota:
                mark_action_denied("allocate rejected: no quota in scope or any parent scope")
                return None

        if not quota.can_allocate(amount):
            mark_action_denied(
                f"allocate rejected: insufficient quota "
                f"(available={quota.available}, requested={amount})"
            )
            return None

        with self._lock:
            if not quota.can_allocate(amount):
                mark_action_denied("allocate rejected: insufficient quota")
                return None
            # Reserve from quota
            quota.reserved = _quota_number(quota.reserved) + amount
            quota.updated_at = utc_now()

            # Create allocation.
            #
            # ``quota_id`` must point at the quota that was actually charged:
            # ``_find_parent_quota`` above may have returned a quota living in a
            # PARENT scope. Using the requested scope's key here produced an id
            # that no quota answers to, so commit()/release() could never resolve
            # it and the parent quota's ``reserved`` leaked forever.
            # resource-check: 8 hex chars (32 bits) collide and
            # silently overwrite a live allocation, leaking its
            # reserved bucket.  Full id, unique in the table.
            alloc_id = uuid.uuid4().hex
            while alloc_id in self._allocations:
                alloc_id = uuid.uuid4().hex
            allocation = Allocation(
                id=alloc_id,
                quota_id=self._quota_key(quota.scope, quota.owner, quota.resource_type),
                amount=amount,
                owner=owner,
                purpose=purpose,
                expires_at=expires_at,
                metadata=clean_metadata,
            )
            self._allocations[allocation.id] = allocation

            return allocation

    def _find_parent_quota(
        self,
        scope: ResourceScope,
        owner: str,
        resource_type: ResourceType,
        amount: float = 0.001
    ) -> Optional[Quota]:
        """Find quota in parent scope (higher number = more autonomy)."""
        scope_order = [ResourceScope.L0, ResourceScope.L1, ResourceScope.L2,
                       ResourceScope.L3, ResourceScope.L4, ResourceScope.L5,
                       ResourceScope.L6, ResourceScope.L7]
        try:
            idx = scope_order.index(scope)
            # Look in higher scopes (more autonomy)
            for i in range(idx + 1, len(scope_order)):
                parent_scope = scope_order[i]
                quota = self.get_quota(parent_scope, owner, resource_type)
                if quota and quota.can_allocate(amount):  # quota-check-b: skip insufficient parents
                    return quota
        except ValueError:
            pass
        return None

    @kernel_action("resource.commit")
    def commit(self, allocation_id: str) -> bool:
        """Commit a reserved allocation (move from reserved to used)."""
        from src.common.limit_value import judged_allocation_id
        allocation_id = judged_allocation_id(allocation_id)
        if allocation_id is None:
            mark_action_denied("commit rejected: allocation id is invalid")
            return False
        with self._lock:
            allocation = self._allocations.get(allocation_id)
            if not allocation:
                mark_action_denied(f"commit rejected: unknown allocation {allocation_id!r}")
                return False

            quota = self._quotas.get(allocation.quota_id)
            if not quota:
                mark_action_denied(
                    f"commit rejected: quota {allocation.quota_id!r} no longer exists"
                )
                return False

            # Explicit idempotency: an already-committed allocation must not
            # charge ``used`` a second time.
            if allocation.committed:
                mark_action_denied(f"commit rejected: allocation {allocation_id!r} already committed")
                return False

            from src.common.limit_value import judged_quota_expiry
            if allocation.expires_at is not None and judged_quota_expiry(
                    allocation.expires_at, utc_now()) is False:
                mark_action_denied("commit rejected: allocation expired")
                return False
            amount = _quota_number(allocation.amount)
            if amount is None or amount <= 0:
                mark_action_denied(
                    "commit rejected: allocation amount must be finite and > 0")
                return False
            if (_quota_number(quota.reserved) is None
                    or _quota_number(quota.used) is None):
                mark_action_denied("commit rejected: quota buckets are invalid")
                return False
            allocation.amount = amount

            # Move from reserved to used.  Judged bucket numbers
            # only: a mutated string bucket crashed the raw
            # comparison (quota-check-b).
            reserved = _quota_number(quota.reserved)
            used = _quota_number(quota.used)
            if reserved < amount:
                mark_action_denied(
                    f"commit rejected: reserved {reserved} < amount {amount}"
                )
                return False

            quota.reserved = reserved - amount
            # resource-check-b: used+amount overflowed to inf
            # for huge buckets; an inf bucket can never release.
            quota.used = min(used + amount, 1e308)
            quota.updated_at = utc_now()
            allocation.committed = True

            return True

    @kernel_action("resource.account_spend")
    def account_spend(
        self,
        resource_type: ResourceType,
        amount: float,
        owner: str,
    ) -> int:
        """Record an *already incurred* spend against ``owner``'s quotas.

        Deliberately narrower than ``allocate`` / ``commit``: it only ever moves
        ``used`` upwards, so it can never grant capacity. ``resource.release``
        -- which moves ``used`` *downwards* and therefore *grants* capacity --
        is already pre-approved for the internal service, so this is the more
        conservative direction of the two.

        It exists because the cost guard reads ``available``: with no caller
        recording spend, ``used`` stays at 0 forever and the guard only bites
        when a quota is set artificially tight (see
        ``docs/QUOTA-ACCOUNTING-DESIGN.md``).

        Returns the number of quotas charged (0 when none matched), and never
        raises -- bookkeeping must not be able to break the turn that incurred it.
        """
        normalized = _quota_number(amount)
        if normalized is None or normalized <= 0:
            return 0
        amount = normalized
        if _type_or_none(resource_type) is None or _judged_owner(owner) is None:
            return 0

        try:
            quotas = [
                q
                for q in self.get_all_quotas(owner)
                if q.resource_type == resource_type
            ]
        except Exception:  # pragma: no cover - defensive
            return 0

        if not quotas:
            return 0

        charged = 0
        with self._lock:
            for quota in quotas:
                used = _quota_number(quota.used)
                if used is None:
                    continue  # mutated bucket: fail closed, never crash
                # resource-check-b: saturate finite, never inf.
                quota.used = min(used + amount, 1e308)
                quota.updated_at = utc_now()
                charged += 1
        return charged

    @kernel_action("resource.release")
    def release(
        self,
        resource_type: ResourceType,
        amount: float,
        scope: ResourceScope,
        owner: str,
        allocation_id: Optional[str] = None
    ) -> bool:
        """Release resources back to quota.

        With an ``allocation_id`` the capacity must be returned from whichever
        bucket actually holds it: ``allocate`` puts it in ``reserved`` and only
        ``commit`` moves it to ``used``. The old code always decremented
        ``used``, so releasing an un-committed reservation changed nothing --
        yet it still returned ``True``, silently reporting a release that never
        happened and leaking ``reserved`` forever. A release that frees nothing
        now reports ``False`` so callers can tell the difference.
        """
        normalized = _quota_number(amount)
        if normalized is None or normalized <= 0:
            mark_action_denied("release rejected: amount must be finite and > 0")
            return False
        amount = normalized
        if allocation_id is not None:
            from src.common.limit_value import judged_allocation_id
            allocation_id = judged_allocation_id(allocation_id)
            if allocation_id is None:
                mark_action_denied("release rejected: allocation id is invalid")
                return False
        if _scope_or_none(scope) is None or _type_or_none(resource_type) is None:
            mark_action_denied("release rejected: scope or resource type is invalid")
            return False
        judged_owner = _judged_owner(owner)
        if judged_owner is None:
            mark_action_denied("release rejected: owner is invalid")
            return False
        owner = judged_owner
        with self._lock:
            if allocation_id:
                allocation = self._allocations.get(allocation_id)
                if not allocation:
                    mark_action_denied(f"release rejected: unknown allocation {allocation_id!r}")
                    return False

                quota = self._quotas.get(allocation.quota_id)
                if not quota:
                    mark_action_denied(
                        f"release rejected: quota {allocation.quota_id!r} no longer exists"
                    )
                    return False
                # quota-check-b: a release naming another owner /
                # scope / type freed this allocation anyway, and
                # an amount above the allocation freed other
                # allocations' reserve.  Match and cap.
                _order = list(ResourceScope)
                if (allocation.owner != owner
                        or _order.index(quota.scope) < _order.index(scope)
                        or quota.resource_type != resource_type):
                    mark_action_denied(
                        "release rejected: allocation does not match "
                        "owner/scope/resource type")
                    return False
                alloc_cap = _quota_number(allocation.amount)
                if alloc_cap is None or alloc_cap <= 0:
                    mark_action_denied(
                        "release rejected: allocation amount is invalid")
                    return False
                amount = min(amount, alloc_cap)

                # Release from the bucket that actually holds the capacity.
                bucket = _quota_number(
                    quota.used if allocation.committed else quota.reserved)
                if bucket is None:
                    mark_action_denied("release rejected: quota bucket is invalid")
                    return False
                if allocation.committed:
                    release_amount = min(amount, bucket)
                    if release_amount <= 0:
                        mark_action_denied("release rejected: nothing committed to release")
                        return False
                    quota.used = bucket - release_amount
                else:
                    release_amount = min(amount, bucket)
                    if release_amount <= 0:
                        mark_action_denied("release rejected: nothing reserved to release")
                        return False
                    quota.reserved = bucket - release_amount
                quota.updated_at = utc_now()

                # Remove allocation if fully released
                alloc_amount = _quota_number(allocation.amount)
                if alloc_amount is None:
                    del self._allocations[allocation_id]
                elif alloc_amount <= release_amount:
                    del self._allocations[allocation_id]
                else:
                    allocation.amount = alloc_amount - release_amount

                return True

            # Release without specific allocation - find matching
            quota = self.get_quota(scope, owner, resource_type)
            if not quota:
                mark_action_denied(f"release rejected: no quota for {scope.value}/{owner}/{resource_type.value}")
                return False

            used = _quota_number(quota.used)
            if used is None:
                mark_action_denied("release rejected: quota bucket is invalid")
                return False
            release_amount = min(amount, used)
            if release_amount <= 0:
                # Nothing to release: report it honestly rather than dressing a
                # no-op up as success. HC-01 must not record this as a success.
                mark_action_denied("release rejected: nothing to release")
                return False
            quota.used = used - release_amount
            quota.updated_at = utc_now()

            return True

    def get_usage(
        self,
        scope: Optional[ResourceScope] = None,
        owner: Optional[str] = None,
        resource_type: Optional[ResourceType] = None
    ) -> List[ResourceUsage]:
        """Get resource usage with optional filters."""
        if scope is not None and _scope_or_none(scope) is None:
            return []
        if resource_type is not None and _type_or_none(resource_type) is None:
            return []
        if owner is not None:
            owner = _judged_owner(owner)
            if owner is None:
                return []
        with self._lock:
            results = []

            for quota in self._quotas.values():
                if _scope_or_none(quota.scope) is None:
                    continue
                if _type_or_none(quota.resource_type) is None:
                    continue
                if _judged_owner(quota.owner) is None:
                    continue
                if scope and quota.scope != scope:
                    continue
                if owner and quota.owner != owner:
                    continue
                if resource_type and quota.resource_type != resource_type:
                    continue

                # Find allocations for this quota.  Snapshot copies
                # only, judged: a mutated stored allocation echoed
                # its shadow owner and secret purpose verbatim
                # (resource-check); live objects never leave here.
                from src.common.limit_value import (
                    judged_allocation_id, judged_quota_limit,
                    judged_quota_purpose)
                _key = self._quota_key(
                    quota.scope, quota.owner, quota.resource_type)
                quota_allocations = [
                    Allocation(
                        # quota-check-d: snapshot id/timestamps
                        # echoed mutated secret values verbatim;
                        # judge id, reconstruct quota_id from
                        # the matched key, exact datetimes only.
                        id=judged_allocation_id(a.id) or "",
                        quota_id=_key,
                        amount=_quota_number(a.amount) or 0.0,
                        owner=_judged_owner(a.owner) or "",
                        purpose=judged_quota_purpose(a.purpose),
                        created_at=(a.created_at
                                    if type(a.created_at) is datetime
                                    else utc_now()),
                        expires_at=(a.expires_at
                                    if type(a.expires_at) is datetime
                                    else None),
                        metadata=_judged_metadata(a.metadata),
                        committed=a.committed is True,
                    )
                    for a in self._allocations.values()
                    if a.quota_id == _key
                ]

                usage = ResourceUsage(
                    resource_type=quota.resource_type,
                    scope=quota.scope,
                    owner=_judged_owner(quota.owner) or "",
                    limit=judged_quota_limit(
                        _quota_number(quota.limit),
                        quota.resource_type.value) or 0.0,
                    used=_quota_number(quota.used) or 0.0,
                    reserved=_quota_number(quota.reserved) or 0.0,
                    available=quota.available,
                    utilization=quota.utilization,
                    allocations=quota_allocations,
                )
                results.append(usage)

            return results

    def get_all_quotas(self, owner: Optional[str] = None) -> List[Quota]:
        """Get all quotas, optionally filtered by owner."""
        if owner is not None:
            owner = _judged_owner(owner)
            if owner is None:
                return []
        with self._lock:
            if owner:
                keys = self._owner_quotas.get(owner, set())
                return [self._quotas[k] for k in keys if k in self._quotas]
            return list(self._quotas.values())

    def get_allocation(self, allocation_id: str) -> Optional[Allocation]:
        """Get allocation by ID."""
        from src.common.limit_value import judged_allocation_id
        allocation_id = judged_allocation_id(allocation_id)
        if allocation_id is None:
            return None
        with self._lock:
            return self._allocations.get(allocation_id)

    def get_allocations_by_owner(self, owner: str) -> List[Allocation]:
        """Get all allocations for an owner."""
        judged = _judged_owner(owner)
        if judged is None:
            return []
        owner = judged
        with self._lock:
            return [a for a in self._allocations.values() if a.owner == owner]

    def check_availability(
        self,
        resource_type: ResourceType,
        amount: float,
        scope: ResourceScope,
        owner: str
    ) -> bool:
        """Check if resources are available without allocating."""
        if _scope_or_none(scope) is None or _type_or_none(resource_type) is None:
            return False
        if _judged_owner(owner) is None:
            return False
        quota = self.get_quota(scope, owner, resource_type)
        if not quota:
            quota = self._find_parent_quota(scope, owner, resource_type, amount if _quota_number(amount) else 0.001)
        return quota is not None and quota.can_allocate(amount)

    def enforce_limits(self) -> List[str]:
        """Check for quota violations and return list of violated quota keys."""
        with self._lock:
            violations = []
            for key, quota in self._quotas.items():
                used = _quota_number(quota.used)
                reserved = _quota_number(quota.reserved)
                limit = _quota_number(quota.limit)
                if (used is None or reserved is None or limit is None
                        or used + reserved > limit):
                    violations.append(key)
            return violations

    def stats(self) -> Dict[str, Any]:
        """Get manager statistics."""
        with self._lock:
            total_quotas = len(self._quotas)
            total_allocations = len(self._allocations)
            by_type = {}
            for quota in self._quotas.values():
                if _type_or_none(quota.resource_type) is None:
                    continue
                t = quota.resource_type.value
                if t not in by_type:
                    by_type[t] = {"count": 0, "total_limit": 0, "total_used": 0}
                by_type[t]["count"] += 1
                # resource-check: huge limits summed to inf.
                for field_name, raw in (("total_limit", quota.limit),
                                        ("total_used", quota.used)):
                    total = by_type[t][field_name] + (_quota_number(raw) or 0.0)
                    by_type[t][field_name] = (
                        total if total == total and total != float("inf")
                        else 1e308)

            return {
                "total_quotas": total_quotas,
                "total_allocations": total_allocations,
                "by_type": by_type,
                "violations": len(self.enforce_limits()),
            }


# Global resource manager instance
_global_manager: Optional[ResourceQuotaManager] = None
_global_lock = threading.Lock()


def get_resource_manager() -> ResourceQuotaManager:
    """Get or create the global resource manager."""
    global _global_manager
    if _global_manager is None:
        with _global_lock:
            if _global_manager is None:
                _global_manager = ResourceQuotaManager()
                _global_manager.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_manager


# Convenience functions
def create_quota(
    scope: ResourceScope,
    owner: str,
    resource_type: ResourceType,
    limit: float,
    metadata: Optional[Dict[str, Any]] = None
) -> Quota:
    """Create a resource quota."""
    return get_resource_manager().create_quota(scope, owner, resource_type, limit, metadata)


def allocate_resource(
    resource_type: ResourceType,
    amount: float,
    scope: ResourceScope,
    owner: str,
    purpose: str = "",
    expires_at: Optional[datetime] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Optional[Allocation]:
    """Allocate resources."""
    return get_resource_manager().allocate(
        resource_type, amount, scope, owner, purpose, expires_at, metadata
    )


def commit_allocation(allocation_id: str) -> bool:
    """Commit a reserved allocation."""
    return get_resource_manager().commit(allocation_id)


def release_resource(
    resource_type: ResourceType,
    amount: float,
    scope: ResourceScope,
    owner: str,
    allocation_id: Optional[str] = None
) -> bool:
    """Release resources."""
    return get_resource_manager().release(resource_type, amount, scope, owner, allocation_id)


def get_resource_usage(
    scope: Optional[ResourceScope] = None,
    owner: Optional[str] = None,
    resource_type: Optional[ResourceType] = None
) -> List[ResourceUsage]:
    """Get resource usage."""
    return get_resource_manager().get_usage(scope, owner, resource_type)


def check_resource_availability(
    resource_type: ResourceType,
    amount: float,
    scope: ResourceScope,
    owner: str
) -> bool:
    """Check resource availability."""
    return get_resource_manager().check_availability(resource_type, amount, scope, owner)
