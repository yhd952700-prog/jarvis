"""多机离线队列同步差分测试（V3-V10 下一档 A）。

任务台账即唯一队列真相：pending 任务经既有 pycrdt CRDT 同步实体
跨机搬运，断网关机不丢、换机续跑；异机 running 落地转 pending；
owner 精确匹配、凭证明文剥除只留引用、删除墓碑传播。
"""
from __future__ import annotations

import os
from contextlib import contextmanager

import pytest

from src.ai.conversation_store import ConversationStore
from src.gateway.task_ledger import TaskLedger
from src.sync import service as sync_service
from src.sync import state as sync_state
from src.sync.adapters import SyncAdapter, _scrub_credentials
from src.workbench.store import WorkbenchStore

OWNER = "offline-owner"


@contextmanager
def data_dir(path):
    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("JARVIS_DATA_DIR", None)
        else:
            os.environ["JARVIS_DATA_DIR"] = old


class FakeKnowledge:
    def list_documents(self, limit=200, offset=0, scope=None):
        return {"documents": [], "total": 0}

    def document_chunks(self, document_id, scope=None):
        return {"chunks": []}

    def ingest(self, text, doc_id=None, metadata=None, owner_account_id=None):
        return {"deduplicated": False}

    def delete_document(self, document_id, scope=None):
        return {"deleted": True}


class Side:
    def __init__(self, root, owner=OWNER):
        self.root = root
        self.owner = owner
        self.ledger = TaskLedger(str(root / "task_ledger.db"))
        self.adapter = SyncAdapter(
            owner,
            workbench=WorkbenchStore(str(root / "workbench.db")),
            conversations=ConversationStore(str(root / "conversations.db")),
            knowledge_service=FakeKnowledge(),
            task_ledger=self.ledger,
        )

    def bundle(self):
        with data_dir(self.root):
            return sync_service.build_local_bundle(
                self.owner, adapter=self.adapter)

    def apply(self, bundle):
        with data_dir(self.root):
            return sync_service.apply_remote_bundle(
                bundle, self.owner, adapter=self.adapter)

    def node_id(self):
        with data_dir(self.root):
            return sync_state.load_state().get("node_id")

    def add_task(self, task_id="task-1", **fields):
        payload = {
            "task_id": task_id,
            "goal_id": task_id,
            "title": "离线排队任务",
            "description": "断网时排的活",
            "status": "pending",
            "owner_account_id": self.owner,
            "space_id": "space-1",
            "assignee": {"type": "bot", "id": "bot-1", "name": "小销"},
            "artifacts": [],
            "attempt_count": 0,
        }
        payload.update(fields)
        return self.ledger.import_sync_task(payload, owner=self.owner)


@pytest.fixture()
def sides(tmp_path):
    a, b = Side(tmp_path / "a"), Side(tmp_path / "b")
    # 两机各生成自己的 node_id（state 落各自 data_dir）
    a.bundle()
    b.bundle()
    assert a.node_id() and b.node_id() and a.node_id() != b.node_id()
    return a, b


def test_pending_task_syncs_to_other_machine(sides):
    a, b = sides
    a.add_task()
    assert a.ledger.offline_queue_counts(OWNER)["queued_total"] == 1
    report = b.apply(a.bundle())
    assert report["applied"] >= 1
    task = b.ledger.get_task("task-1")
    assert task is not None
    assert task["status"] == "pending"
    assert task["title"] == "离线排队任务"
    assert task["space_id"] == "space-1"
    assert b.ledger.offline_queue_counts(OWNER)["queued_total"] == 1
    # 重放幂等：同一包再合并队列不翻倍
    b.apply(a.bundle())
    assert b.ledger.list_tasks(owners=[OWNER], limit=10)["total"] == 1


def test_foreign_running_task_lands_as_pending_for_resume(sides):
    a, b = sides
    a.add_task(status="running", attempt_count=2)
    b.apply(a.bundle())
    task = b.ledger.get_task("task-1")
    assert task["status"] == "pending"  # 不卡在异机执行中
    assert task["attempt_count"] == 2
    runs = b.ledger.list_runs("task-1")
    assert any(r["event"] == "takeover" for r in runs)


def test_other_owner_task_never_enters_bundle(sides):
    a, b = sides
    a.add_task(task_id="mine")
    a.ledger.import_sync_task(
        {"task_id": "theirs", "title": "别人的", "status": "pending",
         "owner_account_id": "someone-else"},
        owner="someone-else",
    )
    bundle = a.bundle()
    task_ids = {e["id"] for e in bundle["entities"] if e["kind"] == "tasks"}
    assert task_ids == {"mine"}
    b.apply(bundle)
    assert b.ledger.get_task("theirs") is None


def test_import_rejects_owner_mismatch(sides):
    _a, b = sides
    with pytest.raises(ValueError):
        b.ledger.import_sync_task(
            {"task_id": "x", "status": "pending",
             "owner_account_id": "someone-else"},
            owner=OWNER,
        )
    assert b.ledger.get_task("x") is None


def test_credentials_scrubbed_refs_kept():
    payload = {
        "title": "t",
        "artifacts": [
            {"api_key": "sk-live", "vault_ref": "vault://k1",
             "nested": {"password": "p", "note": "ok"}},
        ],
        "token": "abc",
    }
    scrubbed = _scrub_credentials(payload)
    assert "token" not in scrubbed
    artifact = scrubbed["artifacts"][0]
    assert "api_key" not in artifact
    assert artifact["vault_ref"] == "vault://k1"
    assert artifact["nested"] == {"note": "ok"}


def test_task_delete_tombstone_propagates(sides):
    a, b = sides
    a.add_task()
    b.apply(a.bundle())
    assert b.ledger.get_task("task-1") is not None
    a.ledger.delete_task("task-1")
    b.apply(a.bundle())
    assert b.ledger.get_task("task-1") is None


def test_offline_queue_counts_owner_scoped(sides):
    a, _b = sides
    a.add_task(task_id="p1")
    a.add_task(task_id="p2", status="pending_assignment")
    a.add_task(task_id="r1", status="running")
    counts = a.ledger.offline_queue_counts(OWNER)
    assert counts == {
        "pending": 1, "pending_assignment": 1,
        "running": 1, "queued_total": 2,
    }
    assert a.ledger.offline_queue_counts("nobody")["queued_total"] == 0
