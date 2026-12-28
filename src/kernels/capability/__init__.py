"""Capability Kernel — Registry + Traceability + Scoping

The Capability Kernel maintains the authoritative registry of all
capabilities across the system, enabling capability lookup, versioning,
traceability, and scope-based access control.

依据 Definition Lock §112: Capability Kernel 必须能够
- Register capabilities with full metadata
- Lookup capabilities by ID + version
- Trace capability → kernel → owner chain
- Check scope permissions (L0-L7)
- Support capability deprecation and migration
"""
from __future__ import annotations
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import datetime
from src._time import utc_now
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from packaging.version import InvalidVersion, Version

from src.common.capability_value import (
    MAX_CAPABILITIES, audit_text_or_none, enum_value_or_none,
    metadata_or_none, single_line_or_none, string_items_or_none,
    string_set_or_none, token_or_none)
from src.common.trace_value import judged_traceability
from src.kernels._crosscutting import kernel_action


class CapabilityScope(str, Enum):
    """Capability permission scope L0-L7."""
    L0 = "L0"  # Human only
    L1 = "L1"  # Supervised
    L2 = "L2"  # Assisted
    L3 = "L3"  # Collaborative
    L4 = "L4"  # Semi-autonomous
    L5 = "L5"  # Mostly autonomous
    L6 = "L6"  # Highly autonomous
    L7 = "L7"  # Full autonomy


class CapabilityStatus(str, Enum):
    """Capability lifecycle status."""
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    RETIRED = "retired"
    EXPERIMENTAL = "experimental"


@dataclass
class CapabilityEntry:
    """Single capability registry entry."""
    id: str
    version: str
    namespace: str
    name: str
    description: str
    scope: CapabilityScope
    owner: str  # kernel or component that owns this capability
    status: CapabilityStatus = CapabilityStatus.ACTIVE
    tags: Set[str] = field(default_factory=set)
    dependencies: List[str] = field(default_factory=list)  # other capability IDs
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    deprecated_at: Optional[datetime] = None
    traceability_chain: List[str] = field(default_factory=list)  # [kernel, capability, owner, ...]

    def __post_init__(self):
        # Grant shape judgement (capability_value sole authority):
        # garbage refuses at construction, never half-registers.
        for field_name in ("id", "version", "namespace", "owner"):
            judged = token_or_none(getattr(self, field_name), 256)
            if judged is None:
                raise ValueError(
                    f"capability {field_name} must be a bounded token")
            setattr(self, field_name, judged)
        # Display name is single-line judged text: secret/bidi/
        # newline names never ride the registry (check d).
        name = single_line_or_none(self.name, 256)
        if name is None:
            raise ValueError("capability name must be bounded text")
        self.name = name
        description = audit_text_or_none(self.description, 2000)
        if description is None:
            raise ValueError("capability description must be bounded text")
        self.description = description
        scope = enum_value_or_none(
            self.scope, tuple(s.value for s in CapabilityScope))
        if scope is None:
            raise ValueError(f"unknown capability scope: {self.scope!r}")
        self.scope = CapabilityScope(scope)
        status = enum_value_or_none(
            self.status, tuple(s.value for s in CapabilityStatus))
        if status is None:
            raise ValueError(f"unknown capability status: {self.status!r}")
        self.status = CapabilityStatus(status)
        tags = string_set_or_none(
            self.tags if self.tags is not None else set())
        if tags is None:
            raise ValueError("capability tags must be bounded tokens")
        self.tags = set(tags)
        deps = string_items_or_none(
            self.dependencies if self.dependencies is not None else [])
        if deps is None:
            raise ValueError("capability dependencies must be bounded tokens")
        self.dependencies = deps
        metadata = metadata_or_none(self.metadata)
        if metadata is None:
            raise ValueError("capability metadata must be a bounded dict")
        self.metadata = metadata
        for field_name in ("created_at", "updated_at", "deprecated_at"):
            value = getattr(self, field_name)
            if value is not None and type(value) is not datetime:
                raise ValueError(f"capability {field_name} must be datetime")
        # Date consistency (check d): no future stamps, no
        # deprecated_at on a live entry, no out-of-order stamps
        # riding the sealed presentation.
        from datetime import timedelta, timezone

        def _aware(value):
            return value if value.tzinfo is not None else \
                value.replace(tzinfo=timezone.utc)

        horizon = _aware(utc_now()) + timedelta(seconds=300)
        created = _aware(self.created_at) \
            if self.created_at is not None else None
        for field_name in ("created_at", "updated_at", "deprecated_at"):
            value = getattr(self, field_name)
            if value is None:
                continue
            stamp = _aware(value)
            if stamp > horizon or (created is not None and stamp
                                   < created - timedelta(seconds=300)):
                raise ValueError(
                    f"capability {field_name} is not a judged stamp")
        if self.deprecated_at is not None and self.status not in (
                CapabilityStatus.DEPRECATED, CapabilityStatus.RETIRED):
            raise ValueError(
                "deprecated_at requires a deprecated/retired status")
        if self.traceability_chain:
            if type(self.traceability_chain) not in (list, tuple):
                raise ValueError("traceability_chain must be bounded tokens")
            chain = string_items_or_none(list(self.traceability_chain))
            if chain is None:
                raise ValueError("traceability_chain must be bounded tokens")
            # Preserve caller order (string_items sorts via set judge).
            seen = []
            for item in self.traceability_chain:
                judged = token_or_none(item, 256)
                if judged not in seen:
                    seen.append(judged)
            self.traceability_chain = seen
        else:
            self.traceability_chain = [self.owner, self.id, f"v{self.version}"]

    def _copy(self) -> "CapabilityEntry":
        # Re-judged construction: a tampered entry cannot copy its
        # garbage (container metadata, bare-string deps) into a
        # trusted-looking copy; callers treat ValueError as absent.
        return CapabilityEntry(
            id=self.id, version=self.version, namespace=self.namespace,
            name=self.name, description=self.description,
            scope=self.scope, owner=self.owner, status=self.status,
            tags=self.tags, dependencies=self.dependencies,
            metadata=self.metadata, created_at=self.created_at,
            updated_at=self.updated_at,
            deprecated_at=self.deprecated_at,
            traceability_chain=self.traceability_chain)

    @property
    def full_id(self) -> str:
        return f"{self.namespace}.{self.id}@v{self.version}"

    def is_compatible_with(self, other: "CapabilityEntry") -> bool:
        """Check if this capability is compatible with another (same major version).

        解析委托 packaging.Version（src 唯一版本权威）；任一侧不可解析
        不兼容（fail-closed，与旧手写 split/int 语义一致）。
        """
        if type(other) is not CapabilityEntry:
            return False
        mine = token_or_none(self.version, 256)
        theirs = token_or_none(other.version, 256)
        if mine is None or theirs is None:
            return False
        try:
            return Version(mine).major == Version(theirs).major
        except (InvalidVersion, AttributeError, TypeError):
            return False


@dataclass
class CapabilityQuery:
    """Query parameters for capability lookup."""
    id: Optional[str] = None
    namespace: Optional[str] = None
    version: Optional[str] = None
    scope: Optional[CapabilityScope] = None
    status: Optional[CapabilityStatus] = None
    owner: Optional[str] = None
    tags: Optional[Set[str]] = None


@dataclass
class ScopeCheckResult:
    """Result of a scope permission check."""
    allowed: bool
    requested_scope: CapabilityScope
    capability_scope: CapabilityScope
    reason: str
    traceability: List[str]


class CapabilityRegistry(Kernel):
    """Authoritative capability registry with traceability."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self):
        self._capabilities: Dict[str, CapabilityEntry] = {}  # key: full_id
        self._by_namespace: Dict[str, Set[str]] = {}  # namespace -> set of full_ids
        self._by_owner: Dict[str, Set[str]] = {}  # owner -> set of full_ids
        self._by_tag: Dict[str, Set[str]] = {}  # tag -> set of full_ids
        self._deprecated_aliases: Dict[str, str] = {}  # old_full_id -> new_full_id
        # Integrity seals (check b): grant-relevant fingerprint as
        # registered / lifecycle-changed.  A stored entry mutated
        # behind the registry (scope widened, status flipped) no
        # longer matches its seal and reads as absent, never as a
        # wider grant.  Aliases seal the same way.
        self._seals: Dict[str, tuple] = {}
        self._alias_seals: Dict[str, str] = {}

    def _judged(self, capability: Any) -> CapabilityEntry:
        """Re-judge a (possibly mutated) entry; refuse before mutation."""
        if type(capability) is not CapabilityEntry:
            raise ValueError("capability must be a CapabilityEntry")
        return CapabilityEntry(
            id=capability.id, version=capability.version,
            namespace=capability.namespace, name=capability.name,
            description=capability.description, scope=capability.scope,
            owner=capability.owner, status=capability.status,
            tags=capability.tags,
            dependencies=capability.dependencies,
            metadata=capability.metadata,
            created_at=capability.created_at,
            updated_at=capability.updated_at,
            deprecated_at=capability.deprecated_at,
            traceability_chain=capability.traceability_chain)

    @staticmethod
    def _fingerprint(cap: CapabilityEntry) -> tuple:
        # Metadata and stamps are sealed too (check d): tampering
        # either behind the registry reads absent, never as the
        # registered presentation.
        import json

        return (cap.id, cap.version, cap.namespace, cap.name,
                cap.description, cap.scope, cap.owner, cap.status,
                frozenset(cap.tags), tuple(cap.dependencies),
                tuple(cap.traceability_chain),
                json.dumps(cap.metadata, sort_keys=True,
                           ensure_ascii=False, default=str),
                cap.created_at.isoformat() if cap.created_at else None,
                cap.updated_at.isoformat() if cap.updated_at else None,
                cap.deprecated_at.isoformat()
                if cap.deprecated_at else None)

    def _sealed_entry(self, key: Any,
                      cap: Any) -> Optional[CapabilityEntry]:
        """Judged copy iff stored entry still matches its seal."""
        if type(key) is not str or type(cap) is not CapabilityEntry:
            return None
        # Raw-shape seal: a status/scope string that merely
        # re-judges to the sealed enum is still tampering.
        if type(cap.scope) is not CapabilityScope \
                or type(cap.status) is not CapabilityStatus \
                or type(cap.tags) is not set \
                or type(cap.dependencies) is not list \
                or type(cap.metadata) is not dict \
                or type(cap.traceability_chain) is not list:
            return None
        try:
            judged = cap._copy()
        except (ValueError, TypeError, AttributeError):
            return None
        if judged.full_id != key:
            return None
        if type(self._seals) is not dict:
            return None
        if self._seals.get(key) != self._fingerprint(judged):
            return None
        return judged

    def _stored(self, key: Any) -> Any:
        if type(key) is not str or type(self._capabilities) is not dict:
            return None
        return self._capabilities.get(key)

    def _valid_entries(self):
        if type(self._capabilities) is not dict:
            return
        for key, cap in list(self._capabilities.items())[:MAX_CAPABILITIES]:
            judged = self._sealed_entry(key, cap)
            if judged is not None:
                yield key, judged

    def _index_remove(self, key: str, cap: CapabilityEntry) -> None:
        for index, name in ((self._by_namespace, cap.namespace),
                            (self._by_owner, cap.owner)):
            if type(index) is not dict:
                continue
            bucket = index.get(name)
            if type(bucket) is set:
                bucket.discard(key)
                if not bucket:
                    del index[name]
        if type(self._by_tag) is not dict:
            return
        for tag in cap.tags:
            bucket = self._by_tag.get(tag)
            if type(bucket) is set:
                bucket.discard(key)
                if not bucket:
                    del self._by_tag[tag]

    def _index_add(self, key: str, cap: CapabilityEntry) -> None:
        for index, name in ((self._by_namespace, cap.namespace),
                            (self._by_owner, cap.owner)):
            if type(index) is not dict:
                continue
            bucket = index.get(name)
            if type(bucket) is not set:
                bucket = set()
                index[name] = bucket
            bucket.add(key)
        if type(self._by_tag) is not dict:
            return
        for tag in cap.tags:
            bucket = self._by_tag.get(tag)
            if type(bucket) is not set:
                bucket = set()
                self._by_tag[tag] = bucket
            bucket.add(key)

    @kernel_action("capability.register")
    def register(self, capability: CapabilityEntry) -> bool:
        """Register a new capability. Returns True if new, False if updated.

        Re-registering the same full_id may update name/description/
        tags/dependencies/metadata only: scope, owner and lifecycle
        status never change silently (that would widen or transfer
        the grant); use deprecate/retire for status.
        """
        judged = self._judged(capability)
        key = judged.full_id
        if type(self._capabilities) is not dict \
                or type(self._seals) is not dict:
            raise ValueError("capability registry storage is corrupt")
        existing = self._sealed_entry(key, self._stored(key))
        if existing is None and key in self._capabilities:
            # Tampered stored row (check c): re-registering over it
            # must never widen scope / transfer owner / resurrect
            # status by treating the row as absent.
            raise ValueError(
                "stored capability failed integrity check; "
                "refusing to overwrite")
        if existing is not None:
            if judged.scope is not existing.scope:
                raise ValueError(
                    "re-register may not change capability scope")
            if judged.owner != existing.owner:
                raise ValueError(
                    "re-register may not change capability owner")
            if judged.status is not existing.status:
                raise ValueError(
                    "re-register may not change capability status; "
                    "use deprecate/retire")
            judged.created_at = existing.created_at
            judged.deprecated_at = existing.deprecated_at
            self._index_remove(key, existing)
        elif len(self._capabilities) >= MAX_CAPABILITIES:
            raise ValueError("capability registry is full")
        judged.updated_at = utc_now()
        self._capabilities[key] = judged
        self._seals[key] = self._fingerprint(judged)
        self._index_add(key, judged)
        return existing is None

    def _find(self, id: Any, namespace: Any,
              version: Any = None) -> Optional[CapabilityEntry]:
        cid = token_or_none(id, 256)
        ns = token_or_none(namespace, 256)
        if cid is None or ns is None:
            return None
        if version is not None:
            ver = token_or_none(version, 256)
            if ver is None:
                return None
            key = f"{ns}.{cid}@v{ver}"
            return self._sealed_entry(key, self._stored(key))
        candidates = [
            cap for _key, cap in self._valid_entries()
            if cap.id == cid and cap.namespace == ns
            and cap.status is CapabilityStatus.ACTIVE
        ]
        if not candidates:
            return None

        def version_key(cap: CapabilityEntry) -> Version:
            # 篡改行版本垃圾读 0 不崩（version-check 续批 b）
            from src.common.version_value import judged_version_text

            judged = judged_version_text(cap.version)
            return Version(judged) if judged is not None else Version("0")

        return max(candidates, key=version_key)

    def _find_latest_any(self, id: Any,
                         namespace: Any) -> Optional[CapabilityEntry]:
        cid = token_or_none(id, 256)
        ns = token_or_none(namespace, 256)
        if cid is None or ns is None:
            return None
        candidates = [
            cap for _key, cap in self._valid_entries()
            if cap.id == cid and cap.namespace == ns]
        if not candidates:
            return None

        def version_key(cap: CapabilityEntry) -> Version:
            # 篡改行版本垃圾读 0 不崩（version-check 续批 b）
            from src.common.version_value import judged_version_text

            judged = judged_version_text(cap.version)
            return Version(judged) if judged is not None else Version("0")

        return max(candidates, key=version_key)

    def lookup(
        self,
        id: str,
        namespace: str = "core",
        version: Optional[str] = None
    ) -> Optional[CapabilityEntry]:
        """Lookup capability by ID, namespace, and optional version.

        Exact-version lookup returns deprecated/retired entries for
        inspection; scope checks still refuse them.  Returned entry
        is a copy -- mutating it cannot widen the stored grant.
        """
        cap = self._find(id, namespace, version)
        return cap._copy() if cap is not None else None

    def query(self, query: CapabilityQuery) -> List[CapabilityEntry]:
        """Query capabilities with flexible filters; garbage reads empty."""
        if type(query) is not CapabilityQuery:
            return []
        filters: Dict[str, Any] = {}
        for field_name in ("id", "namespace", "version", "owner"):
            value = getattr(query, field_name)
            if value is None:
                continue
            judged = token_or_none(value, 256)
            if judged is None:
                return []
            filters[field_name] = judged
        scope = status = None
        if query.scope is not None:
            raw = enum_value_or_none(
                query.scope, tuple(s.value for s in CapabilityScope))
            if raw is None:
                return []
            scope = CapabilityScope(raw)
        if query.status is not None:
            raw = enum_value_or_none(
                query.status, tuple(s.value for s in CapabilityStatus))
            if raw is None:
                return []
            status = CapabilityStatus(raw)
        tags = None
        if query.tags is not None:
            judged_tags = string_set_or_none(query.tags)
            if judged_tags is None:
                return []
            tags = judged_tags
        results = []
        for _key, cap in self._valid_entries():
            if any(getattr(cap, k) != v for k, v in filters.items()):
                continue
            if scope is not None and cap.scope is not scope:
                continue
            if status is not None and cap.status is not status:
                continue
            if tags is not None and not tags.issubset(cap.tags):
                continue
            results.append(cap)
        return results

    def check_scope(
        self,
        capability_id: str,
        requested_scope: CapabilityScope,
        namespace: str = "core",
        version: Optional[str] = None
    ) -> ScopeCheckResult:
        """Check if requested scope is allowed for capability.

        Only ACTIVE capabilities may pass: a deprecated/retired/
        experimental capability named by exact version is refused,
        never allowed by the version pin.
        """
        raw = enum_value_or_none(
            requested_scope, tuple(s.value for s in CapabilityScope))
        if raw is None:
            return ScopeCheckResult(
                allowed=False,
                requested_scope=CapabilityScope.L0,
                capability_scope=CapabilityScope.L0,
                reason="Invalid requested scope",
                traceability=[])
        requested = CapabilityScope(raw)
        cap = self._find(capability_id, namespace, version)
        if cap is None:
            cid = token_or_none(capability_id, 256) or "<invalid>"
            ns = token_or_none(namespace, 256) or "<invalid>"
            return ScopeCheckResult(
                allowed=False,
                requested_scope=requested,
                capability_scope=CapabilityScope.L0,
                reason=f"Capability not found: {ns}.{cid}",
                traceability=[]
            )
        if cap.status is not CapabilityStatus.ACTIVE:
            return ScopeCheckResult(
                allowed=False,
                requested_scope=requested,
                capability_scope=cap.scope,
                reason=f"Capability is {cap.status.value}, not active",
                traceability=judged_traceability(cap.traceability_chain))
        scope_order = {s: i for i, s in enumerate(CapabilityScope)}
        allowed = scope_order[requested] <= scope_order[cap.scope]
        return ScopeCheckResult(
            allowed=allowed,
            requested_scope=requested,
            capability_scope=cap.scope,
            reason="Scope permitted" if allowed else f"Requested {requested} exceeds capability {cap.scope}",
            traceability=judged_traceability(cap.traceability_chain)
        )

    def get_traceability(self, capability_id: str, namespace: str = "core") -> List[str]:
        """Get full traceability chain for a capability."""
        cap = self._find(capability_id, namespace)
        return judged_traceability(cap.traceability_chain) if cap is not None else []

    @kernel_action("capability.deprecate")
    def deprecate(
        self,
        capability_id: str,
        namespace: str = "core",
        replacement_id: Optional[str] = None,
        replacement_namespace: Optional[str] = None
    ) -> bool:
        """Deprecate a capability, optionally with replacement.

        A named replacement must exist and be active; a missing
        replacement refuses the whole operation instead of minting
        an alias to a fabricated version.
        """
        cap = self._find_latest_any(capability_id, namespace)
        if cap is None or cap.status not in (
                CapabilityStatus.ACTIVE, CapabilityStatus.EXPERIMENTAL):
            return False
        alias = None
        if (replacement_id is None) != (replacement_namespace is None):
            return False
        if replacement_id is not None:
            replacement = self._find(replacement_id, replacement_namespace)
            if replacement is None or replacement.full_id == cap.full_id:
                return False
            alias = replacement.full_id
        stored = self._stored(cap.full_id)
        if self._sealed_entry(cap.full_id, stored) is None:
            return False
        # Alias storage judged before any mutation: a tampered
        # alias dict must not crash after the status flipped
        # (half-applied deprecation, check d).
        if alias is not None and (
                type(self._deprecated_aliases) is not dict
                or type(self._alias_seals) is not dict):
            return False
        stored.status = CapabilityStatus.DEPRECATED
        stored.deprecated_at = utc_now()
        stored.updated_at = utc_now()
        self._seals[cap.full_id] = self._fingerprint(stored)
        if alias is not None:
            self._deprecated_aliases[cap.full_id] = alias
            self._alias_seals[cap.full_id] = alias
        return True

    @kernel_action("capability.retire")
    def retire(self, capability_id: str, namespace: str = "core") -> bool:
        """Retire a capability (no longer usable), incl. deprecated ones."""
        cap = self._find_latest_any(capability_id, namespace)
        if cap is None or cap.status is CapabilityStatus.RETIRED:
            return False
        stored = self._stored(cap.full_id)
        if self._sealed_entry(cap.full_id, stored) is None:
            return False
        stored.status = CapabilityStatus.RETIRED
        stored.updated_at = utc_now()
        self._seals[cap.full_id] = self._fingerprint(stored)
        return True

    def _by_index(self, index: Dict[str, Set[str]], name: Any,
                  field_name: str) -> List[CapabilityEntry]:
        judged = token_or_none(name, 256)
        if judged is None:
            return []
        if type(index) is not dict:
            return []
        bucket = index.get(judged)
        if type(bucket) is not set or len(bucket) > MAX_CAPABILITIES:
            return []
        out = []
        for key in bucket:
            cap = self._sealed_entry(key, self._stored(key))
            if cap is None:
                continue
            # Stale-index guard: the entry itself must still match.
            if field_name == "tags":
                if judged not in cap.tags:
                    continue
            elif getattr(cap, field_name) != judged:
                continue
            out.append(cap)
        return out

    def get_all_by_owner(self, owner: str) -> List[CapabilityEntry]:
        """Get all capabilities owned by a kernel/component."""
        return self._by_index(self._by_owner, owner, "owner")

    def get_all_by_namespace(self, namespace: str) -> List[CapabilityEntry]:
        """Get all capabilities in a namespace."""
        return self._by_index(self._by_namespace, namespace, "namespace")

    def get_all_by_tag(self, tag: str) -> List[CapabilityEntry]:
        """Get all capabilities with a specific tag."""
        return self._by_index(self._by_tag, tag, "tags")

    def resolve_deprecated(self, full_id: str) -> Optional[str]:
        """Resolve deprecated capability to its replacement."""
        judged = token_or_none(full_id, 512)
        if judged is None or type(self._deprecated_aliases) is not dict:
            return None
        if type(self._alias_seals) is not dict:
            return None
        alias = token_or_none(self._deprecated_aliases.get(judged), 512)
        if alias is None or self._alias_seals.get(judged) != alias:
            return None
        return alias

    def count(self) -> int:
        # Only sealed-valid rows count (check d): tampered/junk
        # rows never inflate the registry size.
        return sum(1 for _k, _c in self._valid_entries())

    def count_active(self) -> int:
        return sum(1 for _k, c in self._valid_entries()
                   if c.status is CapabilityStatus.ACTIVE)


# Global registry instance
_global_registry: Optional[CapabilityRegistry] = None


def get_capability_registry() -> CapabilityRegistry:
    """Get or create the global capability registry.

    初始化失败时**不能**把半成品注册表留在全局：``register`` 带审计
    （``@kernel_action``），磁盘满 / 审计库不可写时会 fail-closed 抛出。若这时
    已经把空/半满的注册表挂到 ``_global_registry``，之后每个调用都会拿着它
    查出 "Capability not found"，连磁盘恢复后也要重启进程才能用（实测：磁盘
    满时启动网关，恢复空间后目标执行仍报 ``kernel.execution_pipeline`` 不存在）。
    因此只有完整注册成功才发布到全局，失败原样抛出、下次调用重新尝试。
    """
    global _global_registry
    if _global_registry is None:
        registry = CapabilityRegistry()
        # Register built-in kernel capabilities
        _register_builtin_capabilities(registry)
        registry.initialize()  # 存在即 READY：构造完成即视为就绪
        _global_registry = registry
    return _global_registry


def _register_builtin_capabilities(registry: CapabilityRegistry) -> None:
    """Register the 12 kernel built-in capabilities."""
    builtins = [
        # Context Kernel
        CapabilityEntry(
            id="context_compression",
            version="1.0.0",
            namespace="kernel",
            name="Context Compression",
            description="12 inputs → compression → model-ready context",
            scope=CapabilityScope.L3,
            owner="context_kernel",
            tags={"kernel", "context", "compression"},
        ),
        # Capability Kernel (self)
        CapabilityEntry(
            id="capability_registry",
            version="1.0.0",
            namespace="kernel",
            name="Capability Registry",
            description="Registry + traceability + scoping",
            scope=CapabilityScope.L3,
            owner="capability_kernel",
            tags={"kernel", "registry", "traceability"},
        ),
        # Event Kernel
        CapabilityEntry(
            id="event_bus",
            version="1.0.0",
            namespace="kernel",
            name="Event Bus",
            description="Unified event bus + correlation IDs",
            scope=CapabilityScope.L2,
            owner="event_kernel",
            tags={"kernel", "event", "bus", "correlation"},
        ),
        # Execution Kernel
        CapabilityEntry(
            id="execution_pipeline",
            version="1.0.0",
            namespace="kernel",
            name="Execution Pipeline",
            description="Goal→Task→Plan→Action→Verify",
            scope=CapabilityScope.L3,
            owner="execution_kernel",
            tags={"kernel", "execution", "pipeline"},
        ),
        # Resource Kernel
        CapabilityEntry(
            id="resource_quotas",
            version="1.0.0",
            namespace="kernel",
            name="Resource Quotas",
            description="CPU/Mem/Storage/Token/Time/$ Quotas",
            scope=CapabilityScope.L3,
            owner="resource_kernel",
            tags={"kernel", "resource", "quotas"},
        ),
        # Policy Kernel
        CapabilityEntry(
            id="policy_engine",
            version="1.0.0",
            namespace="kernel",
            name="Policy Engine",
            description="Permission boundaries + policy engine",
            scope=CapabilityScope.L4,
            owner="policy_kernel",
            tags={"kernel", "policy", "permissions"},
        ),
        # Network Kernel
        CapabilityEntry(
            id="network_bus",
            version="1.0.0",
            namespace="kernel",
            name="Network Bus",
            description="Protocol adapters + communication bus",
            scope=CapabilityScope.L3,
            owner="network_kernel",
            tags={"kernel", "network", "protocol"},
        ),
        # Trust Kernel
        CapabilityEntry(
            id="trust_chain",
            version="1.0.0",
            namespace="kernel",
            name="Trust Chain",
            description="Trust scores + chain + revocation",
            scope=CapabilityScope.L4,
            owner="trust_kernel",
            tags={"kernel", "trust", "chain"},
        ),
        # Evaluation Kernel
        CapabilityEntry(
            id="evaluation_engine",
            version="1.0.0",
            namespace="kernel",
            name="Evaluation Engine",
            description="Outcome evaluation + feedback loop",
            scope=CapabilityScope.L3,
            owner="evaluation_kernel",
            tags={"kernel", "evaluation", "feedback"},
        ),
        # Identity Kernel
        CapabilityEntry(
            id="agent_identity",
            version="1.0.0",
            namespace="kernel",
            name="Agent Identity",
            description="Agent identity + permissions",
            scope=CapabilityScope.L4,
            owner="identity_kernel",
            tags={"kernel", "identity", "permissions"},
        ),
        # Memory Kernel
        CapabilityEntry(
            id="multi_tier_memory",
            version="1.0.0",
            namespace="kernel",
            name="Multi-Tier Memory",
            description="Multi-tier memory + scoping",
            scope=CapabilityScope.L3,
            owner="memory_kernel",
            tags={"kernel", "memory", "multi-tier"},
        ),
        # Security Kernel
        CapabilityEntry(
            id="security_enforcement",
            version="1.0.0",
            namespace="kernel",
            name="Security Enforcement",
            description="RBAC + ABAC + Audit",
            scope=CapabilityScope.L5,
            owner="security_kernel",
            tags={"kernel", "security", "rbac", "abac"},
        ),
        # Local Real-Execution Capability (WS1)
        # Declared as a real system capability. Whether it *executes* depends on
        # whether a local tool (RestrictedPython-backed) is wired into the
        # ToolRegistry. With no tool, execution fails loudly with
        # "no active tool for capability" instead of silently simulating.
        CapabilityEntry(
            id="python_compute",
            version="1.0.0",
            namespace="kernel",
            name="Local Python Compute",
            description=(
                "Execute pure-compute Python locally via the RestrictedPython backend. "
                "Capability isolation only (import/open/eval blocked at compile time; CPU "
                "timeout via child process). Executable only when a local tool is wired; "
                "otherwise fails with 'no active tool for capability'."
            ),
            scope=CapabilityScope.L3,
            owner="ai_local_tools",
            tags={"kernel", "execution", "local", "compute", "restricted-python"},
        ),
        # Local Real-Execution Capability — file write inside the workspace (WS1b)
        # Same contract as python_compute: declared as a real system capability,
        # but it ONLY executes when a local tool is wired into the ToolRegistry.
        # With no tool, execution fails loudly with "no active tool for capability"
        # instead of silently simulating. The tool itself is path-contained:
        # writes are resolved through ``resolve_in_workspace`` and anything
        # outside the workspace root is refused (fail-closed).
        CapabilityEntry(
            id="file_write",
            version="1.0.0",
            namespace="kernel",
            name="Local Workspace File Write",
            description=(
                "Write a file inside the JARVIS workspace. Path containment is "
                "enforced (realpath must stay inside the workspace root; traversal "
                "is refused). Executable only when a local tool is wired; otherwise "
                "fails with 'no active tool for capability'."
            ),
            scope=CapabilityScope.L3,
            owner="ai_local_tools",
            tags={"kernel", "execution", "local", "filesystem", "workspace"},
        ),
        # Local Real-Execution Capability — constrained static preview (WS1c)
        # The static root is fixed at tool-registration time (the task workspace);
        # no command is executed and the server binds 127.0.0.1 only. Declared
        # here so the execution kernel's scope check can resolve it; it still only
        # runs when a preview tool is wired into the ToolRegistry.
        CapabilityEntry(
            id="preview_start",
            version="1.0.0",
            namespace="kernel",
            name="Workspace Static Preview (start)",
            description=(
                "Start a built-in static file server rooted at the task workspace "
                "(127.0.0.1, auto free port). Paths outside the workspace, "
                "cross-drive paths and any '..' segment are refused; no shell or "
                "arbitrary command is executed. Returns a handle + URL and a real "
                "HTTP self-check."
            ),
            scope=CapabilityScope.L3,
            owner="ai_local_tools",
            tags={"kernel", "execution", "local", "preview", "static-server"},
        ),
        CapabilityEntry(
            id="preview_stop",
            version="1.0.0",
            namespace="kernel",
            name="Workspace Static Preview (stop)",
            description=(
                "Stop a preview started by preview_start (by handle, or all "
                "previews owned by the process). Previews are also auto-stopped "
                "when the task ends/fails and on idle timeout."
            ),
            scope=CapabilityScope.L3,
            owner="ai_local_tools",
            tags={"kernel", "execution", "local", "preview", "cleanup"},
        ),
    ]

    for cap in builtins:
        registry.register(cap)


# Convenience functions
def register_capability(
    id: str,
    version: str,
    namespace: str,
    name: str,
    description: str,
    scope: CapabilityScope,
    owner: str,
    tags: Optional[Set[str]] = None,
    dependencies: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> CapabilityEntry:
    """Register a capability and return the entry."""
    cap = CapabilityEntry(
        id=id,
        version=version,
        namespace=namespace,
        name=name,
        description=description,
        scope=scope,
        owner=owner,
        tags=tags or set(),
        dependencies=dependencies or [],
        metadata=metadata or {},
    )
    registry = get_capability_registry()
    registry.register(cap)
    stored = registry.lookup(cap.id, cap.namespace, cap.version)
    return stored if stored is not None else cap


def lookup_capability(id: str, namespace: str = "kernel", version: Optional[str] = None) -> Optional[CapabilityEntry]:
    """Lookup a capability.

    The convenience default is ``"kernel"`` (not ``"core"``) because the
    12 built-in kernel capabilities are registered under the ``kernel``
    namespace. Using ``"core"`` as the default made builtins
    undiscoverable through the default lookup (Sprint 2 defect).
    """
    return get_capability_registry().lookup(id, namespace, version)


def check_capability_scope(
    capability_id: str,
    requested_scope: CapabilityScope,
    namespace: str = "kernel",
    version: Optional[str] = None
) -> ScopeCheckResult:
    """Check if scope is permitted for capability."""
    return get_capability_registry().check_scope(capability_id, requested_scope, namespace, version)


def get_capability_traceability(capability_id: str, namespace: str = "kernel") -> List[str]:
    """Get capability traceability chain."""
    return get_capability_registry().get_traceability(capability_id, namespace)
