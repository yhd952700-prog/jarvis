"""JARVIS dual-engine foundation: Python supervisor + Node sidecar.

Python remains the single authority for business state; the Node
sidecar is a stateless execution runtime supervised over a signed,
schema-validated, loopback-only IPC contract (see ``protocol``).
"""

from .client import (
    SidecarCancelled,
    SidecarClient,
    SidecarTimeout,
    SidecarUnavailable,
)
from .protocol import (
    MIN_NODE_MAJOR,
    PROTOCOL_VERSION,
    SIDECAR_VERSION,
    ErrorCode,
    SidecarError,
)
from .supervisor import SidecarConfig, SidecarSupervisor, SupervisorState

__all__ = [
    "MIN_NODE_MAJOR",
    "PROTOCOL_VERSION",
    "SIDECAR_VERSION",
    "ErrorCode",
    "SidecarCancelled",
    "SidecarClient",
    "SidecarConfig",
    "SidecarError",
    "SidecarSupervisor",
    "SidecarTimeout",
    "SidecarUnavailable",
    "SupervisorState",
]
