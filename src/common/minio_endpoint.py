"""MinIO/S3 endpoint single exit (minio, Apache-2.0).

Hughes 2026-12-30 global hot patrol9: minio-py (1,078 stars,
Apache-2.0, wheel LICENSE read) was the queued backup house --
Jarvis had queue/db clients but no S3 object-storage organ.
Used directly as a library; ``minio_endpoint_check`` validates
pasted endpoint[/bucket] items through the upstream ``Minio``
constructor and ``check_bucket_name`` and returns only parsed
host/port/secure/bucket so Hughes can verify a storage endpoint
from the tools page without connecting anywhere or ever echoing
credentials.  Fail-closed: bad input -> None.
"""

from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

import re
from urllib.parse import urlsplit

__all__ = ["minio_endpoint_check"]

_MAX_LEN = 4096
_MAX_ENDPOINTS = 32


def minio_endpoint_check(text: object) -> dict | None:
    """S3 endpoint summary for an endpoint list, or ``None``."""
    if type(text) is not str or not text.strip():
        return None
    if len(text) > _MAX_LEN:
        return None
    items = [s.strip() for s in re.split(r"[,\n]", text) if s.strip()]
    if not items or len(items) > _MAX_ENDPOINTS:
        return None
    if len(set(items)) != len(items):
        return None
    from minio import Minio
    from minio.helpers import check_bucket_name

    endpoints = []
    for item in items:
        if "@" in item or "?" in item or "#" in item:
            return None
        secure = True
        rest = item
        if "://" in item:
            scheme, rest = item.split("://", 1)
            if scheme not in HTTP_SCHEMES:
                return None
            secure = scheme == "https"
        bucket = None
        if "/" in rest:
            rest, bucket = rest.split("/", 1)
            if not bucket or "/" in bucket:
                return None
        if not rest or " " in rest:
            return None
        try:
            Minio(rest, secure=secure)
            if bucket is not None:
                check_bucket_name(bucket, strict=True)
        except Exception:
            return None
        parts = urlsplit("//" + rest)
        try:
            port = parts.port
        except ValueError:
            return None
        if not parts.hostname:
            return None
        endpoints.append({
            "host": parts.hostname,
            "port": port or (443 if secure else 80),
            "secure": secure,
            "bucket": bucket,
        })
    return {
        "provider": "minio",
        "endpoint_count": len(endpoints),
        "secure_count": sum(1 for e in endpoints if e["secure"]),
        "bucket_count": sum(1 for e in endpoints if e["bucket"]),
        "endpoints": endpoints,
    }
