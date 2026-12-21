"""Listener removal sole authority (backend-five16).

ComplianceRegistry and RateLimitManager copied the identical
``remove_listener`` (remove-or-False). One mixin; registration and
notification stay with each owner.
"""

from __future__ import annotations

from typing import Any, Callable, List


class ListenerRegistryMixin:
    """持 ``_listeners`` 列表的事件源。"""

    _listeners: List[Callable[[Any], None]]

    def remove_listener(self, callback: Callable[[Any], None]) -> bool:
        """Remove a listener. Returns True if found."""
        try:
            self._listeners.remove(callback)
            return True
        except ValueError:
            return False
