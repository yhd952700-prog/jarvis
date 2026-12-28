"""
Cache Models for Jarvis AI OS

Defines the data model for cache entries and cache policies.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import time

from src.common.cache_value import (
    cache_count_or_none,
    cache_count_or_raise,
    cache_key_or_none,
    cache_key_or_raise,
    cache_tags_or_none,
    cache_timestamp_or_none,
)
from src.common.expiry import epoch_expired
from src.common.ttl_value import judged_ttl


class CacheEvictionPolicy:
    """Cache eviction policy enumeration."""
    LRU = "lru"  # Least Recently Used
    FIFO = "fifo"  # First In First Out
    LFU = "lfu"  # Least Frequently Used
    TTL = "ttl"  # Time To Live


class CacheTier:
    """Cache tier enumeration for multi-level caching."""
    MEMORY = "memory"
    REDIS = "redis"
    DISK = "disk"


@dataclass
class CacheEntry:
    """A cache entry with value and metadata."""
    key: str
    value: Any
    created_at: float
    accessed_at: float
    expiry: Optional[float] = None
    hit_count: int = 0
    ttl: Optional[int] = None  # Time To Live in seconds
    tags: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        # cache-check: garbage entry shapes fail closed at construct;
        # they used to ride through from_dict and crash touch/rates.
        self.key = cache_key_or_raise(self.key)
        for name in ("created_at", "accessed_at"):
            judged = cache_timestamp_or_none(getattr(self, name))
            if judged is None:
                raise ValueError(f"{name} must be finite epoch seconds")
            setattr(self, name, judged)
        if self.expiry is not None:
            expiry = cache_timestamp_or_none(self.expiry)
            if expiry is None:
                raise ValueError("expiry must be finite epoch seconds")
            self.expiry = expiry
        self.hit_count = cache_count_or_raise(self.hit_count, "hit_count")
        if self.ttl is not None:
            ttl = judged_ttl(self.ttl)
            if ttl is None:
                raise ValueError("ttl must be finite TTL seconds")
            self.ttl = ttl
        tags = cache_tags_or_none(self.tags)
        if tags is None:
            raise ValueError("tags must be a list of text")
        self.tags = tags

    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        if self.expiry is None:
            return False  # unset expiry; no sidecar round-trip per hit
        if cache_timestamp_or_none(self.expiry) is None:
            return True  # tampered expiry never reads permanent
        return epoch_expired(self.expiry)

    def touch(self) -> None:
        """Update access time and hit count."""
        self.accessed_at = time.time()
        # Mutated-after-construct garbage must not crash touch.
        self.hit_count = (cache_count_or_none(self.hit_count) or 0) + 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary; mutated garbage never rides out."""
        return {
            "key": cache_key_or_none(self.key) or "",
            "value": self.value,
            "created_at": cache_timestamp_or_none(self.created_at) or 0.0,
            "accessed_at": cache_timestamp_or_none(self.accessed_at) or 0.0,
            "expiry": (cache_timestamp_or_none(self.expiry)
                       if self.expiry is not None else None),
            "hit_count": cache_count_or_none(self.hit_count) or 0,
            "ttl": judged_ttl(self.ttl) if self.ttl is not None else None,
            "tags": cache_tags_or_none(self.tags) or [],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CacheEntry":
        """Create CacheEntry from dictionary."""
        if type(data) is not dict:
            raise ValueError("cache entry data must be a mapping")
        return cls(
            key=data.get("key", ""),
            value=data.get("value"),
            created_at=data.get("created_at", time.time()),
            accessed_at=data.get("accessed_at", time.time()),
            expiry=data.get("expiry"),
            hit_count=data.get("hit_count", 0),
            ttl=data.get("ttl"),
            tags=data.get("tags", []),
        )


@dataclass
class CacheStats:
    """Statistics for a cache."""
    total_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    eviction_count: int = 0
    expired_count: int = 0
    current_size: int = 0
    max_size: int = 0

    _COUNT_FIELDS = (
        "total_requests", "cache_hits", "cache_misses",
        "eviction_count", "expired_count", "current_size", "max_size",
    )

    def __post_init__(self) -> None:
        for name in self._COUNT_FIELDS:
            setattr(self, name,
                    cache_count_or_raise(getattr(self, name), name))

    def _count(self, name: str) -> int:
        # Mutated-after-construct garbage reads 0, never crashes a
        # rate or rides into to_dict.
        return cache_count_or_none(getattr(self, name)) or 0

    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self._count("total_requests")
        if total == 0:
            return 0.0
        return min(1.0, self._count("cache_hits") / total)

    @property
    def miss_rate(self) -> float:
        """Calculate cache miss rate."""
        total = self._count("total_requests")
        if total == 0:
            return 1.0
        return min(1.0, self._count("cache_misses") / total)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_requests": self._count("total_requests"),
            "cache_hits": self._count("cache_hits"),
            "cache_misses": self._count("cache_misses"),
            "eviction_count": self._count("eviction_count"),
            "expired_count": self._count("expired_count"),
            "current_size": self._count("current_size"),
            "max_size": self._count("max_size"),
            "hit_rate": round(self.hit_rate, 4),
            "miss_rate": round(self.miss_rate, 4),
        }
