"""MCP 写 claim 跨进程 CAS：两 store 实例（两连接/两锁，模拟两进程）
并发认领同一 run 只许一个赢；release 只放自己 token。"""
import threading

from src.mcp_client import approval_flow
from src.workflow.store import WorkflowStore


def _approved(tmp_path):
    db = str(tmp_path / "wf.db")
    store = WorkflowStore(db)
    rec = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner", store=store)
    approval_flow.decide_write_call(
        rec["approval_id"], approver="owner", approved=True, store=store)
    return db, store, rec


def test_claim_cas_two_instances_exactly_one_wins(tmp_path):
    db, store, rec = _approved(tmp_path)
    other = WorkflowStore(db)  # 独立连接+锁 = 另一进程的形状
    barrier = threading.Barrier(2)
    outcomes = []

    def claim(st, token):
        barrier.wait(timeout=10)
        outcomes.append(st.claim_run_variable(
            rec["run_id"], "mcp_write_claim", {"token": token},
            approval_id=rec["approval_id"]))

    threads = [threading.Thread(target=claim, args=(store, "a")),
               threading.Thread(target=claim, args=(other, "b"))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert sorted(outcomes) == ["already_claimed", "claimed"]
    # 赢家 token 落库，输家不得覆盖
    variables = WorkflowStore(db).get_run(rec["run_id"])["variables"]
    assert variables["mcp_write_claim"]["token"] in ("a", "b")


def test_execute_via_second_instance_already_executed(tmp_path):
    db, store, rec = _approved(tmp_path)
    calls = []
    out = approval_flow.execute_write_call(
        rec["approval_id"], store=WorkflowStore(db),
        executor=lambda s, t, a: calls.append(t) or "ok")
    assert out["executed"] is True
    out2 = approval_flow.execute_write_call(
        rec["approval_id"], store=WorkflowStore(db),
        executor=lambda s, t, a: calls.append(t) or "ok")
    assert out2["executed"] is False
    assert out2["reason"] == "already_executed"
    assert calls == ["write_it"]


def test_release_only_own_token(tmp_path):
    db, store, rec = _approved(tmp_path)
    assert store.claim_run_variable(
        rec["run_id"], "mcp_write_claim", {"token": "mine"},
        approval_id=rec["approval_id"]) == "claimed"
    other = WorkflowStore(db)
    # 他人 token 释放不掉我的 claim
    assert other.release_run_variable_claim(
        rec["run_id"], "mcp_write_claim", "theirs") is False
    assert WorkflowStore(db).get_run(
        rec["run_id"])["variables"]["mcp_write_claim"]["token"] == "mine"
    # 自己 token 可释放，释放后可重新认领（暂停恢复口径）
    assert other.release_run_variable_claim(
        rec["run_id"], "mcp_write_claim", "mine") is True
    assert other.claim_run_variable(
        rec["run_id"], "mcp_write_claim", {"token": "again"},
        approval_id=rec["approval_id"]) == "claimed"


def test_claim_rechecks_approval_status_in_tx(tmp_path):
    db = str(tmp_path / "wf.db")
    store = WorkflowStore(db)
    rec = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={},
        submitted_by="owner", owner_account_id="owner", store=store)
    # 未批（pending）claim 必须拒，且不落 claim
    outcome = store.claim_run_variable(
        rec["run_id"], "mcp_write_claim", {"token": "x"},
        approval_id=rec["approval_id"])
    assert outcome == "approval_pending"
    assert "mcp_write_claim" not in store.get_run(rec["run_id"])["variables"]
    # approval 与 run 不匹配拒
    assert store.claim_run_variable(
        rec["run_id"], "mcp_write_claim", {"token": "x"},
        approval_id="ap_nope") == "not_found"
