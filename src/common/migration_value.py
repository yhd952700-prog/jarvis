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


# --- migration-check-b: startup migration + p08 stamp shapes ---

OUTCOME_ACTIONS = frozenset({
    "up_to_date", "migrated", "fresh_install",
    "skipped_unsupported", "unversioned_migrated",
})
KNOWN_HASH_ALGS = frozenset({"sha256"})


def revision_or_none(value: Any) -> Optional[str]:
    """Alembic revision: bounded id, never a path fragment."""
    from src.common.plugin_value import plugin_id_or_none

    return plugin_id_or_none(value)


def path_or_none(value: Any) -> Optional[str]:
    """Filesystem path text; containers/bytes/garbage read None."""
    import os

    if isinstance(value, os.PathLike):
        value = os.fspath(value)
    if not isinstance(value, str) or not value or "\x00" in value:
        return None
    return value


def roots_or_empty(value: Any) -> list:
    """Scan roots: real list/tuple of path texts; bare string empty."""
    if not isinstance(value, (list, tuple)):
        return []
    return [p for p in (path_or_none(v) for v in value) if p]


def declared_alg_or_none(value: Any) -> Optional[str]:
    """Declared hash_alg only when a known algorithm name."""
    from src.common.chain_value import judged_alg

    return judged_alg(value, KNOWN_HASH_ALGS)


def outcome_action(value: Any) -> str:
    return value if isinstance(value, str) \
        and value in OUTCOME_ACTIONS else "unknown"


def outcome_checks(value: Any) -> dict:
    """Check map: judged labels, only real True reads True."""
    checks = dict_or_empty(value)
    out = {}
    for key, val in checks.items():
        label = label_or_none(key, 128)
        if label:
            out[label] = val is True
    return out


# --- migration-check-c: shadow principal migration shapes ---

def backup_flag(value: Any) -> bool:
    """Pre-write backup stays on unless exactly False disables it.

    A garbage ``backup=""``/``0`` must never silently skip the only
    recovery copy while ``apply`` writes.
    """
    return value is not False


def backend_or_none(value: Any, allowed: Any) -> Optional[str]:
    """Identity backend: exact known name only, never guessed."""
    if type(value) is str and value in allowed:
        return value
    return None


def judged_time(value: Any) -> tuple[bool, Optional[float]]:
    """(ok, epoch): stored None is ok; exact finite numbers only.

    Text/bool/container timestamps are not ok -- the caller must not
    merge/delete rows whose join order it cannot judge.
    """
    import math

    if value is None:
        return True, None
    if type(value) in (int, float) and math.isfinite(value):
        return True, float(value)
    return False, None


def superior_flag(value: Any) -> bool:
    """Stored superior-key-use: only exact True / integer 1 grant it.

    Text ``"false"`` bool()-read as True and a migration re-sign
    would legitimize the flip.
    """
    return value is True or (type(value) is int and value == 1)


def sqlite_ro_uri(path: str) -> str:
    """Read-only sqlite URI with the path quoted as a path.

    An unquoted ``?``/``#`` in a filename was parsed as URI query,
    crashing or opening a different file than the one named.
    """
    from urllib.parse import quote

    return "file:" + quote(path) + "?mode=ro"
