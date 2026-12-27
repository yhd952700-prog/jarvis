"""终端会话生命周期（适配 Hermes terminal_backends/lifecycle 本地面）。

状态机：active -> closed（终态，不复活）；active -> paused -> active
（显式恢复，绝不自动恢复）。非法转移拒绝，关闭时清 pending 审批绑定。
Computer lease/idle/wake 属分片 B（Rakazo 模型），不在本权威内造第二套。
"""
from __future__ import annotations

TRANSITIONS = {
    "active": frozenset({"paused", "closed"}),
    "paused": frozenset({"active", "closed"}),
    "closed": frozenset(),
}


class LifecycleError(RuntimeError):
    pass


def transition(session: dict, target: str) -> dict:
    if not isinstance(session, dict) or not isinstance(target, str):
        raise LifecycleError("terminal session transition shape invalid")
    current = session.get("status")
    if not isinstance(current, str) or current not in TRANSITIONS:
        # Missing/garbage/unhashable status never defaults to
        # active and never reprs into the error
        # (lifecycle-check-b 20261227).
        raise LifecycleError("terminal session transition shape invalid")
    if target not in TRANSITIONS.get(current, frozenset()):
        raise LifecycleError(
            f"terminal session cannot move {current} -> {target}")
    session["status"] = target
    if target == "closed":
        session["pending"] = {}
    return session
