"""
Storage Backend Models for Jarvis AI OS

Defines the data model for storage backends and data entries.
Provides standardized interfaces for different storage types.
"""

from typing import Dict, Any, Optional, List, Generic, TypeVar
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json
from src.common.atomic_write import atomic_write_text
from src.common.expiry import epoch_expired, finite_ttl
from src.common.ttl_value import judged_ttl, ttl_or_raise
from src.common.storage_value import (
    storage_count, storage_json_value, storage_key_or_none,
    storage_key_or_raise, storage_tags, storage_timestamp)
from src.common.hash_chain import DEFAULT_HASH_ALG, HashChainStoreMixin
import time

# Type variable for storage entries
T = TypeVar('T')


class StorageType(Enum):
    """Storage backend type enumeration."""
    JSON_FILE = "json_file"     # JSON 文件后端
    IN_MEMORY = "in_memory"     # 内存后端
    SQLALCHEMY = "sqlalchemy"   # SQLAlchemy ORM 后端


class ConsistencyLevel(Enum):
    """Consistency levels for distributed storage."""
    STRONG = "strong"      # 强一致性
    EVENTUAL = "eventual"    # 最终一致性
    BEST_EFFORT = "best_effort"  # 最努力


@dataclass
class StorageEntry:
    """Base storage entry model."""
    key: str
    value: Any
    created_at: float
    updated_at: float
    tags: Dict[str, str] = field(default_factory=dict)
    ttl: Optional[float] = None  # Time To Live in seconds

    def is_expired(self) -> bool:
        """Check if entry has expired based on TTL."""
        if self.ttl is None:
            return False
        ttl = judged_ttl(self.ttl)
        if ttl is None:
            return True
        created = finite_ttl(self.created_at)
        if created is None:
            return True
        return epoch_expired(created + ttl)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "key": self.key,
            "value": self.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "tags": self.tags,
            "ttl": self.ttl,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StorageEntry":
        """Create StorageEntry from dictionary (garbage never rides).

        storage-check-b: a stock row carrying NaN/secret/unbounded
        value raises so the loader skips that row only; the value
        judgement is the same authority put() uses.
        """
        if type(data) is not dict:
            raise ValueError("storage entry must be a mapping")
        return cls(
            key=storage_key_or_none(data.get("key")) or "",
            value=storage_json_value(data.get("value")),
            created_at=storage_timestamp(data.get("created_at")),
            updated_at=storage_timestamp(data.get("updated_at")),
            tags=storage_tags(data.get("tags")),
            ttl=data.get("ttl"),
        )


@dataclass
class StorageStats:
    """Statistics for a storage backend."""
    total_entries: int = 0
    current_size: int = 0
    max_size: int = 0
    hit_count: int = 0
    miss_count: int = 0
    eviction_count: int = 0
    expired_count: int = 0

    @property
    def utilization(self) -> float:
        """Calculate utilization ratio."""
        current = storage_count(self.current_size)
        maximum = storage_count(self.max_size)
        if maximum == 0:
            return 0.0
        return min(current / maximum, 1.0)

    @property
    def hit_rate(self) -> float:
        """Calculate hit rate."""
        hits = storage_count(self.hit_count)
        total = hits + storage_count(self.miss_count)
        if total == 0:
            return 0.0
        return hits / total


# ==================== Storage Backend Interface ====================

class StorageBackend(ABC, Generic[T]):
    """
    Abstract base class for storage backends.

    All concrete storage backends must implement this interface.
    """

    @property
    @abstractmethod
    def storage_type(self) -> StorageType:
        """Return the storage backend type."""

    @property
    @abstractmethod
    def stats(self) -> StorageStats:
        """Return storage statistics."""

    @abstractmethod
    def get(self, key: str) -> Optional[T]:
        """Get a value by key."""

    @abstractmethod
    def put(self, key: str, value: T, ttl: Optional[float] = None) -> None:
        """Put a value with optional TTL."""

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Delete a value by key. Returns True if deleted."""

    @abstractmethod
    def contains(self, key: str) -> bool:
        """Check if key exists and is not expired."""

    @abstractmethod
    def cleanup(self) -> int:
        """Remove expired entries. Returns count of removed entries."""

    @abstractmethod
    def get_stats(self) -> StorageStats:
        """Get storage statistics."""


# ==================== Concrete Implementations ====================

class JSONFileBackend(HashChainStoreMixin, StorageBackend[StorageEntry]):
    """
    JSON file-based storage backend.

    Persists data to a JSON file with hash chain integrity verification.
    Suitable for small to medium datasets.
    """

    _hash_chain_records_attr = "_entries"

    def __init__(self, storage_path: str = "data/storage/entries.json"):
        if not isinstance(storage_path, (str, Path)):
            raise ValueError("storage path must be text")
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._entries: Dict[str, StorageEntry] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._load()

    @property
    def storage_type(self) -> StorageType:
        return StorageType.JSON_FILE

    @property
    def stats(self) -> StorageStats:
        """Return storage statistics."""
        return StorageStats(
            total_entries=len(self._entries),
            current_size=sum(1 for e in self._entries.values() if not e.is_expired()),
            max_size=len(self._entries),
            hit_count=0,  # Tracked externally if needed
            miss_count=0,
            eviction_count=0,
            expired_count=len([e for e in self._entries.values() if e.is_expired()]),
        )

    def _load(self) -> None:
        """Load entries from JSON file.

        storage-check-b: bounded read, duplicate JSON keys refuse
        the envelope (last-wins silently replaced an entry), one
        bad row is skipped without emptying the store, and the
        warning never echoes file content or exception text.
        """
        if self.storage_path.exists():
            try:
                if self.storage_path.stat().st_size > 64 * 1024 * 1024:
                    raise ValueError("storage file too large")

                def _strict(pairs):
                    judged = {}
                    for key, item in pairs:
                        if key in judged:
                            raise ValueError("duplicate storage key")
                        judged[key] = item
                    return judged

                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f, object_pairs_hook=_strict)
                if not isinstance(data, dict):
                    raise ValueError("storage envelope must be a mapping")
                raw_entries = data.get("entries", {})
                if not isinstance(raw_entries, dict):
                    raw_entries = {}
                # One bad row is skipped, never empties the whole store.
                self._entries = {}
                for k, v in list(raw_entries.items())[:100000]:
                    if storage_key_or_none(k) is None \
                            or type(v) is not dict:
                        continue
                    try:
                        entry = StorageEntry.from_dict(v)
                    except ValueError:
                        continue  # one bad row, never the store
                    entry.key = k  # envelope key wins over row garbage
                    self._entries[k] = entry
                chain = data.get("hash_chain")
                self._hash_chain = chain if type(chain) is list \
                    and len(chain) <= 100000 and all(
                        type(h) is str and len(h) <= 256
                        for h in chain) else None
                # P0-8c: NO default fallback. An envelope that declares
                # no algorithm is UNVERIFIED, never silently read as sha256.
                alg = data.get("hash_alg")
                self._hash_alg = alg if isinstance(alg, str) and alg else None
                if self._hash_alg and (
                    not self._hash_chain or len(self._hash_chain) != len(self._entries)
                ):
                    self._hash_chain = None
                    self._build_hash_chain()

            except Exception:
                print("Warning: Failed to load storage")
                self._entries = {}
                self._hash_chain = None
        else:
            self._entries = {}
            self._hash_chain = None

    def _save(self) -> None:
        """Persist entries to JSON file."""
        if self._hash_alg and self._hash_chain is None:
            self._build_hash_chain()

        data = {
            "version": 1,
            "saved_at": time.time(),
            "hash_alg": self._hash_alg,
            "hash_chain": self._hash_chain,
            "entries": {k: v.to_dict() for k, v in self._entries.items()},
        }
        # Whole-file replacement via temp file + fsync + os.replace: a
        # `open(..., 'w')` here truncated the live store BEFORE writing, so
        # an interruption left a half-written JSON file that no longer loads.
        atomic_write_text(self.storage_path, json.dumps(data, indent=2))

    def get(self, key: str) -> Optional[StorageEntry]:
        """Get an entry by key."""
        if storage_key_or_none(key) is None:
            return None
        entry = self._entries.get(key)
        if entry and entry.is_expired():
            # Remove expired entry
            del self._entries[key]
            self._save()
            return None
        return entry

    def put(self, key: str, value: StorageEntry, ttl: Optional[float] = None) -> None:
        """Put an entry."""
        # ttl-check: garbage TTL rejected before save, never stored.
        raw_ttl = ttl if ttl is not None else (
            value.ttl if isinstance(value, StorageEntry) else None)
        judged = ttl_or_raise(raw_ttl, "ttl") if raw_ttl is not None else None
        key = storage_key_or_raise(key)
        raw_value = value.value if isinstance(value, StorageEntry) else value
        entry = StorageEntry(
            key=key,
            value=storage_json_value(raw_value),
            created_at=time.time(),
            updated_at=time.time(),
            tags=storage_tags(value.tags) if isinstance(
                value, StorageEntry) else {},
            ttl=judged,
        )
        # Update value storage
        self._entries[key] = entry
        self._save()

    def delete(self, key: str) -> bool:
        """Delete an entry by key."""
        if storage_key_or_none(key) is None:
            return False
        if key in self._entries:
            del self._entries[key]
            self._save()
            return True
        return False

    def contains(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        if storage_key_or_none(key) is None:
            return False
        return key in self._entries and not self._entries[key].is_expired()

    def cleanup(self) -> int:
        """Remove expired entries."""
        expired_keys = [k for k, v in self._entries.items() if v.is_expired()]
        for key in expired_keys:
            del self._entries[key]
        self._save()
        return len(expired_keys)

    def get_stats(self) -> StorageStats:
        """Get storage statistics."""
        expired = len([e for e in self._entries.values() if e.is_expired()])
        current = len([e for e in self._entries.values() if not e.is_expired()])

        return StorageStats(
            total_entries=len(self._entries),
            current_size=current,
            max_size=len(self._entries),
            hit_count=0,
            miss_count=0,
            eviction_count=0,
            expired_count=expired,
        )


class _TtlWrapper:
    """Private TTL wrapper: user dicts can never spoof it."""

    __slots__ = ("value", "expiry")

    def __init__(self, value: Any, expiry: float):
        self.value = value
        self.expiry = expiry


class StorageInMemoryBackend(StorageBackend[Any]):
    """
    In-memory storage backend.

    High-performance storage for caching and temporary data.
    """

    def __init__(self):
        self._entries: Dict[str, Any] = {}
        self._hit_count = 0
        self._miss_count = 0
        self._creation_time = time.time()

    @property
    def storage_type(self) -> StorageType:
        return StorageType.IN_MEMORY

    @property
    def stats(self) -> StorageStats:
        """Return storage statistics."""
        return StorageStats(
            total_entries=len(self._entries),
            current_size=len(self._entries),
            max_size=0,  # No limit by default
            hit_count=self._hit_count,
            miss_count=self._miss_count,
            eviction_count=0,
            expired_count=len([e for e in self._entries.values() if self._is_expired(e)]),
        )

    def _is_expired(self, entry: Any) -> bool:
        """TTL wrapper expiry (ttl-check: get/stats enforce it too)."""
        return isinstance(entry, _TtlWrapper) and epoch_expired(entry.expiry)

    def get(self, key: str) -> Optional[Any]:
        """Get a value by key (expired == absent, unwrapped)."""
        if storage_key_or_none(key) is None:
            self._miss_count += 1
            return None
        if key in self._entries:
            entry = self._entries[key]
            if self._is_expired(entry):
                del self._entries[key]
                self._miss_count += 1
                return None
            self._hit_count += 1
            if isinstance(entry, _TtlWrapper):
                return entry.value
            return entry
        self._miss_count += 1
        return None

    def put(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Put a value."""
        key = storage_key_or_raise(key)
        if ttl is not None:
            checked = ttl_or_raise(ttl, "ttl")
            self._entries[key] = _TtlWrapper(value, time.time() + checked)
        else:
            self._entries[key] = value

    def delete(self, key: str) -> bool:
        """Delete a value by key."""
        if storage_key_or_none(key) is None:
            return False
        if key in self._entries:
            del self._entries[key]
            return True
        return False

    def contains(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        if storage_key_or_none(key) is None:
            return False
        if key in self._entries:
            return not self._is_expired(self._entries[key])
        return False

    def cleanup(self) -> int:
        """Remove expired entries."""
        expired_keys = [key for key, entry in self._entries.items()
                        if self._is_expired(entry)]

        for key in expired_keys:
            del self._entries[key]

        return len(expired_keys)

    def get_stats(self) -> StorageStats:
        """Get storage statistics."""
        expired = len([e for e in self._entries.values() if self._is_expired(e)])

        return StorageStats(
            total_entries=len(self._entries),
            current_size=len(self._entries) - expired,
            max_size=0,
            hit_count=self._hit_count,
            miss_count=self._miss_count,
            eviction_count=0,
            expired_count=expired,
        )


# ==================== Storage Factory ====================

def create_backend(backend_type: str, **kwargs) -> StorageBackend:
    """
    Create a storage backend instance.

    Args:
        backend_type: "json_file", "in_memory", or "sqlalchemy"
        **kwargs: Backend-specific configuration options

    Returns:
        Configured StorageBackend instance
    """
    # factory-check: evil str type ran hooks; unknown kwargs were
    # silently ignored (a typo'd path silently used the default).
    from src.common.factory_value import factory_token_or_none
    judged = factory_token_or_none(
        backend_type, ("json_file", "in_memory"))
    if judged == "json_file":
        if set(kwargs) - {"path"}:
            raise ValueError("unknown storage backend option")
        path = kwargs.get("path", "data/storage/entries.json")
        return JSONFileBackend(path)
    elif judged == "in_memory":
        if kwargs:
            raise ValueError("unknown storage backend option")
        return StorageInMemoryBackend()
    # Garbage never echoes; sqlalchemy is advertised in the enum but
    # unbuilt here, so it fails honestly instead of pretending.
    raise ValueError("unknown storage backend type")


# ==================== Repository Pattern ====================

M = TypeVar('M', bound='StorageEntry')


class Repository(Generic[M]):
    """
    Generic Repository pattern for storage operations.

    Provides standard CRUD operations and query capabilities
    for working with StorageEntry subclasses.
    """

    def __init__(self, backend: StorageBackend[M]):
        self.backend = backend

    def get(self, key: str) -> Optional[M]:
        """Get an entry by key."""
        entry = self.backend.get(key)
        return entry

    def put(self, key: str, value: M, ttl: Optional[float] = None) -> None:
        """Put an entry."""
        self.backend.put(key, value=value, ttl=ttl)

    def delete(self, key: str) -> bool:
        """Delete an entry by key."""
        return self.backend.delete(key)

    def find(self, key: str) -> Optional[M]:
        """Find an entry by key (alias for get)."""
        return self.get(key)

    def list(self, filters: Optional[Dict[str, Any]] = None) -> List[M]:
        """List entries with optional filters (filters really filter).

        Supported: ``key`` exact text, ``tags`` text->text subset.
        Unknown filters fail closed instead of returning every row.
        """
        if filters is None:
            filters = {}
        if not isinstance(filters, dict):
            raise ValueError("storage filters must be a mapping")
        unknown = set(filters) - {"key", "tags"}
        if unknown:
            raise ValueError("unknown storage filter")
        want_key = filters.get("key")
        want_tags = storage_tags(filters.get("tags")) if "tags" in filters else None
        if "tags" in filters and want_tags != filters.get("tags"):
            raise ValueError("storage tag filter must be text to text")
        entries = []
        raw = getattr(self.backend, "_entries", None)
        if isinstance(raw, dict):
            for key, entry in raw.items():
                value = entry.value if isinstance(entry, _TtlWrapper) else entry
                if isinstance(value, StorageEntry):
                    if value.is_expired():
                        continue
                    candidate = value
                elif isinstance(self.backend, StorageInMemoryBackend):
                    if self.backend._is_expired(entry):
                        continue
                    candidate = StorageEntry(
                        key=key, value=value, created_at=0, updated_at=0)
                else:
                    continue
                if want_key is not None and candidate.key != want_key:
                    continue
                if want_tags and any(candidate.tags.get(k) != v
                                     for k, v in want_tags.items()):
                    continue
                entries.append(candidate)
        return entries

    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count entries matching filters."""
        entries = self.list(filters)
        return len(entries)

    def cleanup(self) -> int:
        """Remove expired entries."""
        return self.backend.cleanup()

    def stats(self) -> StorageStats:
        """Get storage statistics."""
        return self.backend.stats
