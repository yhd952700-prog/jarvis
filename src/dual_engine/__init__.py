"""JARVIS dual-engine foundation: Python supervisor + Node sidecar.

Python remains the single authority for business state; the Node
sidecar is a stateless execution runtime supervised over a signed,
schema-validated, loopback-only IPC contract (see ``protocol``).

Package-root lazy loading (PEP 562, cold-start 2026-12-29 line3):
the root used to eagerly import client/protocol/computer/supervisor,
so importing any judgement submodule (gateway startup reaches
``bool_value_judgement`` via ``src.common.bool_value``) dragged in
protocol -> jsonschema and the whole sidecar chain, cumulative
~2.75s importtime at load ~9, for machinery startup never touches.
Submodule imports now load only the submodule; root names import
their submodule on first use. Public API unchanged.
"""

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "SidecarCancelled": ".client",
    "SidecarClient": ".client",
    "SidecarTimeout": ".client",
    "SidecarUnavailable": ".client",
    "MAX_NODE_VERSION_EXCLUSIVE": ".protocol",
    "MIN_NODE_MAJOR": ".protocol",
    "MIN_NODE_VERSION": ".protocol",
    "PINNED_NODE_VERSION": ".protocol",
    "PROTOCOL_VERSION": ".protocol",
    "SIDECAR_VERSION": ".protocol",
    "ErrorCode": ".protocol",
    "SidecarError": ".protocol",
    "ComputerSidecarClient": ".computer",
    "SidecarRefused": ".computer",
    "SidecarConfig": ".supervisor",
    "SidecarSupervisor": ".supervisor",
    "SupervisorState": ".supervisor",
}


def __getattr__(name):
    module = _LAZY_EXPORTS.get(name)
    if module is None:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}")
    value = getattr(_import_module(module, __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS))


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
