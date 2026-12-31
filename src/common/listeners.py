"""Listener removal sole authority (backend-five16).

RateLimitManager copied the identical
``remove_listener`` (remove-or-False) (compliance registry deleted repay4-next15). One mixin; registration and
notification stay with each owner.

Judgement (removed returns True, ValueError including
subclasses returns False, any other exception or
BaseException propagates) sole authority is the TS
core ``sidecar/src/listener-remove-judgement.ts``
(IPC ``listeners.remove``, global_legacy envelope
-- this module does not touch account/Space);
the former Python judgement was deleted
(dual-engine 261A). This module is a thin
adapter probing in the old order
(_listeners attribute, remove attribute, remove
call including equality probes), typed facts
(outcome enum, ValueError classification boolean
and probe error stage) cross IPC, the callback,
list contents and exception text never cross IPC
and are refilled locally, and a core outage
fails closed (no True/False verdict is
fabricated locally).
"""
from __future__ import annotations

from typing import Any, Callable, List


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import listener_remove_judgement as contract

    return contract.judge("listener_remove_judgement", params)


class ListenerRegistryMixin:
    """持 ``_listeners`` 列表的事件源。"""

    _listeners: List[Callable[[Any], None]]

    def remove_listener(self, callback: Callable[[Any], None]) -> bool:
        """Remove a listener. Returns True if found."""
        facts: dict[str, Any] = {"op": "remove"}
        probe_exc = None
        try:
            listeners = self._listeners
        except BaseException as exc:  # noqa: BLE001 - old-order probe
            facts["outcome"] = "error"
            facts["error_stage"] = "listeners_attr"
            facts["error_is_value_error"] = isinstance(exc, ValueError)
            probe_exc = exc
        else:
            try:
                remove = listeners.remove
            except BaseException as exc:  # noqa: BLE001 - probe
                facts["outcome"] = "error"
                facts["error_stage"] = "remove_attr"
                facts["error_is_value_error"] = isinstance(
                    exc, ValueError)
                probe_exc = exc
            else:
                try:
                    remove(callback)
                except BaseException as exc:  # noqa: BLE001 - probe
                    facts["outcome"] = "error"
                    facts["error_stage"] = "remove_call"
                    facts["error_is_value_error"] = isinstance(
                        exc, ValueError)
                    probe_exc = exc
                else:
                    facts["outcome"] = "removed"
        verdict = _judge(facts)
        action = verdict.get("action")
        if action == "return_true":
            return True
        if action == "return_false":
            return False
        if action == "raise_probe" and probe_exc is not None:
            raise probe_exc
        raise RuntimeError("监听者移除判定核心返回无效结果")
