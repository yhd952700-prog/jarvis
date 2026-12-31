"""JSON5 config parsing via pyjson5.

Single exit point: parsing JSON5 text (comments, unquoted keys,
trailing commas, single-quoted strings -- the VSCode/tsconfig config
dialect) delegates to ``json5`` 0.18.0 (Apache-2.0, LICENSE original
read; zero runtime dependencies), instead of hand-written comment
stripping at call sites. Added 2026-12-30 patrol takeover101;
verified by real install/run (isolated target). Strict JSON stays
with json_codec/pydantic-core; this exit is JSON5 only, no dual authority.

Fail-closed pitfalls measured upstream and blocked here: non-str
input raises TypeError leaking internals, so inputs are type-checked
(bool/bytes are not str) and every upstream exception returns None,
never a guess. JSON5 Infinity/NaN parse to non-finite floats that
strict JSON consumers cannot represent, so any non-finite float
anywhere in the result rejects the whole document.
"""
from __future__ import annotations

import math
from typing import Any, Optional

_MAX_CHARS = 1_000_000


def _finite(value: Any, _depth: int = 0) -> bool:
    if _depth > 100:
        return False
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite(v, _depth + 1) for v in value.values())
    if isinstance(value, list):
        return all(_finite(v, _depth + 1) for v in value)
    return True


def parse_json5(value: object) -> Optional[Any]:
    """Parsed JSON5 document; garbage/non-finite -> None."""
    if type(value) is not str or not value.strip():
        return None
    if len(value) > _MAX_CHARS:
        return None
    try:
        import json5

        result = json5.loads(value)
    except Exception:
        return None
    if not _finite(result):
        return None
    return result
