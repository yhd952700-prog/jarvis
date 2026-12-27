"""Shared takeover dispatch gate (computer-screen): one check, all faces.

Hughes takeover (or ops pause) blocks NEW dispatch to that Bot on every
dispatch face -- chat, Goal, a2b delegate, team delegate, resident
pump. Faces must not each re-implement the check (that is how delegate/
resident were missed). Fail-soft like the existing chat/Goal gates: if
the ops store cannot be read, dispatch is not blocked (control-plane
failure must not take down the main chain), but a takeover record that
IS present always blocks.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


def dispatch_block(*keys: Any) -> Optional[Dict[str, Any]]:
    """Return {bot_id, taken_over, paused, message} if any key is blocked."""
    from src.common.gate_value import gate_flag, gate_identity_or_none

    candidates = []
    for raw in keys:
        # Container/bool/int identities never repr into a query or log.
        key = gate_identity_or_none(raw)
        if key and key not in candidates:
            candidates.append(key)
    if not candidates:
        return None
    try:
        from .ops_console import get_ops_store

        store = get_ops_store()
        for key in candidates:
            taken = store.takeover_of(key) is not None
            paused = gate_flag(store.is_paused(key))
            if not paused:
                paused = _permission_paused(key) or _governance_paused(key)
            if taken or paused:
                return {
                    "bot_id": key, "taken_over": taken, "paused": paused,
                    "code": "bot_dispatch_blocked", "dispatch_blocked": True,
                    "message": (
                        "这个 Bot 正被 Hughes 接管，派工已阻断；释放接管后才能继续派工。"
                        if taken else
                        "这个 Bot 已被暂停，派工已阻断；恢复后才能继续派工。"),
                }
    except Exception:  # noqa: BLE001 - control plane must not break dispatch
        logger.warning("takeover dispatch check failed keys=%s", candidates,
                       exc_info=True)
        return None
    return None


def _permission_paused(key: str) -> bool:
    """UI 暂停面（permission_center）fail-open 读。"""
    try:
        from ..gateway.permission_center_api import get_service

        binding = get_service().store.get_agent_permission(key)
        from src.common.gate_value import gate_flag

        return bool(isinstance(binding, dict)
                    and gate_flag(binding.get("paused")))
    except Exception:  # noqa: BLE001
        logger.warning("permission paused check failed bot=%s", key,
                       exc_info=True)
        return False


def _governance_paused(key: str) -> bool:
    """治理 per-Bot 暂停面 fail-open 读（全局/急停不扩）。"""
    try:
        from .governance_control import bot_governance_paused

        from src.common.gate_value import gate_flag

        return gate_flag(bot_governance_paused(key))
    except Exception:  # noqa: BLE001
        logger.warning("governance paused check failed bot=%s", key,
                       exc_info=True)
        return False


class DispatchBlockedError(ValueError):
    """423-shaped block for delegate faces (ValueError for legacy mapping)."""

    status_code = 423
    code = "bot_dispatch_blocked"

    def __init__(self, block: Dict[str, Any]):
        from src.common.gate_value import clean_block

        self.block = clean_block(block)
        super().__init__(self.block["message"])


def assert_dispatch_allowed(*keys: Any) -> None:
    block = dispatch_block(*keys)
    if block is not None:
        raise DispatchBlockedError(block)


__all__ = ["DispatchBlockedError", "assert_dispatch_allowed", "dispatch_block"]
