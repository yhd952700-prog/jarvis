"""MCP request_write_call 跨进程幂等：多进程同调用同身份并发建单
只许一张待批单（两张各批一次即可把同一写操作执行两次）。
进程内线程锁护不住两网关进程，须 store 单事务查+建。"""
import multiprocessing as mp


def _request_in_process(db, barrier, queue):
    from src.mcp_client import approval_flow
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(db)
    barrier.wait(timeout=30)
    rec = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner",
        agent_id="bot-1", space_id="space-1", store=store)
    queue.put((rec["approval_id"], rec["reused"]))


def test_request_write_call_cross_process_exactly_one(tmp_path):
    db = str(tmp_path / "wf.db")
    from src.workflow.store import WorkflowStore

    WorkflowStore(db)  # 先建 schema，子进程只争建单
    # spawn 真新解释器：fork 会继承 sidecar supervisor 线程状态而假死
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(6)
    queue = ctx.Queue()
    procs = [ctx.Process(target=_request_in_process,
                         args=(db, barrier, queue)) for _ in range(6)]
    for p in procs:
        p.start()
    results = [queue.get(timeout=60) for _ in procs]
    for p in procs:
        p.join(timeout=60)
        assert p.exitcode == 0
    approval_ids = {approval_id for approval_id, _ in results}
    assert len(approval_ids) == 1, results
    assert sorted(reused for _, reused in results) == \
        [False, True, True, True, True, True]
    rows = WorkflowStore(db).list_approvals(status="pending", limit=50)
    assert len(rows) == 1


def test_request_reuse_semantics_unchanged(tmp_path):
    from src.mcp_client import approval_flow
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "wf.db"))
    rec = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner", store=store)
    dup = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner", store=store)
    assert dup["approval_id"] == rec["approval_id"] and dup["reused"] is True
    # 参数不同 = 不同调用，建新单
    other = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 2},
        submitted_by="owner", owner_account_id="owner", store=store)
    assert other["approval_id"] != rec["approval_id"]
    assert other["reused"] is False
    # 已驳终态不复用，重新发起建新单
    approval_flow.decide_write_call(
        rec["approval_id"], approver="owner", approved=False, store=store)
    fresh = approval_flow.request_write_call(
        server="s", tool="write_it", arguments={"x": 1},
        submitted_by="owner", owner_account_id="owner", store=store)
    assert fresh["approval_id"] != rec["approval_id"]
    assert fresh["reused"] is False
