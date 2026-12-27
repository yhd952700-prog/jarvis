"""API key lifecycle management for Jarvis AI OS (SEC-04/05/06).

Design:
- Keys are identified by an opaque ``lhao_``-prefixed id; the raw secret is a
  ``lhao_``-prefixed token shown exactly once at creation time.
- Only the SHA-256 hash of the raw key is stored; the raw key never persists,
  so at-rest leakage of the secret is impossible (NO FAKE: real hashing, not a
  placeholder).
- Optional file persistence via ``storage_path``: the registry (hashes only,
  never raw keys) is serialized to JSON on every mutation and reloaded on
  construction. ``master_key`` is reserved for future at-rest encryption of the
  registry and is accepted for API compatibility.

The old Vault-backed ``APIKeyStorageBackend`` was removed: nothing outside this
module referenced it, and the file-backed design is what the SEC test suite
specifies.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import math
import os
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.atomic_write import (
    atomic_write_bytes,
    exclusive_file_lock,
    read_text_with_retry,
)
from src.common.auth_value import (
    api_key_hash_or_none,
    api_key_id_or_none,
    api_key_metadata_or_none,
    api_key_scopes_or_none,
    auth_token_or_none,
)

logger = logging.getLogger(__name__)


class APIKeyStoreError(RuntimeError):
    """API key 注册表读写事务失败（调用方不得把它当成"保存成功"）。"""


#: 同进程内所有 manager 实例共享的写锁。每个请求 new 一个 manager 时，
#: 实例锁无效；Windows ``msvcrt`` region lock 又是进程级的，进程内必须先串行。
_PROCESS_WRITE_LOCK = threading.Lock()


class PermissionLockdownError(OSError):
    """Raised when the API-key registry file could not be locked down to 0600.

    Fail-closed: we must NOT report a clean save when the on-disk registry
    (hash-only, but still sensitive — it holds key hashes) may be left
    world-readable. The old code silently swallowed the ``os.chmod`` failure,
    which is a fail-open / silent-success security anti-pattern.
    """


class KeyScope(str, Enum):
    """API key access scopes."""

    READ = "read"
    WRITE = "write"
    ADMIN = "admin"
    EXECUTE = "execute"
    READONLY = "readonly"
    AGENT = "agent"
    WORKFLOW = "workflow"


class KeyStatus(str, Enum):
    """API key lifecycle status."""

    ACTIVE = "active"
    ROTATING = "rotating"
    PENDING_ROTATION = "pending_rotation"
    EXPIRED = "expired"
    REVOKED = "revoked"


@dataclass
class APIKey:
    """A single API key.

    ``raw_key`` is present only on freshly created in-memory keys (the creation
    return value); it is never persisted.
    """

    id: str
    name: str
    key_hash: str
    scopes: List[KeyScope] = field(default_factory=lambda: [KeyScope.READ])
    status: KeyStatus = KeyStatus.ACTIVE
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    rotation_count: int = 0
    rotated_from: Optional[str] = None
    usage_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    raw_key: Optional[str] = None

    def has_scope(self, scope: KeyScope) -> bool:
        # Exact enum members only: a tampered bare-string scopes
        # ("admin") must not substring-match, a plain-string status
        # or scope never counts.
        if type(scope) is not KeyScope:
            return False
        if type(self.scopes) not in (list, tuple):
            return False
        exact = [s for s in self.scopes if type(s) is KeyScope]
        return scope in exact or KeyScope.ADMIN in exact

    def is_valid(self) -> bool:
        if type(self.status) is not KeyStatus \
                or self.status is not KeyStatus.ACTIVE:
            return False
        if api_key_id_or_none(self.id) is None \
                or api_key_hash_or_none(self.key_hash) is None:
            return False
        from src.common.expiry import epoch_expired

        if epoch_expired(self.expires_at):
            return False
        return True


_STATUS_RANK = {
    KeyStatus.ACTIVE: 0,
    KeyStatus.ROTATING: 1,
    KeyStatus.PENDING_ROTATION: 2,
    KeyStatus.EXPIRED: 3,
    KeyStatus.REVOKED: 4,
}


def _clean_name(name: Any) -> str:
    if not isinstance(name, str):
        raise ValueError("key name must be a string")
    cleaned = name.strip()
    if not cleaned or len(cleaned) > 128:
        raise ValueError("key name must be 1-128 characters")
    if any(ord(c) < 32 or ord(c) == 127 for c in cleaned):
        raise ValueError("key name must be a single line")
    return cleaned


def _clean_scopes(scopes: Any) -> List[KeyScope]:
    if scopes is None:
        return [KeyScope.READ]
    if type(scopes) is KeyScope:
        scopes = [scopes]
    if type(scopes) in (list, tuple):
        # Exact enum members pass their plain value; anything else
        # is judged as-is and refused neutrally (never echoed).
        scopes = [s.value if type(s) is KeyScope else s for s in scopes]
    names = api_key_scopes_or_none(
        scopes, {s.value for s in KeyScope})
    if names is None:
        raise ValueError("scopes must be known scope names")
    return [KeyScope(n) for n in names] or [KeyScope.READ]


def _clean_metadata(metadata: Any) -> Dict[str, Any]:
    cleaned = api_key_metadata_or_none(metadata)
    if cleaned is None:
        raise ValueError("metadata must be a bounded string-keyed mapping")
    return cleaned


def _nonneg_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


class APIKeyManager:
    """API key lifecycle manager (file-backed, hash-only at rest)."""

    def __init__(
        self,
        config: Optional[Any] = None,
        storage_path: Optional[str] = None,
        master_key: Optional[bytes] = None,
    ) -> None:
        if storage_path is not None and (
                type(storage_path) is not str or not storage_path.strip()
                or len(storage_path) > 4096
                or any(ord(c) < 32 or ord(c) == 127
                       for c in storage_path)):
            raise ValueError("storage_path must be a bounded path string")
        if master_key is not None and (
                type(master_key) is not bytes
                or not 16 <= len(master_key) <= 8192):
            raise ValueError("master_key must be 16-8192 bytes")
        self._config = config
        self._storage_path = storage_path
        self._master_key = master_key
        self._keys: Dict[str, APIKey] = {}
        self._lock = threading.RLock()
        if storage_path:
            self._load()

    # --- creation -----------------------------------------------------------
    def create_key(
        self,
        name: str,
        scopes: Optional[List[KeyScope]] = None,
        expires_in_days: Optional[int] = None,
        expires_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> tuple[APIKey, str]:
        """Create a new API key. Returns ``(key, raw_key)``.

        The raw key is returned exactly once and never stored.
        """
        cleaned_name = _clean_name(name)
        normalized_scopes = _clean_scopes(scopes)
        cleaned_metadata = _clean_metadata(metadata)
        expiry = self._expiry_ts(expires_in_days, expires_at)
        key_id = f"lhao_{secrets.token_urlsafe(16)}"
        raw_key = f"lhao_{secrets.token_urlsafe(32)}"
        key = APIKey(
            id=key_id,
            name=cleaned_name,
            key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            scopes=normalized_scopes,
            status=KeyStatus.ACTIVE,
            created_at=time.time(),
            expires_at=expiry,
            metadata=cleaned_metadata,
            raw_key=raw_key,
        )
        self._keys[key_id] = key
        try:
            self._save()
        except Exception:
            # Never leave a half-issued key in memory when the
            # registry write was refused.
            self._keys.pop(key_id, None)
            raise
        return key, raw_key

    # --- validation ---------------------------------------------------------
    def validate_key(self, raw_key: str) -> Optional[APIKey]:
        """Validate a raw key and return the matching active key (or None).

        Expiry is part of validity (``is_valid``): an expired key
        must never validate just because its status stayed ACTIVE.
        A file-backed manager also refreshes terminal statuses
        from disk first, so a revocation by another manager is
        honoured instead of resurrected by this stale copy.
        """
        if auth_token_or_none(raw_key) is None:
            return None
        if self._storage_path:
            try:
                self._merge_disk(self._read_disk_keys_lenient())
            except Exception:  # noqa: BLE001 - unreadable registry fails closed
                return None
        if type(self._keys) is not dict:
            return None
        raw_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        for key in list(self._keys.values()):
            # Exact rows only: a tampered dict row or an APIKey
            # subclass overriding is_valid never validates.
            if type(key) is not APIKey:
                continue
            if api_key_hash_or_none(key.key_hash) is None:
                continue
            if hmac.compare_digest(key.key_hash, raw_hash) and key.is_valid():
                key.usage_count = _nonneg_int(key.usage_count) + 1
                try:
                    self._save()
                except Exception:  # noqa: BLE001 - registry refused: fail closed
                    return None
                return key
        return None

    # --- lifecycle ----------------------------------------------------------
    def rotate_key(
        self,
        key_id: str,
        expires_in_days: Optional[int] = None,
    ) -> tuple[APIKey, str]:
        """Rotate a key: old key becomes PENDING_ROTATION, a new key is issued."""
        judged_id = api_key_id_or_none(key_id)
        old = self._keys.get(judged_id) if judged_id and \
            type(self._keys) is dict else None
        if type(old) is not APIKey:
            raise KeyError("unknown key id")
        if not old.is_valid():
            # A revoked/expired key must not rotate back to life.
            raise ValueError("only an active, unexpired key can rotate")
        old.status = KeyStatus.PENDING_ROTATION
        try:
            new_key, new_raw = self.create_key(
                name=old.name,
                scopes=list(old.scopes),
                expires_in_days=expires_in_days,
                metadata=old.metadata,
            )
            new_key.rotation_count = _nonneg_int(old.rotation_count) + 1
            new_key.rotated_from = old.id
            self._keys[new_key.id] = new_key
            self._save()
        except Exception:
            old.status = KeyStatus.ACTIVE
            raise
        return new_key, new_raw

    def revoke_key(self, key_id: str) -> bool:
        judged_id = api_key_id_or_none(key_id)
        key = self._keys.get(judged_id) if judged_id and \
            type(self._keys) is dict else None
        if type(key) is not APIKey:
            return False
        previous = key.status
        key.status = KeyStatus.REVOKED
        try:
            self._save()
        except Exception:
            key.status = previous
            raise
        return True

    # --- queries ------------------------------------------------------------
    def get_key(self, key_id: str) -> Optional[APIKey]:
        judged_id = api_key_id_or_none(key_id)
        if not judged_id or type(self._keys) is not dict:
            return None
        key = self._keys.get(judged_id)
        return key if type(key) is APIKey else None

    def _judged_keys(self) -> List[APIKey]:
        if type(self._keys) is not dict:
            return []
        return [k for k in self._keys.values() if type(k) is APIKey]

    def list_keys(self, scope: Optional[KeyScope] = None) -> List[APIKey]:
        keys = self._judged_keys()
        if scope is None:
            return keys
        if type(scope) is not KeyScope:
            return []
        return [k for k in keys
                if type(k.scopes) in (list, tuple)
                and any(type(x) is KeyScope and x is scope
                        for x in k.scopes)]

    def get_key_stats(self) -> Dict[str, Any]:
        by_status: Dict[str, int] = {}
        by_scope: Dict[str, int] = {}
        keys = self._judged_keys()
        for key in keys:
            if type(key.status) is KeyStatus:
                by_status[key.status.value] = \
                    by_status.get(key.status.value, 0) + 1
            if type(key.scopes) in (list, tuple):
                for s in key.scopes:
                    if type(s) is KeyScope:
                        by_scope[s.value] = by_scope.get(s.value, 0) + 1
        return {
            "total": len(keys),
            "by_status": by_status,
            "by_scope": by_scope,
        }

    # --- persistence (hash-only; raw keys never written) --------------------
    def _expiry_ts(
        self,
        expires_in_days: Optional[int],
        expires_at: Optional[datetime],
    ) -> Optional[float]:
        if expires_in_days is not None:
            if (
                isinstance(expires_in_days, bool)
                or not isinstance(expires_in_days, (int, float))
                or not math.isfinite(expires_in_days)
                or expires_in_days <= 0
                or expires_in_days > 36500
            ):
                raise ValueError("expires_in_days must be finite and positive")
            return time.time() + float(expires_in_days) * 86400.0
        if expires_at is not None:
            if not isinstance(expires_at, datetime):
                raise ValueError("expires_at must be a datetime")
            stamp = expires_at.timestamp()
            if not math.isfinite(stamp) or stamp <= time.time():
                raise ValueError("expires_at must be in the future")
            return stamp
        return None

    @staticmethod
    def _serialize_key(k: APIKey) -> Dict[str, Any]:
        # Judged write face: a tampered row refuses the save
        # neutrally instead of crashing or persisting secrets.
        if type(k) is not APIKey \
                or api_key_id_or_none(k.id) is None \
                or api_key_hash_or_none(k.key_hash) is None \
                or type(k.status) is not KeyStatus \
                or type(k.scopes) not in (list, tuple) \
                or not k.scopes \
                or any(type(s) is not KeyScope for s in k.scopes):
            raise ValueError("key row is not serializable")
        metadata = api_key_metadata_or_none(k.metadata)
        if metadata is None:
            raise ValueError("key row is not serializable")
        created = k.created_at
        if isinstance(created, bool) \
                or not isinstance(created, (int, float)) \
                or not math.isfinite(created):
            created = time.time()
        expires = k.expires_at
        if expires is not None and (
                isinstance(expires, bool)
                or not isinstance(expires, (int, float))
                or not math.isfinite(expires)):
            expires = 0  # garbage expiry persists as expired
        return {
            "id": k.id,
            "name": _clean_name(k.name),
            "key_hash": k.key_hash,
            "scopes": [s.value for s in k.scopes],
            "status": k.status.value,
            "created_at": float(created),
            "expires_at": expires,
            "rotation_count": _nonneg_int(k.rotation_count),
            "rotated_from": api_key_id_or_none(k.rotated_from),
            "usage_count": _nonneg_int(k.usage_count),
            "metadata": metadata,
        }

    @staticmethod
    def _parse_key_row(item: Any) -> APIKey:
        if type(item) is not dict:
            raise ValueError("key row must be an object")
        key_id = api_key_id_or_none(item.get("id"))
        key_hash = api_key_hash_or_none(item.get("key_hash"))
        if key_id is None or key_hash is None:
            raise ValueError("key row id/hash must be bounded strings")
        name = _clean_name(item.get("name"))
        names = api_key_scopes_or_none(
            item.get("scopes", []), {s.value for s in KeyScope},
            stored=True)
        if names is None:
            raise ValueError("key row scopes must be known scope names")
        status_raw = item.get("status")
        if type(status_raw) is not str \
                or status_raw not in {s.value for s in KeyStatus}:
            raise ValueError("key row status must be a known status")
        created = item.get("created_at", time.time())
        if isinstance(created, bool) \
                or not isinstance(created, (int, float)) \
                or not math.isfinite(created) or created < 0 \
                or created > time.time() + 86400:
            created = time.time()
        metadata = api_key_metadata_or_none(item.get("metadata", {}))
        return APIKey(
            id=key_id,
            name=name,
            key_hash=key_hash,
            scopes=[KeyScope(n) for n in names] or [KeyScope.READ],
            status=KeyStatus(status_raw),
            created_at=float(created),
            # Garbage expiry stays raw: epoch_expired reads it as
            # already expired (fail-closed), never as permanent.
            expires_at=item.get("expires_at"),
            rotation_count=_nonneg_int(item.get("rotation_count", 0)),
            rotated_from=api_key_id_or_none(item.get("rotated_from")),
            usage_count=_nonneg_int(item.get("usage_count", 0)),
            metadata=metadata if metadata is not None else {},
        )

    @classmethod
    def _parse_payload(cls, payload: Any, *, strict: bool) -> Dict[str, APIKey]:
        if type(payload) is not dict or type(
            payload.get("keys", [])) is not list \
                or len(payload.get("keys", [])) > 10000:
            if strict:
                raise ValueError("registry must be an object with a keys list")
            return {}
        keys: Dict[str, APIKey] = {}
        for item in payload.get("keys", []):
            try:
                key = cls._parse_key_row(item)
            except Exception:
                if strict:
                    raise
                # Lenient read: a malformed stored row is skipped
                # (it can never validate) instead of crashing the
                # whole manager; strict write path still refuses
                # to overwrite the registry.
                continue
            existing = keys.get(key.id)
            if existing is None or _STATUS_RANK[key.status] >= _STATUS_RANK[existing.status]:
                keys[key.id] = key
        return keys

    def _read_disk_keys(self) -> Dict[str, APIKey]:
        """写事务内重读磁盘注册表（严格：坏行拒绝写入不覆盖）。"""
        if not self._storage_path or not os.path.exists(self._storage_path):
            return {}
        try:
            if os.path.getsize(self._storage_path) > 16 * 1024 * 1024:
                raise ValueError("registry too large")
            payload = json.loads(read_text_with_retry(self._storage_path))
            return self._parse_payload(payload, strict=True)
        except Exception as exc:  # noqa: BLE001 - corrupt registry must fail closed
            raise APIKeyStoreError(
                f"API key 注册表读取失败（{self._storage_path}）："
                f"{type(exc).__name__}: {exc}；为避免覆盖唯一副本，本次写入已拒绝"
            ) from exc

    def _read_disk_keys_lenient(self) -> Dict[str, APIKey]:
        if not self._storage_path or not os.path.exists(self._storage_path):
            return {}
        if os.path.getsize(self._storage_path) > 16 * 1024 * 1024:
            raise ValueError("registry too large")
        payload = json.loads(read_text_with_retry(self._storage_path))
        return self._parse_payload(payload, strict=False)

    def _merge_disk(self, disk_keys: Dict[str, APIKey]) -> None:
        """Merge disk rows in; the most terminal status always wins.

        A stale in-memory ACTIVE copy must never resurrect a key
        another manager revoked/expired, and a pending in-memory
        revocation must not be undone by the older disk ACTIVE.
        """
        if type(self._keys) is not dict:
            self._keys = {}
        for key_id, disk_key in disk_keys.items():
            if type(disk_key) is not APIKey:
                continue
            current = self._keys.get(key_id)
            if type(current) is not APIKey:
                self._keys[key_id] = disk_key
                continue
            if _STATUS_RANK[disk_key.status] > _STATUS_RANK[current.status]:
                current.status = disk_key.status
            current.usage_count = max(
                _nonneg_int(current.usage_count),
                _nonneg_int(disk_key.usage_count),
            )
            # The more restrictive expiry wins.
            expiries = [
                e for e in (current.expires_at, disk_key.expires_at)
                if isinstance(e, (int, float)) and not isinstance(e, bool)
                and math.isfinite(e)
            ]
            if expiries:
                current.expires_at = min(expiries)

    def _save(self) -> None:
        """读-改-写事务：进程锁 → 实例锁 → OS 锁 → 重读磁盘合并 → 原子替换。

        并发 ``create_key`` / ``rotate_key`` 各自只知道自己新增的 key；如果
        直接用内存快照整份覆盖，后写者会抹掉先写者刚发出的 key。锁内把磁盘
        上已有的 key 并回来（同 id 以内存为准，usage_count 取最大值避免并发
        校验把计数改小）后，再原子替换。
        """
        if not self._storage_path:
            return
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                with exclusive_file_lock(
                    f"{self._storage_path}.lock", description="API Key 注册表"
                ):
                    self._merge_disk(self._read_disk_keys())
                    payload = {
                        "keys": [
                            self._serialize_key(k)
                            for k in self._judged_keys()
                        ]
                    }
                    data = json.dumps(payload).encode("utf-8")
                    try:
                        atomic_write_bytes(self._storage_path, data)
                    except Exception as exc:  # noqa: BLE001
                        raise APIKeyStoreError(
                            f"API key 注册表写入失败（{self._storage_path}）："
                            f"{type(exc).__name__}: {exc}；本次修改未落盘"
                        ) from exc
                    # Defense-in-depth: re-assert 0600 in case the path already
                    # existed with looser permissions. mkstemp already creates
                    # the temp file 0600, so this is the re-assert, not the
                    # primary protection.
                    try:
                        os.chmod(self._storage_path, 0o600)
                    except OSError as exc:
                        logger.warning(
                            "SECURITY: failed to enforce 0600 on API key registry %r "
                            "(registry may be world-readable): %s",
                            self._storage_path, exc,
                        )
                        raise PermissionLockdownError(
                            f"API key registry {self._storage_path!r} could not be locked "
                            f"down to 0600 ({exc}); refusing to report a clean save"
                        ) from exc

    def _load(self) -> None:
        if not self._storage_path or not os.path.exists(self._storage_path):
            return
        try:
            if os.path.getsize(self._storage_path) > 16 * 1024 * 1024:
                return
            payload = json.loads(read_text_with_retry(self._storage_path))
        except (OSError, ValueError):
            return
        self._keys = self._parse_payload(payload, strict=False)


# Module-level singleton
_api_key_manager: Optional[APIKeyManager] = None


def get_api_key_manager() -> APIKeyManager:
    global _api_key_manager
    if _api_key_manager is None:
        # Production persists the (hash-only) registry to disk via
        # JARVIS_API_KEY_STORE. When unset we stay in-memory (dev/test); the
        # fail-closed secret backend gate governs durable secret storage.
        storage_path = os.environ.get("JARVIS_API_KEY_STORE")
        _api_key_manager = APIKeyManager(storage_path=storage_path)
    return _api_key_manager


def create_api_key(
    name: str,
    scopes: Optional[List[KeyScope]] = None,
    expires_in_days: Optional[int] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> tuple[APIKey, str]:
    return get_api_key_manager().create_key(
        name=name, scopes=scopes, expires_in_days=expires_in_days, metadata=metadata
    )


def validate_api_key(raw_key: str) -> Optional[APIKey]:
    return get_api_key_manager().validate_key(raw_key)
