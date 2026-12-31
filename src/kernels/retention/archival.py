"""HD-06 — archival interface and cold-storage backends.

Archival is **copy-only**: :meth:`ArchivalTarget.archive` writes a byte payload
to cold storage and MUST NOT remove or mutate the original. The original's
metadata stays in the manager; only a *copy* lands in cold storage.

Cold storage is provider-neutral: :class:`LocalFsColdStorage` ships today; an
:class:`ObjectStorageArchiveTarget` adapter is provided for object storage
(S3/GCS/...) and is wired through dependency injection so the swap is a config
change, not a rewrite.
"""

from __future__ import annotations

import hashlib
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from src.common.atomic_write import atomic_write_bytes
from src.common.policy_value import HTTP_SCHEME_PREFIXES
from src.common.retention_value import (
    payload_bytes_or_none,
    record_id_or_none,
    text_or_none,
)

from .lifecycle import LifecycleMetadata

MAX_COLD_PAYLOAD = 512 * 1024 * 1024


class ColdStorageBackend(ABC):
    """Provider-neutral cold-storage primitive (put/get/exists/delete of bytes)."""

    @abstractmethod
    def put(self, key: str, data: bytes) -> str:
        """Store ``data`` under ``key``; return a stable locator string."""
        raise NotImplementedError

    @abstractmethod
    def get(self, key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def exists(self, key: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Remove a stored copy. Only ever used for DERIVATIVE purges."""
        raise NotImplementedError


class LocalFsColdStorage(ColdStorageBackend):
    """Filesystem-backed cold storage (the provider that ships today)."""

    def __init__(self, root: str) -> None:
        if isinstance(root, os.PathLike):
            root = os.fspath(root)
        judged = text_or_none(root, 4096) if isinstance(root, str) else None
        if not judged:
            raise ValueError("cold storage root shape invalid")
        self.root = judged

    def _ensure_root(self) -> None:
        """Create the cold root on first use, not at construction time.

        Constructing a backend must not touch the filesystem: otherwise merely
        building a :class:`~src.kernels.retention.manager.RetentionManager`
        would litter the working directory (e.g. a stray ``.retention_cold/`` in
        the repo root), even for records that are never archived.
        """
        os.makedirs(self.root, exist_ok=True)

    def _path(self, key: str) -> str:
        # Namespace keys into a flat, safe filename space.
        safe = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]
        return os.path.join(self.root, safe + ".cold")

    def put(self, key: str, data: bytes) -> str:
        one = record_id_or_none(key)
        payload = payload_bytes_or_none(data)
        if one is None or payload is None \
                or len(payload) > MAX_COLD_PAYLOAD:
            raise ValueError("cold storage put shape invalid")
        self._ensure_root()  # lazy: only a real write materialises the root
        path = self._path(one)
        # Sole atomic authority: fsync + dir fsync + Windows replace
        # retry + existing-permission preservation (the former hand
        # copy had none and silently tightened 0644 to 0600).
        atomic_write_bytes(path, payload)
        return f"file://{path}"

    def get(self, key: str) -> bytes:
        one = record_id_or_none(key)
        if one is None:
            raise ValueError("cold storage key shape invalid")
        with open(self._path(one), "rb") as fh:
            data = fh.read(MAX_COLD_PAYLOAD + 1)
        if len(data) > MAX_COLD_PAYLOAD:
            raise ValueError("cold storage payload exceeds cap")
        return data

    def exists(self, key: str) -> bool:
        one = record_id_or_none(key)
        return one is not None and os.path.exists(self._path(one))

    def delete(self, key: str) -> bool:
        one = record_id_or_none(key)
        if one is None:
            return False
        path = self._path(one)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False


class ArchivalTarget(ABC):
    """Copies a record's payload to cold storage; never mutates the original."""

    @abstractmethod
    def archive(self, record_id: str, payload: bytes, meta: LifecycleMetadata) -> str:
        """Write ``payload`` to cold storage under ``record_id``; return locator."""
        raise NotImplementedError


class LocalFsArchiveTarget(ArchivalTarget):
    """Local-filesystem archival target (copy-only)."""

    def __init__(self, root: str) -> None:
        self._backend = LocalFsColdStorage(root)

    def archive(self, record_id: str, payload: bytes, meta: LifecycleMetadata) -> str:
        # Copy-only: the caller retains the original bytes; this just stores a copy.
        return self._backend.put(record_id, payload)

    def backend(self) -> ColdStorageBackend:
        return self._backend


@dataclass
class ObjectStorageConfig:
    """Connection config for a future object-storage backend (adapter-ready)."""

    bucket: str
    prefix: str = "retention/"
    endpoint: Optional[str] = None  # None => provider default
    region: Optional[str] = None

    def __post_init__(self) -> None:
        bucket = text_or_none(self.bucket, 256)
        prefix = text_or_none(self.prefix, 512)
        endpoint = None if self.endpoint is None else text_or_none(
            self.endpoint, 512)
        region = None if self.region is None else text_or_none(
            self.region, 128)
        if not bucket or prefix is None \
                or prefix.startswith(("/", "\\")) \
                or ".." in prefix.replace("\\", "/").split("/") \
                or (self.endpoint is not None and (
                    not endpoint
                    or not endpoint.startswith(HTTP_SCHEME_PREFIXES))) \
                or (self.region is not None and not region):
            raise ValueError("object storage config shape invalid")
        self.bucket, self.prefix = bucket, prefix
        self.endpoint, self.region = endpoint, region


class ObjectStorageArchiveTarget(ArchivalTarget):
    """Adapter for object storage (S3/GCS/...).

    Ships as an injection point, NOT a live integration: it accepts a
    ``ColdStorageBackend`` (e.g. a boto3-backed implementation supplied at
    wiring time) so the provider swap is a config change. Without a backend it
    fails closed rather than silently dropping data.
    """

    def __init__(
        self, config: ObjectStorageConfig, backend: Optional[ColdStorageBackend] = None
    ) -> None:
        self.config = config
        self._backend = backend

    def archive(self, record_id: str, payload: bytes, meta: LifecycleMetadata) -> str:
        if self._backend is None:
            raise RuntimeError(
                "ObjectStorageArchiveTarget has no ColdStorageBackend wired; "
                "inject a provider client before use (fail-closed, not silent)"
            )
        one = record_id_or_none(record_id)
        data = payload_bytes_or_none(payload)
        if one is None or data is None or ".." in one.replace(
                "\\", "/").split("/"):
            raise ValueError("object storage archive shape invalid")
        key = f"{self.config.prefix}{one}"
        return self._backend.put(key, data)
