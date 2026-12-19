"""双引擎第五批分片A：Paperclip budget 纯核真移植 TS 唯一权威。

钉住：预算判定（校验边界/窗口/状态阈值/未定价/事件建议/
recommended_action/USD 换算）只在 TS 核心
（sidecar/src/budget-policy.ts，Paperclip MIT @76e93e69）；
Python budget_policy.py 判定删旧只留形状/适配；IPC
budget.policy 信封与 params Space 不一致拒、跨 Space policy
拒、unbound 只走 global_legacy；核心不可用 fail-closed 无
回落、绝不伪造 ok。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.dual_engine.budget import (
    GLOBAL_SPACE,
    BudgetClient,
    BudgetRefusalError,
    oneshot_client,
)
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError
from src.dual_engine.protocol import SidecarError
from src.dual_engine.supervisor import SidecarSupervisor

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

POLICY = {
    "scope_type": "agent",
    "scope_id": "agent-0001",
    "space_id": "sp1",
    "amount": "10000",
    "warn_percent": 80,
}


def test_oneshot_evaluate_and_cross_space_refused():
    client = oneshot_client()
    result = client.call("evaluate", "sp1", {
        "policy": POLICY, "observed_amount": "9000",
        "unpriced_event_count": "0", "now_ms": 1_767_225_600_000,
    })
    assert result["evaluation"]["status"] == "warning"
    assert result["evaluation"]["space_id"] == "sp1"
    with pytest.raises(BudgetRefusalError) as excinfo:
        client.call("evaluate", "sp2", {
            "policy": POLICY, "observed_amount": "1"})
    assert excinfo.value.reason == "cross_space"
    with pytest.raises(MissingSpaceError):
        client.call("evaluate", "", {
            "policy": POLICY, "observed_amount": "1"})


def test_unbound_policy_only_under_global_legacy():
    client = oneshot_client()
    unbound = dict(POLICY, space_id="")
    result = client.call("evaluate", GLOBAL_SPACE, {
        "policy": unbound, "observed_amount": "1"})
    assert result["evaluation"]["space_id"] == ""
    with pytest.raises(BudgetRefusalError) as excinfo:
        client.call("evaluate", "sp1", {
            "policy": unbound, "observed_amount": "1"})
    assert excinfo.value.reason == "cross_space"


def test_transport_failure_fail_closed_no_fabricated_verdict():
    def dead_transport(request):
        raise OSError("sidecar down")

    client = BudgetClient(dead_transport)
    with pytest.raises(SidecarUnavailableError):
        client.call("evaluate", "sp1", {
            "policy": POLICY, "observed_amount": "1"})


def test_ipc_budget_policy_envelope_mismatch_refused():
    with SidecarSupervisor() as sup:
        ok = sup.call(
            "budget.policy",
            {"space_id": "sp1", "op": "evaluate",
             "payload": {"policy": POLICY, "observed_amount": "100"}},
            space_id="sp1",
        )
        assert ok["outcome"]["evaluation"]["status"] == "ok"
        # 签名信封与 params Space 不一致拒
        with pytest.raises(SidecarError):
            sup.call(
                "budget.policy",
                {"space_id": "sp1", "op": "evaluate",
                 "payload": {"policy": POLICY, "observed_amount": "100"}},
                space_id="sp2",
            )
        # 缺信封 Space 拒
        with pytest.raises(SidecarError):
            sup.call(
                "budget.policy",
                {"space_id": "sp1", "op": "evaluate",
                 "payload": {"policy": POLICY, "observed_amount": "100"}},
            )
        # 跨 Space policy 对象拒（TS 核心层）
        with pytest.raises(SidecarError):
            sup.call(
                "budget.policy",
                {"space_id": "sp1", "op": "evaluate",
                 "payload": {
                     "policy": dict(POLICY, space_id="sp2"),
                     "observed_amount": "100"}},
                space_id="sp1",
            )


def test_python_api_soft_semantics_and_bigint_precision():
    from src.integrations.paperclip import (
        BudgetMetric,
        BudgetPolicy,
        evaluate_budget,
    )

    policy = BudgetPolicy(
        scope_type="agent", scope_id="bot-1", space_id="sp1", amount=1000)
    result = evaluate_budget(policy, 1250)
    # Hughes 软边界：超限 warning，引擎绝不 hard_stop/拦工作
    assert result.status.value == "warning"
    assert result.recommended_action == "request_approval_soft_limit"
    assert result.remaining_amount == -250

    big = BudgetPolicy(
        scope_type="agent", scope_id="bot-1", space_id="sp1",
        amount=999_999_999_999_999_999, metric=BudgetMetric.TOKENS)
    big_result = evaluate_budget(big, 999_999_999_999_999_998)
    assert big_result.remaining_amount == 1  # BigInt wire, no float loss


def test_python_judgement_deleted_no_second_copy():
    source = (
        Path(__file__).resolve().parents[1]
        / "src" / "integrations" / "paperclip" / "budget_policy.py"
    ).read_text(encoding="utf-8")
    # 判定规则不得在 Python 复活：状态/阈值/窗口/换算只在 TS 核心
    for marker in (
        "observed >= policy.amount",
        "utilization >= policy.warn_percent",
        "ROUND_HALF_UP",
        "_ROLLING_DELTAS",
        "amount must be in [0,",
    ):
        assert marker not in source, marker
    assert "sidecar/src/budget-policy.ts" in source
