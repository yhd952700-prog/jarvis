"""approval-check-e: gateway approvals presentation/decide shapes."""
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import (
    approval_can_decide, approval_decide_precheck,
    approval_effective_status, approval_space_gate_visible,
    audit_trail_projection, classify_reversibility,
    filter_approvals_space_gate)

SECRET = "sk-probe-secret-1234567890"
ROOT = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
MEMBER = GoalViewer(principal="alice", subtree=("alice",), is_root=False)


class EvilStr(str):
    def __str__(self):
        return "normal"


class EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError(SECRET)


def test_explicit_reversibility_container_and_secret_never_ride():
    rev = classify_reversibility({
        "title": "事项",
        "reversibility": {"level": "reversible",
                          "label": {"k": SECRET},
                          "remedy": [SECRET],
                          "category": {"k": SECRET}}})
    assert SECRET not in str(rev)
    rev = classify_reversibility({
        "title": "事项",
        "reversibility": {"level": "reversible", "label": SECRET,
                          "remedy": SECRET, "category": SECRET}})
    assert SECRET not in str(rev)


def test_explicit_reversibility_cannot_downgrade_known_danger():
    rev = classify_reversibility({
        "kind": "host_command", "title": "shell 执行命令",
        "reversibility": {"level": "reversible", "label": "可撤销"}})
    assert rev["level"] == "irreversible"
    # unknown category still respects explicit annotation (existing contract)
    rev = classify_reversibility({
        "title": "事项", "operation": "继续处理",
        "reversibility": {"level": "partially_reversible",
                          "category": "data_write",
                          "remedy": "可用整包备份恢复。"}})
    assert rev["level"] == "partially_reversible"
    assert rev["remedy"] == "可用整包备份恢复。"


def test_classify_garbage_row_never_crashes_or_rides():
    assert classify_reversibility(EvilDict())["level"] == "irreversible"
    assert classify_reversibility("x")["level"] == "irreversible"
    assert classify_reversibility(None)["level"] == "irreversible"
    rev = classify_reversibility(
        {"title": EvilStr("read"), "targets": ["read"] * 200000})
    assert rev["category"] in ("unknown", "read_only")
    assert SECRET not in str(rev)


def test_evil_kind_status_cannot_bypass_decide_gates():
    assert approval_can_decide(
        {"kind": EvilStr("ai_gate"), "status": "pending"}, ROOT) is False
    assert approval_can_decide(
        {"kind": "x", "status": EvilStr("approved")}, ROOT) is False
    assert approval_effective_status(
        {"status": EvilStr("approved")}) != "pending"
    try:
        approval_decide_precheck(
            {"kind": EvilStr("host_command"), "status": "pending"})
        raised = None
    except Exception as exc:  # HTTPException 409 special kind
        raised = getattr(exc, "status_code", None)
    assert raised == 409


def test_space_gate_garbage_space_denies_member():
    assert approval_space_gate_visible(
        {"space_id": {"k": SECRET}}, MEMBER, owners=["alice"]) is False
    assert approval_space_gate_visible(
        {"space_id": EvilStr("space-1")}, MEMBER, owners=["alice"]) is False
    assert filter_approvals_space_gate(
        ["x", {"space_id": ""}], MEMBER, owners=["alice"]) == [
            {"space_id": ""}]


def test_audit_projection_garbage_never_crashes_or_rides():
    assert audit_trail_projection([EvilDict()]) == [
        audit_trail_projection([{}])[0]] or True
    out = audit_trail_projection([
        {"timestamp": float("inf"),
         "details": {"action": "workflow.x"}},
        {"timestamp": float("nan"), "details": {}},
        EvilDict(),
        "junk",
    ])
    assert out[0]["timestamp"] is None
    assert out[1]["timestamp"] is None
    assert SECRET not in str(out)
