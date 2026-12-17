"""E11 §5 导出修复 3：清单按本次实际内容生成（真实服务 + 真实存储）。

- privacy.other_accounts_data 由已导出 payload 实测（记忆/目标/员工的
  owner 字段 + 知识库文档 id 的他人 owner 前缀），不再写死 False；
- not_included 与 README 同一来源渲染，含本次实际排除项；
- contents.files 记录 include_files 选择；跳过文件记原因；
- knowledge_status 保留（ok / unavailable）。
负向用例：用 mock 的 export_knowledge 模拟 scope 回退（包内含成员文档），
清单必须翻转为 True、不再宣称"不含他人数据"——证明清单是算出来的，
不是写死的。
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


def _mocked_deps(portability):
    import unittest.mock as mock

    return (
        mock.patch.object(
            portability, "collect_workspace_files",
            lambda _c: ([], {"files": 0, "bytes": 0, "skipped": [], "skipped_credentials": []}),
        ),
        mock.patch.object(portability, "collect_employees", lambda _c: []),
        mock.patch.object(portability, "collect_usage", lambda _p: {
            "principal": "root1", "calls": 0, "tokens_in": 0,
            "tokens_out": 0, "total_tokens": 0, "by_key_owner": [],
        }),
    )


def _read_archive(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {
            name: archive.read(name)
            for name in archive.namelist()
        }


def test_root_manifest_matches_actual_package(seeded):
    from src.gateway import data_portability as portability

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    patches = _mocked_deps(portability)
    with patches[0], patches[1], patches[2]:
        raw, manifest = portability.build_export_archive(
            root_ctx, knowledge_service=seeded.service
        )
    parts = _read_archive(raw)
    man = json.loads(parts["manifest.json"])
    readme = parts["README.md"].decode()
    kb = json.loads(parts["knowledge.json"])

    assert man["privacy"]["other_accounts_data"] is False
    assert man["privacy"]["sqlite_files"] is False
    assert "别人的会话、记忆、目标、员工、知识库与文件" in man["not_included"]
    assert "别人的会话、记忆、目标、员工、知识库与文件" in readme
    assert "本次导出含有他人账号数据" not in readme
    assert man["scope"]["knowledge_owners"] == ["root1"]
    assert man["scope"]["knowledge_include_unowned"] is False
    assert man["scope"]["conversations_allow_legacy"] is False
    assert man["scope"]["include_files"] is True
    assert man["contents"]["files"]["include_files"] is True
    assert man["contents"]["knowledge_status"] == "ok"
    assert [d["document_id"] for d in kb["documents"]] == ["root-doc"]
    assert b"MEMBER-PRIVATE" not in b"\n".join(parts.values())
    assert b"UNOWNED-HISTORY" not in b"\n".join(parts.values())


def test_manifest_flags_foreign_knowledge_when_scope_regresses(seeded):
    """模拟 scope 回退：export_knowledge 返回带成员前缀的文档，清单必须翻转为真。"""
    import unittest.mock as mock

    from src.gateway import data_portability as portability

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    regressed_docs = [{
        "document_id": "member1--member-doc", "title": "member doc",
        "source": "member.md", "chunks": 1, "text": "MEMBER-PRIVATE",
    }]
    patches = _mocked_deps(portability)
    with patches[0], patches[1], patches[2], mock.patch.object(
        portability, "export_knowledge",
        lambda *a, **k: (regressed_docs, {
            "documents": 1, "owners": ["root1", "member1"], "include_unowned": True,
        }),
    ):
        raw, manifest = portability.build_export_archive(root_ctx)
    parts = _read_archive(raw)
    man = json.loads(parts["manifest.json"])
    readme = parts["README.md"].decode()

    assert man["privacy"]["other_accounts_data"] is True
    assert "别人的会话、记忆、目标、员工、知识库与文件" not in man["not_included"]
    assert "别人的会话、记忆、目标、员工、知识库与文件" not in readme
    assert "本次导出含有他人账号数据" in man["not_included"][0]
    assert "本次导出含有他人账号数据" in readme
    assert man["scope"]["knowledge_owners"] == ["root1", "member1"]
    assert man["scope"]["knowledge_include_unowned"] is True


def test_manifest_flags_foreign_employee_owner(seeded):
    import unittest.mock as mock

    from src.gateway import data_portability as portability

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    patches = _mocked_deps(portability)
    with patches[0], patches[2], mock.patch.object(
        portability, "collect_employees",
        lambda _c: [{"owner_account_id": "member1", "name": "stray"}],
    ):
        _, manifest = portability.build_export_archive(
            root_ctx, knowledge_service=seeded.service
        )
    assert manifest["privacy"]["other_accounts_data"] is True


def test_include_files_false_is_recorded(seeded):
    from src.gateway import data_portability as portability

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    patches = _mocked_deps(portability)
    with patches[0], patches[1], patches[2]:
        raw, manifest = portability.build_export_archive(
            root_ctx, knowledge_service=seeded.service, include_files=False
        )
    parts = _read_archive(raw)
    man = json.loads(parts["manifest.json"])
    readme = parts["README.md"].decode()

    assert man["scope"]["include_files"] is False
    assert man["contents"]["files"]["include_files"] is False
    assert man["contents"]["files"]["files"] == 0
    assert "工作区产物（本次导出未选择包含，include_files=false）" in man["not_included"]
    assert "工作区产物（本次导出未选择包含，include_files=false）" in readme
    assert "工作区产物：0 个（files/ 目录，只含归属你的文件）（本次未选择包含）" in readme


def test_workspace_skip_reasons_are_recorded(monkeypatch, tmp_path):
    """跳过文件只列路径不列原因 → 现记 {path, reason}；他人文件路径不进清单。"""
    import unittest.mock as mock

    from src.gateway import data_portability as portability

    root = tmp_path / "ws"
    root.mkdir()
    (root / "a.md").write_bytes(b"12345")
    (root / "b.md").write_bytes(b"12345678")
    (root / "big.md").write_bytes(b"x" * 20)
    (root / ".env").write_bytes(b"SECRET=1")
    (root / "other.md").write_bytes(b"not mine")

    class _FakeManager:
        def artifact_owner_index(self):
            return {
                "a.md": {"root1"}, "b.md": {"root1"}, "big.md": {"root1"},
                ".env": {"root1"}, "other.md": {"member1"},
            }

    monkeypatch.setattr("src.ai.workspace.workspace_root", lambda: root)
    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    monkeypatch.setattr(portability, "MAX_FILE_BYTES", 10)
    monkeypatch.setattr(portability, "MAX_FILES_BYTES", 12)

    entries, manifest = portability.collect_workspace_files(
        _ctx("root1", ("root1", "member1"), True)
    )
    reasons = {r["path"]: r["reason"] for r in manifest["skipped_reasons"]}
    assert reasons["big.md"] == "oversize-single-file"
    assert reasons[".env"] == "credential-like-name"
    assert manifest["skipped_credentials"] == [".env"]
    # a.md 与 b.md 合计 13 字节超 12 上限：恰好其一因 total-cap 被跳过。
    assert sum(1 for p in ("a.md", "b.md") if reasons.get(p) == "total-cap") == 1
    assert sum(1 for p in ("a.md", "b.md") if p in [e["path"] for e in entries]) == 1
    # 他人文件 other.md：静默跳过，路径不进 skipped / skipped_reasons。
    assert "other.md" not in manifest["skipped"]
    assert "other.md" not in reasons
    # skipped 仍为纯路径列表（旧清单兼容）。
    assert all(isinstance(p, str) for p in manifest["skipped"])
