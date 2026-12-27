"""Frontmatter shape judgement sole authority (frontmatter-check
2026-12-27).

The dual-engine skill frontmatter adapter took tampered shapes
straight through: a container space stringified (secret fields
included) into the IPC envelope, a huge space rode, an
unhashable method crashed ``build_request``, an unknown method
echoed, bare-string params crashed, secret-named params rode
into the request and back out on refusal params, non-mapping
responses/errors crashed ``unwrap_response`` while container
error name/message rode repr into the raised error,
transport/sidecar exceptions echoed their raw text, garbage
envelope fields touched the sidecar, and a non-mapping
sidecar outcome crashed. Garbage now fails closed; judgement
delegates to ``failure_value`` (no second copy). The TS
frontmatter core itself, the hardened YAML parsing in
``skill_frontmatter`` and metadata-check's judged
metadata/raw_frontmatter record shapes are not redone.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "frontmatter_error_parts",
    "judged_frontmatter_method",
    "judged_frontmatter_params",
    "judged_frontmatter_space",
]


def judged_frontmatter_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_frontmatter_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_frontmatter_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def frontmatter_error_parts(error: Any) -> dict:
    """Judged error parts; neutral frontmatter label, no echo."""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "skill frontmatter core refused"
    return parts
