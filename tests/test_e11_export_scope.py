"""E11 §5 导出修复 1：根导出知识库只含自己（真实服务 + 真实存储）。

负向用例：成员私人文档（MEMBER-PRIVATE）与无归属历史文档（UNOWNED-HISTORY）
绝不能进入根导出包。方法与核查探针 /tmp/e11-s5-probe.py 同款：真实
KnowledgeDocumentService + 真实内存 VectorStore。

三路共用同一 scope（export_knowledge / build_export_archive / 知识库端点
POST /v1/knowledge/export），三路都在此覆盖：前两路直接测，端点函数直接调
（绕过 FastAPI DI，传 AccountContext 实参）。
"""
from __future__ import annotations

import io
import json
import zipfile
from types import SimpleNamespace

import pytest

from src.ai.conversation_store import ConversationStore
from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode
from src.knowledge.documents import KnowledgeDocumentService
from src.knowledge.vector_store import VectorStore


def _ctx(principal: str, subtree, root: bool) -> AccountContext:
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=tuple(subtree), standalone=False
    )


def _seeded_service() -> KnowledgeDocumentService:
    """真实内存 VectorStore，种子根/成员/无归属三篇文档（核查探针同款）。"""
    store = VectorStore()
    store.upsert_document(
        "root1--root-doc#",
        [("root1--root-doc#0", [1.0], {
            "document_id": "root1--root-doc", "owner_account_id": "root1",
            "text": "ROOT-PRIVATE", "title": "root doc", "source": "root.md",
        })],
        "h-root", "root1--root-doc",
    )
    store.upsert_document(
        "member1--member-doc#",
        [("member1--member-doc#0", [1.0], {
            "document_id": "member1--member-doc", "owner_account_id": "member1",
            "text": "MEMBER-PRIVATE", "title": "member doc", "source": "member.md",
        })],
        "h-member", "member1--member-doc",
    )
    store.upsert_document(
        "legacy-doc#",
        [("legacy-doc#0", [1.0], {
            "document_id": "legacy-doc",
            "text": "UNOWNED-HISTORY", "title": "legacy doc", "source": "legacy.md",
        })],
        "h-legacy", "legacy-doc",
    )
    return KnowledgeDocumentService(vector_store=store)


class _AuditRecorder:
    def __init__(self) -> None:
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture()
def seeded(monkeypatch, tmp_path):
    """隔离库 + 审计桩；会话/员工/用量/文件走探针同款 mock（不在本次测试范围）。"""
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3"))
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "account_usage.sqlite3"))
    store = ConversationStore(str(tmp_path / "conversations.db"))
    monkeypatch.setattr("src.ai.conversation_store._conversation_store", store)
    monkeypatch.setattr("src.gateway.chat.get_conversation_store", lambda: store)
    monkeypatch.setattr("src.gateway.data_portability._conversation_store", lambda: store)
    recorder = _AuditRecorder()
    monkeypatch.setattr(
        "src.gateway.data_portability.get_identity_manager", lambda: recorder
    )
    return SimpleNamespace(store=store, recorder=recorder, service=_seeded_service())


def test_root_knowledge_export_contains_only_own_docs(seeded):
    from src.gateway.data_portability import export_knowledge

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    documents, manifest = export_knowledge(root_ctx, service=seeded.service)
    assert [d["document_id"] for d in documents] == ["root-doc"]
    assert manifest["documents"] == 1
    texts = [d["text"] for d in documents]
    assert any("ROOT-PRIVATE" in t for t in texts)
    assert all("MEMBER-PRIVATE" not in t for t in texts)
    assert all("UNOWNED-HISTORY" not in t for t in texts)


def test_member_knowledge_export_contains_only_own_docs(seeded):
    from src.gateway.data_portability import export_knowledge

    member_ctx = _ctx("member1", ("member1",), False)
    documents, manifest = export_knowledge(member_ctx, service=seeded.service)
    assert [d["document_id"] for d in documents] == ["member-doc"]
    assert manifest["documents"] == 1
    assert all("MEMBER-PRIVATE" in d["text"] for d in documents)


def test_root_export_archive_knowledge_matches_package(seeded):
    import unittest.mock as mock

    from src.gateway import data_portability as portability

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    with mock.patch.object(
        portability, "collect_workspace_files",
        lambda _c: ([], {"files": 0, "bytes": 0, "skipped": [], "skipped_credentials": []}),
    ), mock.patch.object(portability, "collect_employees", lambda _c: []), \
            mock.patch.object(portability, "collect_usage", lambda _p: {
                "principal": "root1", "calls": 0, "tokens_in": 0,
                "tokens_out": 0, "total_tokens": 0, "by_key_owner": [],
            }):
        raw, _ = portability.build_export_archive(root_ctx, knowledge_service=seeded.service)

    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        kb = json.loads(archive.read("knowledge.json"))
        whole = b"\n".join(archive.read(name) for name in archive.namelist())
    assert [d["document_id"] for d in kb["documents"]] == ["root-doc"]
    assert b"MEMBER-PRIVATE" not in whole
    assert b"UNOWNED-HISTORY" not in whole
    assert b"ROOT-PRIVATE" in whole


def test_knowledge_export_endpoint_root_only(seeded, monkeypatch):
    from src.gateway.data_portability import export_knowledge_endpoint

    # 端点不接受 service 入参：把默认服务钉到种子服务（调用时才 import）。
    monkeypatch.setattr(
        "src.knowledge.documents.get_knowledge_service", lambda: seeded.service
    )
    root_ctx = _ctx("root1", ("root1", "member1"), True)
    result = export_knowledge_endpoint(context=root_ctx)
    assert [d["document_id"] for d in result["documents"]] == ["root-doc"]
    assert result["count"] == 1
    assert all("MEMBER-PRIVATE" not in d["text"] for d in result["documents"])
    assert all("UNOWNED-HISTORY" not in d["text"] for d in result["documents"])


def test_standalone_keeps_legacy_docs_for_single_user(seeded):
    """单机部署无账号树、无其他账号：遗留无归属文档仍是该唯一用户的历史，照常导出。"""
    from src.gateway.data_portability import export_knowledge

    node = AccountNode(principal="solo1", parent_id=None, depth=0, root_id="solo1")
    solo_ctx = AccountContext(
        principal="solo1", node=node, subtree=("solo1",), standalone=True
    )
    documents, _ = export_knowledge(solo_ctx, service=seeded.service)
    # 种子里属 solo1 自己的文档一篇也没有；无归属历史文档照常导出（单机唯一
    # 用户的历史），root1 的文档（他人账号）仍被排除。
    assert sorted(d["document_id"] for d in documents) == ["legacy-doc"]
