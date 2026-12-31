"""ci-other-cluster-a6: reserved-boundary approval detail must
survive its own detail judge with a numeric target summary.

The reason text named the boundary "API Key"; the labelled-secret
judge read that label plus the numeric summary (amount=10) as a
labelled credential, so create_approval_request refused its own
detail and reserved payment tools crashed instead of creating
the Hughes approval card (p1 boundary tests). The reason now
says 接口密钥; a real labelled secret in detail still refuses.
"""
from src.common.permission_value import detail_or_none
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore


def test_reserved_reason_with_numeric_summary_judges_clean():
    detail = ("保留边界（付款/购买/合同/支出/接口密钥），须 Hughes 审批"
              "；目标：amount=10; operation_type=read; to=vendor-a")
    assert detail_or_none(detail) == detail


def test_labelled_secret_detail_still_refused():
    assert detail_or_none("api_key=sk-1234567890abcdef") is None


def test_reserved_approval_request_creates_card(tmp_path):
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda _a: True)
    ev = svc.evaluate("agent-1", "external_mcp", "call_tool", "payment")
    assert ev["approval_reason"]
    req = svc.create_approval_request(
        agent_id="agent-1", title="工具 pay_invoice 待审批",
        category="external_mcp", action="call_tool",
        operation_type="payment",
        detail=ev["approval_reason"] + "；目标：amount=10",
        actor="bot:agent-1",
        args={"amount": 10})
    assert req["status"] == "pending"
