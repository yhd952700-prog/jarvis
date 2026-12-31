"""OpenClaw ports for Jarvis (F line).

Modules adapted from openclaw/openclaw (@ 66c4daa, MIT):
channel_envelope (unified channel envelope + session lock, design
port) and utf16_slice (code-level TypeScript-to-Python rewrite from
plain-text reading). No upstream code was checked out, copied
verbatim, or executed; see THIRD_PARTY_NOTICES.md and
SBOM-openclaw.json in this package. All flags default ON since
2026-12-19 core fusion (explicit 0/false/no/off rolls back);
utf16_slice is wired into channel outbound truncation and
channel_envelope into inbound dedupe (both src/ai/channels.py,
fail-open to the pre-wire behaviour on port error). balanced_json
was deleted on 2026-12-19 after its only consumer was removed;
production JSON extraction is src/ai/llm_support.parse_json_payload.
No new channel is connected by these ports.
"""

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
