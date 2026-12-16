"""OpenClaw design ports for Jarvis (F line, feature/f-three-port).

First module: unified channel envelope + session lock, design-ported
from openclaw/openclaw (MIT). No upstream code was checked out,
copied, or executed; see THIRD_PARTY_NOTICES.md and
SBOM-openclaw.json in this package. Behind a feature flag that
defaults OFF; no real channel is connected and nothing is wired into
the Runtime main path.
"""

from .channel_envelope import (
    DELIVERY_CONFIRMED,
    DELIVERY_FAILED,
    DELIVERY_SUBMITTED,
    DELIVERY_UNKNOWN,
    ChannelRouter,
    LockMismatchError,
    NormalizedInbound,
    OpenClawChannelDisabled,
    OutboundEnvelope,
    UnboundRouteError,
    channel_enabled,
    check_reply_lock,
)

__all__ = [
    "DELIVERY_CONFIRMED",
    "DELIVERY_FAILED",
    "DELIVERY_SUBMITTED",
    "DELIVERY_UNKNOWN",
    "ChannelRouter",
    "LockMismatchError",
    "NormalizedInbound",
    "OpenClawChannelDisabled",
    "OutboundEnvelope",
    "UnboundRouteError",
    "channel_enabled",
    "check_reply_lock",
]
