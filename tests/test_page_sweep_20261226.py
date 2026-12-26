"""分页判定扫查：权威钳制 + SQL 负 limit 无限/巨 offset 溢出 + 负切片泄漏。"""
import math

from src.common.pagination import clamp_page, paginate


def test_clamp_page_inf_bool_huge_offset():
    assert clamp_page(math.inf, math.inf) == (50, 0)
    assert clamp_page(True, True) == (50, 0)
    assert clamp_page(10, 10**30) == (10, 1_000_000)
    assert clamp_page(-5, -1) == (1, 0)


def test_paginate_next_offset_always_progresses():
    r = paginate([], limit=10, offset=0, total=100)
    assert r["has_more"] and r["next_offset"] > 0
    r = paginate([1, 2], limit=10, offset=0, total=-5)
    assert r["total"] >= 2 and not r["has_more"]


def test_workflow_store_negative_limit_not_unlimited(tmp_path):
    from src.workflow.store import WorkflowStore
    store = WorkflowStore(str(tmp_path / "w.db"))
    for i in range(3):
        store.create_definition({"name": f"d{i}", "owner_account_id": "o1"})
    assert len(store.list_definitions(limit=-1)) == 1
    assert store.list_definitions(limit=10, offset=10**30) == []
    assert len(store.list_approvals(limit=-1)) <= 1
    assert store.list_runs(limit=10, offset=10**30) == []
    assert store.list_plans(limit=10, offset=10**30) == []


def test_routines_store_pagination_bounds(tmp_path):
    from src.tasks.routines import RoutineStore
    store = RoutineStore(str(tmp_path / "r.db"))
    assert store.list_routines(limit=-1) == []
    assert store.list_routines(limit=10, offset=10**30) == []
    assert store.list_runs("x", limit=-1) == []
    assert store.list_runs("x", limit=10, offset=10**30) == []


def test_reminders_store_negative_limit_not_unlimited(tmp_path):
    from src.tasks.reminders import ReminderStore
    store = ReminderStore(str(tmp_path / "rem.db"))
    assert store.list_deliveries("u1", limit=-1) == []
    assert store.list_missed("u1", limit=-1) == []
    assert store.list_history("u1", limit=10**30) == []
    assert store.list("u1", limit=-1) == []


def test_task_ledger_huge_offset_and_limit(tmp_path):
    from src.gateway.task_ledger import TaskLedger
    ledger = TaskLedger(str(tmp_path / "t.db"))
    page = ledger.list_tasks(limit=10**30, offset=10**30)
    assert page["items"] == [] and page["limit"] <= 500
    assert page["offset"] <= 1_000_000
    assert ledger.list_runs("x", limit=-1) == []


def test_conversation_store_huge_offset(tmp_path):
    from src.ai.conversation_store import ConversationStore
    store = ConversationStore(str(tmp_path / "c.db"))
    page = store.load_page("p1", limit=10, offset=10**30)
    assert page["history"] == [] and page["offset"] <= 1_000_000
    page = store.list_sessions_page("p1", limit=-1, offset=10**30)
    assert page["sessions"] == [] and page["offset"] <= 1_000_000


def test_negative_slice_surfaces():
    from src.knowledge.documents import KnowledgeDocumentService
    svc = KnowledgeDocumentService.__new__(KnowledgeDocumentService)
    # unassigned 走 store 替身：负 limit 不得切出尾部
    class FakeStore:

        def raw_documents(self, **kw):
            return [{"document_id": f"d{i}"} for i in range(5)]

        def get_document_chunks(self, document_id):
            return []
    svc._store = lambda: FakeStore()  # type: ignore[method-assign]
    out = svc.unassigned_documents(limit=-1, offset=-2)
    assert len(out["documents"]) <= 1 and out["offset"] == 0

    from src.security.audit_trail import InMemoryAuditStore
    trail = InMemoryAuditStore.__new__(InMemoryAuditStore)
    trail._event_list = list(range(5))
    trail._events = {}
    assert len(trail.query(limit=-1, offset=-1)) <= 1
