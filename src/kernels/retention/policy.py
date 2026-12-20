"""HD-06 — retention policy interface and implementations.

A :class:`RetentionPolicy` turns (record metadata, config, now) into a
:class:`RetentionDecision`. The policy NEVER performs the action itself -- the
:class:`~src.kernels.retention.manager.RetentionManager` executes it, and the
manager's hard guard guarantees originals are never deleted regardless of what
the policy decides.

The shipped policies are:

* :class:`NoDeletePolicy` -- the safe default; retains everything.
* :class:`ArchiveOnlyPolicy` -- copies to cold storage, never deletes.
* :class:`ConfigurableRetentionPolicy` -- dispatches on the configured
  :class:`~src.kernels.retention.config.RetentionMode`, still honouring the
  immutable-original invariant.

Judgement sole authority (dual-engine forty-second batch A): the three
policies' verdicts live ONLY in the TypeScript core
``sidecar/src/retention-policy.ts`` (IPC ``retention.policy``); the Python
judgement that used to live here was deleted and this module is now the
adapter over ``src/dual_engine/retention_policy.py``. Only typed facts
cross IPC -- policy kind, under-hold boolean, lifecycle state, configured
mode, record class, record age in days and the delete horizon; never a
record id, hold id, timestamp, path or record content. Core unavailable
fails closed as keep (reason ``core_unavailable``): nothing is archived
or deleted on a fabricated verdict.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .config import RetentionConfig
from .lifecycle import LifecycleMetadata, LifecycleState

logger = logging.getLogger(__name__)


@dataclass
class RetentionDecision:
    """What the policy wants done with a record (the manager enforces safety)."""

    action: str  #: "keep" | "archive" | "delete_derivative" | "blocked_by_hold"
    rationale: str
    next_state: LifecycleState
    deletable_target: bool = False  #: True only when the target may be purged


def _core_decide(
    policy_kind: str,
    meta: LifecycleMetadata,
    config: RetentionConfig,
    now: float,
) -> RetentionDecision:
    """One TS-core verdict adapted back to RetentionDecision.

    Fail closed on any core/transport failure: keep, current state,
    never deletable -- the manager counts it as a keep and nothing
    destructive happens without the sole-authority verdict.
    """
    from src.dual_engine.retention_policy import GLOBAL_SPACE, default_client

    try:
        verdict = default_client().call("decide", GLOBAL_SPACE, {
            "policy_kind": policy_kind,
            "under_hold": meta.is_under_hold(),
            "state": meta.state.value,
            "mode": config.mode.value,
            "record_class": meta.record_class.value,
            "age_days": (now - meta.created_at) / 86400.0,
            "delete_after_days": config.delete_after_days,
        })
        return RetentionDecision(
            str(verdict["action"]),
            str(verdict["rationale"]),
            LifecycleState(str(verdict["next_state"])),
            bool(verdict["deletable_target"]),
        )
    except Exception:
        logger.warning(
            "retention policy: TS core unavailable; failing closed as keep",
            exc_info=True)
        return RetentionDecision(
            "keep",
            "core_unavailable: retention judgement unavailable, "
            "failing closed as keep",
            meta.state,
        )


class RetentionPolicy(ABC):
    """Policy-neutral retention decision interface."""

    @abstractmethod
    def decide(
        self, meta: LifecycleMetadata, config: RetentionConfig, now: float
    ) -> RetentionDecision:
        """Return the desired action for ``meta`` under ``config`` at time ``now``."""
        raise NotImplementedError


class NoDeletePolicy(RetentionPolicy):
    """Default policy: retain everything; never delete anything."""

    def decide(
        self, meta: LifecycleMetadata, config: RetentionConfig, now: float
    ) -> RetentionDecision:
        return _core_decide("no_delete", meta, config, now)


class ArchiveOnlyPolicy(RetentionPolicy):
    """Copy originals to cold storage; never delete anything."""

    def decide(
        self, meta: LifecycleMetadata, config: RetentionConfig, now: float
    ) -> RetentionDecision:
        return _core_decide("archive_only", meta, config, now)


class ConfigurableRetentionPolicy(RetentionPolicy):
    """Dispatch on the configured :class:`RetentionMode`.

    Even in ``DELETE_AFTER_DAYS`` mode, the immutable-original invariant holds:
    originals are kept; only derivative copies past their horizon may be purged.
    """

    def decide(
        self, meta: LifecycleMetadata, config: RetentionConfig, now: float
    ) -> RetentionDecision:
        return _core_decide("configurable", meta, config, now)
