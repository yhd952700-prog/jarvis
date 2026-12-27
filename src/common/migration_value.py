"""Plugin migration shape judgement sole authority (migration-check).

Legacy-plugin migration crosses three untrusted shapes: caller
analysis dicts, the TS core verdict, and plugin metadata literals.
A stored ``"false"`` must never read as a network/credential fact,
a container must never str()-ride into a Space identity, an error
message or SKILL.md frontmatter, and a garbage verdict must fail
closed instead of fabricating a migratable conclusion. Judgement
delegates to plugin_value/gate_value; migratability itself stays
with the TS core.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from src.common.gate_value import gate_text
from src.common.plugin_value import (
    capabilities_or_empty,
    dict_or_empty,
    label_or_none,
    text_or_empty,
    true_flag,
)

STATUSES = frozenset({
    "migratable", "blocked_network", "blocked_third_party_deps",
    "blocked_file_io", "blocked_stateful",
})
REASON_KINDS = frozenset({
    "migratable", "blocked_network", "blocked_third_party_deps",
    "blocked_subprocess", "blocked_fixed_write", "blocked_stateful",
})
NOTES = frozenset({"network", "optional", "param_write", "soft_state"})


def space_or_none(value: Any) -> Optional[str]:
    """Envelope Space: bounded single-line label, garbage reads None."""
    return label_or_none(value, 200)


def method_or_none(value: Any, methods: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return value if value in methods else None


def params_or_none(value: Any) -> Optional[dict]:
    if value is None:
        return {}
    return dict(value) if isinstance(value, Mapping) else None


def error_parts(value: Any) -> tuple[str, str, Optional[str]]:
    """(name, message, reason) from a core error; containers never ride."""
    error = dict_or_empty(value)
    name = label_or_none(error.get("name"), 128) or "Error"
    message = gate_text(error.get("message")) or \
        "plugin migration core refused"
    reason = label_or_none(error.get("reason"), 128)
    return name, message, reason


def presence(value: Any) -> bool:
    """Fact presence: real True, or a non-empty real list/tuple/set.

    A bare ``"false"`` string is not presence; containers of garbage
    still count only when they are real sequences of entries.
    """
    if value is True:
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return len(value) > 0
    return False


def name_list(value: Any) -> list:
    """Stored name list: valid labels only, bare string reads empty."""
    return capabilities_or_empty(value)


def analysis_or_empty(value: Any) -> dict:
    return dict_or_empty(value)


def verdict_or_none(value: Any) -> Optional[dict]:
    """TS verdict shape; garbage reads None (caller fails closed)."""
    verdict = dict_or_empty(value)
    if verdict.get("status") not in STATUSES:
        return None
    if verdict.get("reason_kind") not in REASON_KINDS:
        return None
    if not isinstance(verdict.get("needs_network"), bool):
        return None
    notes = verdict.get("notes")
    if not isinstance(notes, (list, tuple)):
        return None
    if any(note not in NOTES for note in notes):
        return None
    return {
        "status": verdict["status"],
        "needs_network": verdict["needs_network"],
        "reason_kind": verdict["reason_kind"],
        "notes": list(notes),
    }


def meta_text(value: Any, high: int = 2000) -> str:
    return text_or_empty(value, high)


def meta_label(value: Any, high: int = 128) -> str:
    """Frontmatter-safe single-line label; garbage reads empty."""
    return label_or_none(value, high) or ""


def flag(value: Any) -> bool:
    return true_flag(value)
