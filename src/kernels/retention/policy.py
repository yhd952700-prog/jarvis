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


_ACTIONS = frozenset({"keep", "archive", "delete_derivative",
                      "blocked_by_hold"})
_KINDS = frozenset({"no_delete", "archive_only", "configurable"})


def _keep(meta, reason: str) -> RetentionDecision:
    state = getattr(meta, "state", None)
    if not isinstance(state, LifecycleState):
        state = LifecycleState.ACTIVE
    return RetentionDecision("keep", reason, state, False)


def _core_decide(
    policy_kind: str,
    meta: LifecycleMetadata,
    config: RetentionConfig,
    now: float,
) -> RetentionDecision:
    """One TS-core verdict adapted back to RetentionDecision.

    Fail closed on any core/transport failure AND on any verdict
    or input shape that is not exactly the contract
    (policy-check-b): ``bool("false")`` read a string verdict as
    deletable, a bogus action rode through, and garbage
    meta/config crashed the fail-closed path itself.  Nothing is
    archived or deleted on a fabricated/garbled verdict.
    """
    from src.common.policy_value import finite_number, single_line_text
    from src.dual_engine.retention_policy import GLOBAL_SPACE, default_client
    from .config import RetentionMode
    from .lifecycle import RecordClass

    now_num = finite_number(now)
    created = finite_number(getattr(meta, "created_at", None))
    if policy_kind not in _KINDS or now_num is None or created is None \
            or not isinstance(getattr(meta, "state", None), LifecycleState) \
            or not isinstance(getattr(meta, "record_class", None), RecordClass) \
            or not isinstance(getattr(meta, "legal_hold_ids", None),
                              (list, tuple)) \
            or not isinstance(getattr(config, "mode", None), RetentionMode):
        return _keep(meta, "invalid_input: retention judgement input "
                           "shape invalid, failing closed as keep")
    delete_after = getattr(config, "delete_after_days", None)
    if delete_after is not None and (
            isinstance(delete_after, bool)
            or not isinstance(delete_after, int)
            or not 0 <= delete_after <= 36500):
        return _keep(meta, "invalid_input: delete horizon shape "
                           "invalid, failing closed as keep")
    age_days = (now_num - created) / 86400.0
    if not -36500.0 <= age_days <= 36500.0:
        return _keep(meta, "invalid_input: record age out of range, "
                           "failing closed as keep")
    try:
        verdict = default_client().call("decide", GLOBAL_SPACE, {
            "policy_kind": policy_kind,
            "under_hold": bool(meta.legal_hold_ids),
            "state": meta.state.value,
            "mode": config.mode.value,
            "record_class": meta.record_class.value,
            "age_days": age_days,
            "delete_after_days": delete_after,
        })
    except Exception:
        logger.warning(
            "retention policy: TS core unavailable; failing closed as keep",
            exc_info=True)
        return _keep(meta, "core_unavailable: retention judgement "
                           "unavailable, failing closed as keep")
    if not isinstance(verdict, dict):
        return _keep(meta, "invalid_verdict: retention verdict shape "
                           "invalid, failing closed as keep")
    action = verdict.get("action")
    rationale = verdict.get("rationale")
    next_state = verdict.get("next_state")
    deletable = verdict.get("deletable_target")
    if action not in _ACTIONS or not isinstance(rationale, str) \
            or len(rationale) > 512 \
            or next_state not in LifecycleState.__members__ \
            or not isinstance(deletable, bool) \
            or (deletable and action != "delete_derivative"):
        return _keep(meta, "invalid_verdict: retention verdict shape "
                           "invalid, failing closed as keep")
    return RetentionDecision(
        action,
        single_line_text(rationale, 512),
        LifecycleState[next_state],
        deletable,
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
