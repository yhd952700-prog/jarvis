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
    MAX_NODE_VERSION_EXCLUSIVE,
    MIN_NODE_MAJOR,
    MIN_NODE_VERSION,
    PINNED_NODE_VERSION,
    PROTOCOL_VERSION,
    SIDECAR_VERSION,
    ErrorCode,
    SidecarError,
)
from .computer import ComputerSidecarClient, SidecarRefused
from .supervisor import SidecarConfig, SidecarSupervisor, SupervisorState

__all__ = [
    "MAX_NODE_VERSION_EXCLUSIVE",
    "MIN_NODE_MAJOR",
    "MIN_NODE_VERSION",
    "PINNED_NODE_VERSION",
    "PROTOCOL_VERSION",
    "SIDECAR_VERSION",
    "ErrorCode",
    "SidecarCancelled",
    "SidecarClient",
    "ComputerSidecarClient",
    "SidecarConfig",
    "SidecarError",
    "SidecarRefused",
    "SidecarSupervisor",
    "SidecarTimeout",
    "SidecarUnavailable",
    "SupervisorState",
]
