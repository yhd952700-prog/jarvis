"""E11 §5 导出修复 2：导出路径排除无归属内容（真实 ConversationStore）。

会话：根导出不再带出无归属旧键会话（jarvis-{session}，无主体段）。
知识库：无归属文档不进任何账号的导出包（include_unowned=False，修复 1
的 scope 已改；此处在整包级复核）。
方法与核查探针 /tmp/e11-s5-probe.py 同款：真实 ConversationStore，种子
根/成员/旧键三段会话。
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


class _AuditRecorder:
    def __init__(self) -> None:
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture()
def seeded(monkeypatch, tmp_path):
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
    with store._lock:
        for pid, text in [
            ("jarvis-root1-own", "ROOT-OWN-TURN"),
            ("jarvis-member1-private", "MEMBER-PRIVATE-TURN"),
            ("jarvis-legacy-old", "LEGACY-UNOWNED-TURN"),
        ]:
            store._conn.execute(
                "INSERT INTO conversation_turns (principal_id, turn, role, content, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (pid, 1, "user", text, 1793000000.0),
            )
        store._conn.commit()
    # 知识库：根/成员/无归属三篇（修复 1 同款种子，整包级复核用）。
    vstore = VectorStore()
    vstore.upsert_document(
        "root1--root-doc#",
        [("root1--root-doc#0", [1.0], {
            "document_id": "root1--root-doc", "owner_account_id": "root1",
            "text": "ROOT-PRIVATE", "title": "root doc", "source": "root.md",
        })],
        "h-root", "root1--root-doc",
    )
    vstore.upsert_document(
        "member1--member-doc#",
        [("member1--member-doc#0", [1.0], {
            "document_id": "member1--member-doc", "owner_account_id": "member1",
            "text": "MEMBER-PRIVATE", "title": "member doc", "source": "member.md",
        })],
        "h-member", "member1--member-doc",
    )
    vstore.upsert_document(
        "legacy-doc#",
        [("legacy-doc#0", [1.0], {
            "document_id": "legacy-doc",
            "text": "UNOWNED-HISTORY", "title": "legacy doc", "source": "legacy.md",
        })],
        "h-legacy", "legacy-doc",
    )
    service = KnowledgeDocumentService(vector_store=vstore)
    return SimpleNamespace(store=store, recorder=recorder, service=service)


def test_root_conversation_export_excludes_legacy_sessions(seeded):
    from src.gateway.data_portability import collect_conversations

    files, manifest = collect_conversations(_ctx("root1", ("root1", "member1"), True))
    assert [f["session_id"] for f in files] == ["own"]
    # 修复 3 起 manifest 多记本次实际使用的旧键口径。
    assert manifest == {"sessions": 1, "messages": 1, "allow_legacy": False}
    texts = [f["markdown"] for f in files]
    assert any("ROOT-OWN-TURN" in t for t in texts)
    assert all("LEGACY-UNOWNED-TURN" not in t for t in texts)
    assert all("MEMBER-PRIVATE-TURN" not in t for t in texts)


def test_member_conversation_export_excludes_legacy_sessions(seeded):
    from src.gateway.data_portability import collect_conversations

    files, _ = collect_conversations(_ctx("member1", ("member1",), False))
    assert [f["session_id"] for f in files] == ["private"]


def test_root_export_archive_contains_no_unowned_content(seeded):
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
        whole = b"\n".join(archive.read(name) for name in archive.namelist())
        kb = json.loads(archive.read("knowledge.json"))
        conv_names = [n for n in archive.namelist() if n.startswith("conversations/")]
    assert b"LEGACY-UNOWNED-TURN" not in whole
    assert b"UNOWNED-HISTORY" not in whole
    assert b"MEMBER-PRIVATE-TURN" not in whole
    assert b"MEMBER-PRIVATE" not in whole
    assert [d["document_id"] for d in kb["documents"]] == ["root-doc"]
    assert len(conv_names) == 2  # conversations/<session>.md + index.json
