"""E11 被遗忘权：按账号隔离的整账号数据删除。

这里刻意不 mock“删掉了”：会话真的写进 ConversationStore、记忆真的写进
SQLite、知识库真的走 fake 服务的增删、员工/目标真的走 AIStateManager 的
持久化文件与归档分片；删完再逐项查“不可查”，并查另一个账号的数据一行不少。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.ai.conversation_store import ConversationStore
from src.gateway.account_context import AccountContext
from src.gateway.ai_management import AIStateManager, GoalViewer
from src.kernels.identity._accounts import AccountNode


def _context(principal: str = "owner1", *, root: bool = False) -> AccountContext:
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=(principal,), standalone=False
    )


def _viewer(principal: str) -> GoalViewer:
    return GoalViewer(
        principal=principal, subtree=(principal,), is_root=False, standalone=False
    )


class _AuditRecorder:
    def __init__(self) -> None:
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


class _FakeKnowledgeService:
    """只实现擦除路径用到的两个方法，按 scope 归属过滤。"""

    def __init__(self) -> None:
        self.docs = {}

    @staticmethod
    def _owner(document_id: str) -> str:
        return str(document_id or "").split("--", 1)[0]

    def add(self, document_id: str, title: str) -> None:
        self.docs[document_id] = {"document_id": document_id, "title": title}

    def list_documents(self, limit=200, offset=0, scope=None):
        rows = [
            doc for doc in self.docs.values()
            if scope is None or scope.covers(self._owner(doc["document_id"]))
        ]
        return {"documents": rows[offset:offset + limit], "total": len(rows)}

    def delete_document(self, document_id: str, scope=None):
        owner = self._owner(document_id)
        if scope is not None and not scope.may_delete(owner):
            return {"document_id": document_id, "deleted": False, "not_found": True}
        if document_id not in self.docs:
            return {"document_id": document_id, "deleted": False, "not_found": True}
        del self.docs[document_id]
        return {"document_id": document_id, "deleted": True, "chunks_removed": 1}


@pytest.fixture()
def isolated_erasure(monkeypatch, tmp_path):
    # AIStateManager 是进程单例：每个用例先清掉，让它用本用例的 tmp 数据目录重建
    #（tests/gateway/test_employee_lifecycle.py 同款模式）。
    AIStateManager._instance = None
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3"))
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "account_usage.sqlite3"))
    store = ConversationStore(str(tmp_path / "conversations.db"))
    monkeypatch.setattr("src.ai.conversation_store._conversation_store", store)
    monkeypatch.setattr("src.gateway.chat.get_conversation_store", lambda: store)
    monkeypatch.setattr("src.gateway.data_portability._conversation_store", lambda: store)
    recorder = _AuditRecorder()
    monkeypatch.setattr(
        "src.gateway.account_erasure.get_identity_manager", lambda: recorder
    )
    monkeypatch.setattr(
        "src.gateway.data_portability.get_identity_manager", lambda: recorder
    )
    knowledge = _FakeKnowledgeService()
    monkeypatch.setattr(
        "src.knowledge.documents.get_knowledge_service", lambda: knowledge
    )
    yield SimpleNamespace(
        store=store, recorder=recorder, tmp_path=tmp_path, knowledge=knowledge
    )
    AIStateManager._instance = None


def _seed_all(isolated_erasure):
    """给 owner1 与 other 各 seed 一套数据；返回 manager（已加载目标）。"""
    store = isolated_erasure.store
    store.append_turn("jarvis-owner1-s1", 1, "我的私事", "收到", owner_principal="owner1")
    store.append_turn("jarvis-other-s1", 1, "别人的私事", "收到", owner_principal="other")
    from src.gateway.account_memory import _connect

    with _connect() as connection:
        for entry_id, owner, text in [
            ("m1", "owner1", "我偏好简洁的回答"),
            ("m2", "other", "别人的私事"),
        ]:
            connection.execute(
                "INSERT INTO account_memory_entries (id, owner, text, source, tags, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (entry_id, owner, text, "user", "[]", "2026-11-01T09:00:00"),
            )
        connection.commit()
    isolated_erasure.knowledge.add("owner1--doc-a", "我的文档")
    isolated_erasure.knowledge.add("other--doc-b", "别人的文档")
    from src.gateway.account_memory import record_decision

    record_decision("owner1", "周报", "周报用中文写，先写结论再列三件事")
    record_decision("other", "日报", "日报用英文写")
    manager = AIStateManager()
    manager.hire_employee("owner1-emp", owner_account_id="owner1")
    manager.hire_employee("other-emp", owner_account_id="other")
    goals_path = Path(manager._goals_path)
    goals_path.parent.mkdir(parents=True, exist_ok=True)
    goals = {
        "g-owner1": {
            "goal_id": "g-owner1", "state": "running",
            "natural_language": "我的目标", "owner_account_id": "owner1",
            "created_at": 1765000000, "tasks": [],
        },
        "g-other": {
            "goal_id": "g-other", "state": "running",
            "natural_language": "别人的目标", "owner_account_id": "other",
            "created_at": 1765000000, "tasks": [],
        },
    }
    goals_path.write_text(json.dumps(goals, ensure_ascii=False), encoding="utf-8")
    # 单例 __init__ 只跑一次：seed 文件写在首次构造之后，必须显式重载。
    manager._load_goals()
    full_path, index_path = (Path(p) for p in manager._goals_archive_paths())
    full_path.parent.mkdir(parents=True, exist_ok=True)
    archived = {
        "goal_id": "g-arch-owner1", "state": "completed",
        "natural_language": "我已完成的目标", "owner_account_id": "owner1",
        "created_at": 1764000000, "tasks": [],
    }
    other_archived = dict(archived, goal_id="g-arch-other",
                          natural_language="别人已完成的目标",
                          owner_account_id="other")
    full_path.write_text(
        json.dumps(archived, ensure_ascii=False) + "\n"
        + json.dumps(other_archived, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    index_path.write_text(
        json.dumps({"goal_id": "g-arch-owner1", "owner_account_id": "owner1",
                    "state": "completed", "natural_language": "我已完成的目标",
                    "created_at": 1764000000, "task_count": 0,
                    "completed_tasks": 0, "failed_tasks": 0,
                    "archived": True}, ensure_ascii=False) + "\n"
        + json.dumps({"goal_id": "g-arch-other", "owner_account_id": "other",
                    "state": "completed", "natural_language": "别人已完成的目标",
                    "created_at": 1764000000, "task_count": 0,
                    "completed_tasks": 0, "failed_tasks": 0,
                    "archived": True}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manager


def _remaining_counts():
    from src.gateway.account_memory import _query_entries
    from src.gateway.chat import list_sessions

    return {
        "sessions_owner1": list_sessions("owner1", known_principals=["owner1"], allow_legacy=False),
        "sessions_other": list_sessions("other", known_principals=["other"], allow_legacy=False),
        "memories_owner1": _query_entries(("owner1",), ""),
        "memories_other": _query_entries(("other",), ""),
    }


def test_dry_run_counts_without_deleting(isolated_erasure):
    from src.gateway.account_erasure import erase_my_data

    _seed_all(isolated_erasure)
    result = erase_my_data(_context("owner1"), dry_run=True)
    assert result["dry_run"] is True
    assert result["deleted"] == {
        "conversations": 1,
        "memories": 1,
        "decisions": 1,
        "knowledge_documents": 1,
        "employees": 1,
        "goals": 1,
        "archived_goals": 1,
    }
    remaining = _remaining_counts()
    assert remaining["sessions_owner1"] == ["s1"]
    assert len(remaining["memories_owner1"]) == 1
    assert "owner1--doc-a" in isolated_erasure.knowledge.docs


def test_erase_deletes_only_own_data(isolated_erasure):
    from src.gateway.account_erasure import erase_my_data

    _seed_all(isolated_erasure)
    result = erase_my_data(_context("owner1"), dry_run=False)
    assert result["deleted"] == {
        "conversations": 1,
        "memories": 1,
        "decisions": 1,
        "knowledge_documents": 1,
        "employees": 1,
        "goals": 1,
        "archived_goals": 1,
    }
    assert result["retained"]["usage_ledger"]
    assert result["retained"]["workspace_files"]
    remaining = _remaining_counts()
    # 删完：自己的数据不可查。
    assert remaining["sessions_owner1"] == []
    assert remaining["memories_owner1"] == []
    assert "owner1--doc-a" not in isolated_erasure.knowledge.docs
    manager = AIStateManager()
    assert manager.list_goals(_viewer("owner1")) == []
    assert manager._find_archived_goal("g-arch-owner1") is None
    assert [e["name"] for e in manager.list_all_employees(_viewer("owner1"))
            if e.get("name") != "jarvis-default"] == []
    # 别人的数据一行不少。
    assert remaining["sessions_other"] == ["s1"]
    assert len(remaining["memories_other"]) == 1
    assert "other--doc-b" in isolated_erasure.knowledge.docs
    from src.gateway.account_memory import list_decisions

    assert [d["trigger"] for d in list_decisions("other")] == ["日报"]
    assert list_decisions("owner1") == []
    other_goals = [g["goal_id"] for g in manager.list_goals(_viewer("other"))]
    assert "g-other" in other_goals and "g-arch-other" in other_goals
    assert manager._find_archived_goal("g-arch-other") is not None
    assert "other-emp" in [e["name"] for e in manager.list_all_employees(_viewer("other"))]
    # 导出也不再含自己的数据（删除后不可查的另一面）。
    from src.gateway.data_portability import build_export_archive

    _, manifest = build_export_archive(_context("owner1"))
    assert manifest["contents"]["conversations"] == {
        "sessions": 0, "messages": 0, "allow_legacy": False,
    }
    assert manifest["contents"]["memories"] == 0
    assert manifest["contents"]["goals"] == 0
    assert manifest["contents"]["employees"] == 0
    assert manifest["contents"]["knowledge"] == 0
    # 审计留痕：只记条数，不记内容。
    erase_events = [e for e in isolated_erasure.recorder.events
                    if e["action"] == "account.data.erase"]
    assert len(erase_events) == 1
    assert erase_events[0]["details"]["dry_run"] is False


def test_erase_requires_explicit_confirm(isolated_erasure):
    from src.gateway.account_erasure import DeleteMyDataRequest, delete_my_data

    _seed_all(isolated_erasure)
    with pytest.raises(Exception) as excinfo:
        delete_my_data(DeleteMyDataRequest(confirm=False), _context("owner1"))
    assert "confirm" in str(excinfo.value).lower() or "确认" in str(excinfo.value)
    remaining = _remaining_counts()
    assert remaining["sessions_owner1"] == ["s1"]
    assert len(remaining["memories_owner1"]) == 1


def test_erase_empty_account_is_ok(isolated_erasure):
    from src.gateway.account_erasure import erase_my_data

    result = erase_my_data(_context("nobody"), dry_run=False)
    assert result["deleted"] == {
        "conversations": 0,
        "memories": 0,
        "decisions": 0,
        "knowledge_documents": 0,
        "employees": 0,
        "goals": 0,
        "archived_goals": 0,
    }
