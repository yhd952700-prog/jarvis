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

from typing import Any

__all__ = [
    "frontmatter_error_parts",
    "judged_frontmatter_method",
    "judged_frontmatter_params",
    "judged_frontmatter_space",
]


from src.common.failure_value import failure_space_or_none as judged_frontmatter_space  # noqa: F401


from src.common.failure_value import failure_method_or_none as judged_frontmatter_method  # noqa: F401


from src.common.failure_value import failure_params_judged as judged_frontmatter_params  # noqa: F401


def frontmatter_error_parts(error: Any) -> dict:
    """Judged error parts; neutral frontmatter label, no echo."""
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'skill frontmatter core refused')
