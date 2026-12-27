"""Tool shape judgement sole authority (tool-check 20261226).

Tool surfaces take shapes from model output, plugin/MCP listings and
caller code.  A wrong shape reading is fail-open in the worst places:
a permission checker returning ``"false"`` bool()-read as allowed, a
tool returning ``{"success": "false"}`` recorded as a successful
action, non-mapping inputs silently replaced with ``{}`` and the tool
executed anyway, and the registered ``Tool`` object staying a live
alias its holder can mutate (fn/permission) after approval.  This
module only judges shapes, fail-closed, delegating label/timeout/
single-line judgement to ``catalog_value``/``policy_value``:
containers are never str()-ified into repr identities, a bare string
is one entry, and only the true boolean ``True`` opens a gate.
Lifecycle/approval/permission policy stays with the registries.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from .catalog_value import label_or_none, timeout_or_none
from .policy_value import single_line_text, str_entries, true_bool

MAX_LABEL = 200
MAX_DESCRIPTION = 4000
MAX_DEPENDENCIES = 64
MAX_SCHEMA_KEYS = 256
RISKS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def tool_label_or_none(value: Any) -> Optional[str]:
    """Tool id/name/capability/permission shape or None (never repr)."""
    return label_or_none(value, MAX_LABEL)


def tool_text_or_none(value: Any, cap: int = MAX_DESCRIPTION) -> Optional[str]:
    """Bounded description text or None; empty reads None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > cap:
        return None
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in text):
        return None
    return text


def tool_risk_or_none(value: Any) -> Optional[str]:
    """Risk vocabulary LOW/MEDIUM/HIGH/CRITICAL (case folds) or None."""
    if not isinstance(value, str):
        return None
    text = value.strip().upper()
    return text if text in RISKS else None


def tool_timeout_or_none(value: Any) -> Optional[float]:
    """Timeout seconds: true finite number in (0, 600] or None."""
    return timeout_or_none(value, low=1e-9, high=600.0)


def tool_dependencies_or_none(value: Any) -> Optional[List[str]]:
    """Dependency labels: bounded list of labels or None.

    A bare string is shape garbage here, never its characters;
    ``None`` reads the empty list (the dataclass default shape).
    """
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > MAX_DEPENDENCIES:
        return None
    out: List[str] = []
    for item in value:
        label = tool_label_or_none(item)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def tool_sensitive_keys(value: Any) -> List[str]:
    """Sensitive input key names; a bare string is one key."""
    return [k for k in str_entries(value) if k]


def tool_gate_true(value: Any) -> bool:
    """Gate verdict: only true boolean True opens (``"false"`` no)."""
    return true_bool(value)


def tool_reported_failure(output: Any) -> bool:
    """In-band tool verdict: explicit False/0/``"false"`` is failure.

    Only a mapping carrying a ``success`` key can report; a missing
    key keeps the historical success reading, but a present garbage
    verdict never bool()-reads as success.
    """
    if not isinstance(output, dict) or "success" not in output:
        return False
    verdict = output.get("success")
    if verdict is True:
        return False
    return True


def tool_schema_copy(value: Any) -> Optional[Dict[str, Any]]:
    """Deep-copied bounded JSON-like schema mapping or None.

    ``None`` reads the empty schema; a non-mapping, non-string keys,
    cycles or unbounded nesting read None (caller refuses) instead
    of riding into validation/audit as a repr or a crash.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > MAX_SCHEMA_KEYS:
        return None
    seen = set()

    def copy(item: Any, depth: int) -> Any:
        if depth > 8:
            raise ValueError("schema too deep")
        if item is None or isinstance(item, bool):
            return item
        if isinstance(item, int):
            if abs(item) > 10 ** 18:
                raise ValueError("schema int too large")
            return item
        if isinstance(item, float):
            if not math.isfinite(item):
                raise ValueError("schema float not finite")
            return item
        if isinstance(item, str):
            if len(item) > 8192:
                raise ValueError("schema string too long")
            return item
        if isinstance(item, (list, tuple)):
            if id(item) in seen or len(item) > 1000:
                raise ValueError("schema cycle/too large")
            seen.add(id(item))
            try:
                return [copy(v, depth + 1) for v in item]
            finally:
                seen.discard(id(item))
        if isinstance(item, dict):
            if id(item) in seen or len(item) > MAX_SCHEMA_KEYS:
                raise ValueError("schema cycle/too large")
            seen.add(id(item))
            try:
                out = {}
                for key, val in item.items():
                    if not isinstance(key, str) or len(key) > 256:
                        raise ValueError("schema key shape")
                    out[key] = copy(val, depth + 1)
                return out
            finally:
                seen.discard(id(item))
        raise ValueError("schema value shape")

    try:
        return copy(value, 0)
    except (ValueError, RecursionError):
        return None


def tool_audit_text(value: Any, cap: int = 200) -> str:
    """Bounded single-line audit/error text (never repr, no forging)."""
    return single_line_text(value, cap)


def tool_top_k_or_none(value: Any) -> Optional[int]:
    """Selection count: true int in [0, 100] or None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 100 else None


# --- tool-check-b: dual tool judgement contract shapes ---
# Residual: seven tool adapters (datetime/deep_research/file/
# media/plugin/research/builtin_wrapper) echoed container reprs
# (secrets) into envelope/errors, crashed unhashable method /
# bare params / non-mapping response or outcome, and let secret
# params ride. Delegates failure_value, no second copy.

def judged_tool_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_tool_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_tool_params(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def tool_error_parts(error: Any, fallback: str) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
