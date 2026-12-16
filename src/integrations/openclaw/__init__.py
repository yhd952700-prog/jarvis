"""OpenClaw ports for Jarvis (F line).

First module: unified channel envelope + session lock, design-ported
from openclaw/openclaw (MIT). No upstream code was checked out,
copied, or executed; see THIRD_PARTY_NOTICES.md and
SBOM-openclaw.json in this package. Behind a feature flag that
defaults OFF; no real channel is connected and nothing is wired into
the Runtime main path.
"""

from .balanced_json import (
    BalancedJsonFragment,
    OpenClawBalancedJsonDisabled,
    balanced_json_enabled,
    extract_balanced_json_fragments,
    extract_balanced_json_prefix,
)
from .utf16_slice import (
    OpenClawUtf16SliceDisabled,
    avoid_trailing_high_surrogate_break,
    slice_utf16_safe,
    truncate_utf16_safe,
    truncate_with_marker,
    utf16_slice_enabled,
)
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
    "BalancedJsonFragment",
    "OpenClawBalancedJsonDisabled",
    "balanced_json_enabled",
    "extract_balanced_json_fragments",
    "extract_balanced_json_prefix",
    "OpenClawUtf16SliceDisabled",
    "avoid_trailing_high_surrogate_break",
    "slice_utf16_safe",
    "truncate_utf16_safe",
    "truncate_with_marker",
    "utf16_slice_enabled",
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
