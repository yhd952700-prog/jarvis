"""TS Runtime contract negatives (core-fusion batch 4 shard D).

Contract only, not wired: ``runtime.agent`` is registered in the one
converged sidecar (one schema + one server case) and mirrored by the
Python guard in ``src/dual_engine/runtime.py`` (the existing contract
authority -- no resurrected ``src/workflow/dual_engine.py``, no second
sidecar/truth). ``agent.step`` refuses fail-closed until the vendor
trigger in ``dual_engine_registry.RUNTIME_CONTRACT`` is met; it never
fakes execution.
"""
from __future__ import annotations

import os
import shutil

import pytest

from src.common.dual_engine_registry import RUNTIME_CONTRACT
from src.dual_engine.protocol import METHOD_SCHEMAS
from src.dual_engine.runtime import (
    FORBIDDEN_DELEGATION_OPS,
    RUNTIME_CAPABILITY,
    RUNTIME_METHOD,
    RUNTIME_STATE_WRITE_OPS,
    RUNTIME_WIRED,
    RuntimeContractError,
    validate_runtime_job,
)

SPACE = "space-1"
JOB = {
    "space_id": SPACE,
    "op": "agent.step",
    "payload": {
        "bot_id": "bot-1",
        "run_id": "run-1",
        "credential_ref": "vault://bots/bot-1/model",
    },
}


def _reason(job, envelope=SPACE):
    with pytest.raises(RuntimeContractError) as caught:
        validate_runtime_job(job, envelope_space_id=envelope)
    return caught.value.reason


def test_registered_contract_only_not_wired():
    assert RUNTIME_WIRED is False
    assert RUNTIME_METHOD == RUNTIME_CONTRACT["method"] == "runtime.agent"
    assert RUNTIME_CAPABILITY == RUNTIME_CONTRACT["capability"] == "agent.step"
    assert RUNTIME_CONTRACT["wired"] is False
    vendor = RUNTIME_CONTRACT["vendor"]
    assert vendor["license"] == "MIT"
    assert vendor["zero_dependency"] is False
    assert "@openclaw/ai" in vendor["trigger"]
    # Vendor trigger not met: no bundled/registered SBOM claim is
    # hard-stuffed for code that is not in the tree.
    assert "registered_not_bundled" not in str(vendor)
    schema = METHOD_SCHEMAS["runtime.agent"]
    assert schema["params"]["required"] == ["space_id", "op", "payload"]
    assert schema["params"]["additionalProperties"] is False
    assert schema["result"]["required"] == ["outcome"]


def test_valid_contract_job_passes_guard():
    normalized = validate_runtime_job(JOB, envelope_space_id=SPACE)
    assert normalized["space_id"] == SPACE
    assert normalized["op"] == "agent.step"


def test_state_write_and_delegation_ops_forbidden():
    for op in RUNTIME_STATE_WRITE_OPS:
        assert _reason({**JOB, "op": op}) == "state_write_forbidden", op
    for op in FORBIDDEN_DELEGATION_OPS:
        assert _reason({**JOB, "op": op}) == "orchestrator_python", op


def test_plaintext_credential_rejected_nested():
    for payload in ({"api_key": "sk-plain"},
                    {"input": {"tools": [{"token": "x"}]}},
                    {"credential_ref": "sk-plain"}):
        assert _reason({**JOB, "payload": payload}) in (
            "plaintext_credential", "credential_ref_invalid")


def test_approval_bypass_rejected():
    for field in ("auto_approve", "skip_approval", "pre_approved"):
        assert _reason({**JOB, "payload": {field: True}}) == "approval_bypass"


def test_cross_space_rejected():
    assert _reason(JOB, envelope="space-2") == "space_mismatch"
    assert _reason(JOB, envelope=None) == "space_mismatch"
    no_space = {k: v for k, v in JOB.items() if k != "space_id"}
    assert _reason(no_space) == "space_missing"
    for payload in ({"space_id": "space-2"},
                    {"delegate_space_id": "space-2"},
                    {"target_space_id": "space-2"},
                    {"run": {"space_id": "space-2"}}):
        assert _reason({**JOB, "payload": payload}) == "cross_space"
    assert _reason({**JOB, "payload": {
        "bot_id": "bot-1", "run": {"bot_id": "bot-2"}}}) == "run_mismatch"


def test_sensitive_category_needs_non_bot_approval():
    base = {"bot_id": "bot-1", "category": "external_send"}
    assert _reason({**JOB, "payload": base}) == "approval_required"
    assert _reason({**JOB, "payload": {
        **base, "approval_id": "ap-1", "approver_id": "bot-1",
    }}) == "self_approve_forbidden"
    ok = {**base, "approval_id": "ap-1", "approver_id": "owner-1"}
    assert validate_runtime_job(
        {**JOB, "payload": ok}, envelope_space_id=SPACE)


def test_unknown_op_rejected():
    assert _reason({**JOB, "op": "agent.explode"}) == "op_unknown"


@pytest.mark.skipif(
    shutil.which("node") is None and not os.environ.get("JARVIS_NODE_BIN"),
    reason="node not on PATH")
def test_agent_step_unwired_real_subprocess_refuses():
    """Real sidecar: runtime.agent registered, agent.step fail-closed."""
    from src.dual_engine.protocol import SidecarError
    from src.dual_engine.supervisor import SidecarConfig, SidecarSupervisor

    config = SidecarConfig(
        node_executable=os.environ.get("JARVIS_NODE_BIN") or None,
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0)
    supervisor = SidecarSupervisor(config)
    supervisor.start()
    try:
        handshake = supervisor.handshake()
        assert "runtime.agent" in handshake["methods"]
        # 方法集与协议权威全集一致(曾写死30,双引擎批次增长后
        # 实物124/125;全集相等比计数更强且不随批次过期)。
        assert set(handshake["methods"]) == set(METHOD_SCHEMAS)
        with pytest.raises(SidecarError, match="runtime_not_wired"):
            supervisor.call("runtime.agent", JOB, space_id=SPACE)
        # Cross-Space envelope refused before dispatch.
        with pytest.raises(SidecarError, match="space mismatch"):
            supervisor.call("runtime.agent", JOB, space_id="space-2")
        # State-write op refused by name, never executed.
        with pytest.raises(SidecarError, match="state_write_forbidden"):
            supervisor.call(
                "runtime.agent", {**JOB, "op": "task.update"},
                space_id=SPACE)
    finally:
        supervisor.stop()



def test_encoding_variants_and_missing_bot_identity_refused():
    # Slice C: spelling variants must not slip the mirror guard,
    # and a sensitive category without a bot identity cannot
    # prove the approver is not the bot itself.
    for payload, reason in (
        ({"api-key": "sk-x"}, "plaintext_credential"),
        ({"skipApproval": True}, "approval_bypass"),
        ({"args": {"spaceId": "space-2"}}, "cross_space"),
        ({"args": {"credentialRef": "sk-plain"}},
         "credential_ref_invalid"),
        ({"category": " payment ", "bot_id": "bot-1"},
         "approval_required"),
        ({"category": "external-send", "bot_id": "bot-1"},
         "approval_required"),
        ({"category": "payment", "approval_id": "ap-1",
          "approver_id": "bot-1"}, "self_approve_forbidden"),
        ({"category": "payment", "bot_id": "bot-1",
          "approval_id": "  ", "approver_id": "owner"},
         "approval_required"),
        ({"category": "payment", "bot_id": "bot-1",
          "approval_id": "ap-1", "approver_id": " bot-1 "},
         "self_approve_forbidden"),
    ):
        assert _reason({**JOB, "payload": payload}) == reason, payload
    deep = cur = {}
    for _ in range(5000):
        cur["a"] = {}
        cur = cur["a"]
    assert _reason({**JOB, "payload": {"x": deep}}) == "payload_too_large"
