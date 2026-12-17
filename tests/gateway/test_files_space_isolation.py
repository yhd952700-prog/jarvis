"""文件/知识库/员工工作目录 Space 隔离负向测试（sup-filespace）。

跨 Space（账号树外）与路径穿越一律拒绝：搜索不泄、列表不枚举、
回收站/.data 不绕过、写不进他人私有空间、分类不可见不可挂。
"""
from __future__ import annotations

import asyncio
import io
import json
import os

import pytest
from fastapi import HTTPException, UploadFile

from src.gateway import files as files_mod
from src.gateway.account_context import AccountContext
from src.kernels.identity import _accounts


def _ctx(principal, *, root=False, subtree=None):
    node = _accounts.AccountNode(
        principal=principal,
        parent_id=None if root else "root-a",
        depth=0 if root else 1,
        root_id=principal if root else "root-a",
    )
    return AccountContext(
        principal=principal, node=node,
        subtree=tuple(subtree or (principal,)),
    )


ROOT_A = _ctx("root-a", root=True, subtree=("root-a", "alice"))
ALICE = _ctx("alice")
BOB = _ctx("bob")  # 另一棵树成员（子树只有自己）


@pytest.fixture(autouse=True)
def _ws(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "dataroot"))
    def w(rel, text="x"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p
    w("accounts/alice/needle-alice.txt", "needle alice-private")
    w("accounts/mallory/needle-mallory.txt", "needle mallory-secret")
    w("public-needle.txt", "needle public")
    w(".data/file_trash/abc123/backup.json", '{"path": "needle-trash"}')
    w(".data/file_trash/abc123/needle-trash.txt", "needle trash-content")
    w("vault.db", "needle-db")
    return tmp_path


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


# ── 搜索 / 列举 ──────────────────────────────────────────────
def test_root_search_does_not_leak_outside_subtree_or_trash():
    body = files_mod.search_files(q="needle", limit=50, account=None, context=ROOT_A)
    paths = [e["rel_path"] for e in body["entries"]]
    assert any("alice" in p for p in paths)
    assert not any("mallory" in p for p in paths)
    assert not any(".data" in p or "trash" in p for p in paths)
    assert not any(p.endswith(".db") for p in paths)


def test_member_search_only_own_space():
    body = files_mod.search_files(q="needle", limit=50, account=None, context=ALICE)
    assert body["entries"]
    assert all("alice" in e["rel_path"] for e in body["entries"])


def test_root_list_accounts_only_subtree_and_no_data_dir():
    names = {e["name"] for e in
             files_mod.list_files(path="accounts", account=None, context=ROOT_A)["entries"]}
    assert names == {"alice"}
    root_names = {e["name"] for e in
                  files_mod.list_files(path="", account=None, context=ROOT_A)["entries"]}
    assert ".data" not in root_names


def test_read_data_dir_and_db_denied():
    assert _status(lambda: files_mod.read_file(
        path=".data/file_trash/abc123/backup.json", account=None, context=ROOT_A)) == 404
    assert _status(lambda: files_mod.read_file(
        path="vault.db", account=None, context=ROOT_A)) == 404
    assert _status(lambda: files_mod.download_file(
        path="vault.db", account=None, context=ROOT_A)) == 404


def test_symlink_in_public_to_outside_account_denied(_ws):
    try:
        os.symlink(_ws / "accounts/mallory/needle-mallory.txt", _ws / "link.txt")
    except OSError:
        pytest.skip("no symlink")
    assert _status(lambda: files_mod.read_file(
        path="link.txt", account=None, context=ROOT_A)) == 404
    body = files_mod.search_files(q="mallory-secret", limit=50, account=None, context=ROOT_A)
    assert body["entries"] == []


def test_cross_account_guess_and_traversal_denied():
    assert _status(lambda: files_mod.read_file(
        path="accounts/mallory/needle-mallory.txt", account=None, context=ALICE)) == 404
    assert _status(lambda: files_mod.list_files(
        path="", account="mallory", context=ALICE)) == 404
    assert _status(lambda: files_mod.read_file(
        path="../accounts/mallory/needle-mallory.txt", account=None, context=ALICE)) == 404
    assert _status(lambda: files_mod.read_file(
        path="accounts/mallory/needle-mallory.txt", account=None, context=ROOT_A)) == 404


# ── 写边界 ───────────────────────────────────────────────────
def test_root_write_into_member_space_via_public_path_denied():
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path="accounts/alice/newdir"), context=ROOT_A)) == 403
    assert _status(lambda: files_mod.rename_file(
        files_mod.RenameFileRequest(path="accounts/alice", new_name="alice2"),
        context=ROOT_A)) == 403
    assert _status(lambda: files_mod.request_delete_file(
        path="accounts/alice/needle-alice.txt", account=None, context=ROOT_A)) == 403


def test_upload_backslash_name_and_db_rejected(_ws):
    up = UploadFile(filename="..\\..\\evil.txt", file=io.BytesIO(b"hi"))
    resp = asyncio.run(files_mod.upload_file(
        file=up, path="", account=None, context=ALICE))
    # 幂等包装后端点返回 JSONResponse（HTTP 契约不变），直调需解 body
    body = json.loads(resp.body) if hasattr(resp, "body") else resp
    assert body["path"] == "accounts/alice/evil.txt"
    assert (_ws / "accounts/alice/evil.txt").exists()
    up2 = UploadFile(filename="x.db", file=io.BytesIO(b"hi"))
    assert _status(lambda: asyncio.run(files_mod.upload_file(
        file=up2, path="", account=None, context=ALICE))) == 415


# ── 回收站 ───────────────────────────────────────────────────
def test_trash_backup_id_traversal_and_public_restore_denied(_ws, monkeypatch):
    assert files_mod._read_trash_record("../../etc") is None
    assert _status(lambda: files_mod.restore_deleted_file(
        "../../etc", context=ROOT_A)) == 404
    # 公共区备份（account=""）：成员猜中 backup_id 也不得恢复
    import json
    trash = _ws / "dataroot/file_trash/pub1"
    trash.mkdir(parents=True)
    (trash / "pub.txt").write_text("pub", encoding="utf-8")
    (trash / "backup.json").write_text(json.dumps({
        "backup_id": "pub1", "account": "", "path": "pub.txt",
        "stored_name": "pub.txt"}), encoding="utf-8")
    assert _status(lambda: files_mod.restore_deleted_file(
        "pub1", context=ALICE)) == 404
    assert (trash / "pub.txt").exists()


# ── 员工 file_write ──────────────────────────────────────────
def test_file_write_owner_cannot_write_other_account(_ws):
    from src.ai.tools_local import _make_file_write
    fw = _make_file_write(str(_ws))
    r = fw(path="accounts/mallory/pwn.txt", content="x", owner_account_id="alice")
    assert r["success"] is False
    assert not (_ws / "accounts/mallory/pwn.txt").exists()
    r = fw(path="accounts/alice/ok.txt", content="x", owner_account_id="alice")
    assert r["success"] is True
    assert (_ws / "accounts/alice/ok.txt").exists()
    assert not (_ws / "accounts/alice/accounts").exists()


# ── 企业知识库分类 ───────────────────────────────────────────
@pytest.fixture
def _kb(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "mem.sqlite3"))
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "files"))


def test_enterprise_categories_filtered_and_not_mountable(_kb):
    from src.ai.knowledge import service
    from src.ai.knowledge.service import KnowledgeError, Viewer
    alice = Viewer("alice", ("alice",), False, space_id="space-a")
    bob = Viewer("bob", ("bob",), False, space_id="space-b")
    cat = service.create_category(alice, name="甲公司私密分类", visibility="private")
    tree_bob = service.list_categories(bob)
    flat = str(tree_bob)
    assert "甲公司私密分类" not in flat
    assert cat["id"] not in flat
    # 猜 id 挂载入库 / 建子分类：与不存在同形 404
    with pytest.raises(KnowledgeError) as e:
        service.ingest_text(bob, text="正文内容足够长用于入库测试。",
                            title="t", doc_key="k1", category_id=cat["id"])
    assert e.value.status == 404
    with pytest.raises(KnowledgeError) as e:
        service.create_category(bob, name="子分类", parent_id=cat["id"])
    assert e.value.status == 404
    # 本人可见
    assert "甲公司私密分类" in str(service.list_categories(alice))


def test_enterprise_original_file_path_containment(_kb, tmp_path):
    from src.ai.knowledge import service
    from src.ai.knowledge.service import KnowledgeError, Viewer
    from src.ai.knowledge.store import open_knowledge
    alice = Viewer("alice", ("alice",), False)
    src = tmp_path / "doc.txt"
    src.write_text("企业文档正文，足够长。", encoding="utf-8")
    doc = service.ingest_file(alice, source=src, filename="doc.txt",
                              title="doc", doc_key="doc1")
    outside = tmp_path / "outside-secret.txt"
    outside.write_text("secret", encoding="utf-8")
    with open_knowledge() as conn:
        conn.execute("UPDATE kb_document_versions SET file_path=? WHERE document_id=?",
                     (str(outside), doc["id"]))
        conn.commit()
    with pytest.raises(KnowledgeError) as e:
        service.document_file_info(alice, doc["id"])
    assert e.value.status == 404
