"""Qdrant status single exit (OSS face 12, 2026-12-31).

Qdrant (Apache-2.0) is the vector-face winner, used whole via the
official qdrant-client: mem0's optional vector backend defaults to
it and the Docker infra stack runs the official server image with
persistence verified. The knowledge vector index itself stays on
the B-12 ruling -- local SQLite is its sole backend and explicit
JARVIS_VECTOR_BACKEND=qdrant fails closed -- so this exit only
reports status: it never imports qdrant_client, never connects,
never echoes credentials. The face-12 POC proves the official
embedded client (create/upsert/query with a must space_id payload
filter/delete, reopen persistence) on the CI runner.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "qdrant_status"]

PINNED_VERSION = "1.20.0"

PRESET_ARGS = (
    "pip",
    "install",
    f"qdrant-client=={PINNED_VERSION}",
)


def _installed_version() -> str | None:
    return installed_version_or_none("qdrant-client", "qdrant_client")


def qdrant_status() -> dict[str, Any]:
    return preset_status(
        'qdrant-client', PINNED_VERSION, 'Apache-2.0',
        _installed_version(), PRESET_ARGS,
        'runs_vector_search',
        'status only; official client pinned for the mem0 optional '
        'backend and Docker infra stack, knowledge vector index '
        'stays local SQLite (B-12), no connection is opened here')
