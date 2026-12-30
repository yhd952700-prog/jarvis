"""HD-06 — retention policy-neutral configuration.

The retention subsystem is *policy-neutral*: it ships with a hard SAFE DEFAULT of
**never delete, overwrite, or destroy original immutable history**, and every
final retention rule is configurable through a single reserved switch
(``JARVIS_RETENTION_POLICY``) so the owner can set the real policy later
**without code changes**.

The legal retention period itself is a *sovereign* decision and is deliberately
NOT decided here -- the switch is a placeholder that the owner fills in. This
module only parses that switch and exposes a structured :class:`RetentionConfig`.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional

#: Environment variable carrying the retention policy selection. Mirrors the
#: enforcement control-point pattern (``JARVIS_KERNEL_POLICY_ENFORCE``): a single,
#: reversible, deployment-side switch.
RETENTION_POLICY_ENV = "JARVIS_RETENTION_POLICY"


class RetentionMode(str, Enum):
    """Final retention modes.

    The default and only guaranteed-safe mode is :attr:`NO_DELETE`. The other
    modes are opt-in and still must honour the hard invariant that
    **original immutable history is never deleted**.
    """

    NO_DELETE = "NO_DELETE"  #: keep everything forever (default; never deletes)
    ARCHIVE_ONLY = "ARCHIVE_ONLY"  #: copy originals to cold storage, retain originals
    #: Reserved. Only ever deletes *derivative* copies after a horizon; originals
    #: are still protected. Requires an explicit ``DELETE_AFTER_DAYS:<n>`` spec.
    DELETE_AFTER_DAYS = "DELETE_AFTER_DAYS"


# Human-readable help surfaced when the spec is malformed.
@dataclass(frozen=True)
class RetentionConfig:
    """Structured retention configuration (policy-neutral, switch-driven)."""

    mode: RetentionMode = RetentionMode.NO_DELETE
    #: Only meaningful in DELETE_AFTER_DAYS mode, and only ever applied to
    #: DERIVATIVE copies. ``None`` means "no horizon configured".
    delete_after_days: Optional[int] = None
    #: Root directory for the cold-storage / archival adapter.
    cold_storage_root: str = ".retention_cold"
    #: Hard invariant. When True (the default) the manager refuses to delete,
    #: overwrite, or destroy any record classified ``IMMUTABLE_ORIGINAL``.
    protect_immutable_originals: bool = True
    #: Optional human-readable note recorded for auditability of the chosen policy.
    note: str = ""

    def __post_init__(self) -> None:
        # Direct construction is judged like the parsed verdict:
        # garbage fails closed as NO_DELETE, never crashes as_dict,
        # never echoes containers, and "false" never unprotects
        # immutable originals.
        from src.common.config_value import text_or_none
        from src.common.policy_value import single_line_text

        mode = self.mode if isinstance(self.mode, RetentionMode) \
            else RetentionMode.NO_DELETE
        object.__setattr__(self, "mode", mode)
        days = self.delete_after_days
        if mode is not RetentionMode.DELETE_AFTER_DAYS \
                or isinstance(days, bool) or not isinstance(days, int) \
                or not 0 <= days <= 36500:
            object.__setattr__(self, "delete_after_days", None)
            if mode is RetentionMode.DELETE_AFTER_DAYS:
                object.__setattr__(self, "mode", RetentionMode.NO_DELETE)
        root = text_or_none(self.cold_storage_root, 1024)
        object.__setattr__(
            self, "cold_storage_root", root or ".retention_cold")
        object.__setattr__(
            self, "protect_immutable_originals",
            self.protect_immutable_originals
            if isinstance(self.protect_immutable_originals, bool) else True)
        object.__setattr__(
            self, "note", single_line_text(self.note, 512))

    def as_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode.value,
            "delete_after_days": self.delete_after_days,
            "cold_storage_root": self.cold_storage_root,
            "protect_immutable_originals": self.protect_immutable_originals,
            "note": self.note,
        }


logger = logging.getLogger(__name__)


def parse_policy_spec(spec: Optional[str]) -> RetentionConfig:
    """Parse a retention policy spec string into a :class:`RetentionConfig`.

    Spec forms:
      * ``""`` (unset)            -> NO_DELETE (the safe default)
      * ``"NO_DELETE"``           -> NO_DELETE
      * ``"ARCHIVE_ONLY"``        -> ARCHIVE_ONLY (copies to cold storage)
      * ``"DELETE_AFTER_DAYS:365"`` -> DELETE_AFTER_DAYS, horizon 365 (derivatives only)

    Judgement sole authority (dual-engine forty-third batch A):
    the parse lives ONLY in the TypeScript core
    ``sidecar/src/retention-planning.ts`` (IPC
    ``retention.planning``); the Python judgement that used to
    live here was deleted and this module is now the adapter
    over ``src/dual_engine/retention_planning.py``. Only the
    operator config spec string crosses IPC -- never a record
    id, hold id, timestamp, path or record content. Core
    unavailable fails closed as the NO_DELETE safe default
    (note ``core_unavailable``): no delete horizon is ever
    fabricated, and a malformed spec still raises ValueError
    whenever the core is reachable.

    Raises:
        ValueError: on an unknown mode or a malformed DELETE_AFTER_DAYS spec.
    """
    from src.dual_engine.retention_planning import (
        GLOBAL_SPACE,
        RetentionPlanningRefusalError,
        default_client,
    )

    if spec is not None and not isinstance(spec, str):
        raise ValueError("retention policy spec must be a string")
    try:
        verdict = default_client().call(
            "parse_spec", GLOBAL_SPACE, {"spec": spec})
    except RetentionPlanningRefusalError as exc:
        if exc.reason == "retention_planning_invalid_spec":
            raise ValueError(
                f"{RETENTION_POLICY_ENV}: {exc}") from exc
        raise
    except Exception:
        logger.warning(
            "retention config: TS core unavailable; failing "
            "closed as NO_DELETE safe default", exc_info=True)
        return RetentionConfig(
            mode=RetentionMode.NO_DELETE,
            note="core_unavailable: retention planning judgement "
                 "unavailable, failing closed as NO_DELETE",
        )
    # Verdict shape judgement (policy-check-b): a garbled verdict
    # (delete_after_days="false"/-5, bogus mode, repr note) must
    # fail closed as NO_DELETE, never crash or fabricate a horizon.
    from src.common.policy_value import single_line_text
    if not isinstance(verdict, dict) \
            or verdict.get("mode") not in RetentionMode.__members__ \
            or not isinstance(verdict.get("note"), str) \
            or len(verdict["note"]) > 512:
        return RetentionConfig(
            mode=RetentionMode.NO_DELETE,
            note="invalid_verdict: retention planning verdict shape "
                 "invalid, failing closed as NO_DELETE")
    mode = RetentionMode[verdict["mode"]]
    delete_after = verdict.get("delete_after_days")
    if mode is RetentionMode.DELETE_AFTER_DAYS:
        if isinstance(delete_after, bool) \
                or not isinstance(delete_after, int) \
                or not 0 <= delete_after <= 36500:
            return RetentionConfig(
                mode=RetentionMode.NO_DELETE,
                note="invalid_verdict: delete horizon shape invalid, "
                     "failing closed as NO_DELETE")
    elif delete_after is not None:
        return RetentionConfig(
            mode=RetentionMode.NO_DELETE,
            note="invalid_verdict: horizon without delete mode, "
                 "failing closed as NO_DELETE")
    return RetentionConfig(
        mode=mode,
        delete_after_days=delete_after,
        note=single_line_text(verdict["note"], 512),
    )


def load_retention_config() -> RetentionConfig:
    """Read the retention config from the environment (defaults to NO_DELETE)."""
    return parse_policy_spec(os.environ.get(RETENTION_POLICY_ENV))
