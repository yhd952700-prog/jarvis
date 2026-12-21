"""Dual-engine security core contract negative tests (vuln2 shard).

Decisions live in the TS core (sidecar/src/security/); Python must
fail closed with no local fallback when it is unavailable.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from src.computer.sandbox_policy import (
    SandboxPolicyError, validate_sandbox_security)
from src.dual_engine.computer import SidecarUnavailableError
from src.dual_engine.protocol import METHOD_SCHEMAS
from src.dual_engine.security import (
    SecurityClient, SecurityContractError, SecurityRefusalError,
    build_request, default_client)

ROOT = Path(__file__).resolve().parent.parent


def test_unknown_method_and_missing_space_refused():
    with pytest.raises(SecurityContractError):
        build_request("nope", "sp1", {})
    with pytest.raises(Exception):
        build_request("sandbox_validate", "", {})


def test_unavailable_core_fails_closed_no_python_fallback():
    def dead_transport(request):
        raise OSError("node missing")

    client = SecurityClient(dead_transport)
    with pytest.raises(SidecarUnavailableError):
        client.sandbox_validate("sp1", {"binds": ["/etc:/data"]})


def test_refusal_reason_preserved(tmp_path):
    client = default_client()
    with pytest.raises(SecurityRefusalError) as exc:
        client.sandbox_validate("sp1", {"binds": ["/:/data"]})
    assert exc.value.reason == "bind_blocked"
    with pytest.raises(SandboxPolicyError) as exc2:
        validate_sandbox_security({"network_mode": "privileged"}, space_id="space-test")
    assert exc2.value.reason == "network_mode_blocked"


def test_ipc_security_methods_registered_both_sides():
    assert "security.sandbox_validate" in METHOD_SCHEMAS
    assert "security.tool_policy" in METHOD_SCHEMAS
    ts = (ROOT / "sidecar/src/protocol.ts").read_text()
    server = (ROOT / "sidecar/src/server.ts").read_text()
    for method in ("security.sandbox_validate", "security.tool_policy"):
        assert method in ts and method in server
