"""回收站彻底删除（fe11 片A）：单条 purge + 清空 purge-all。

不可逆操作：必须显式 confirm:true；授权与恢复同门——
_trash_visible 不过（他人/跨 Space）中性 404，Space 共享区
viewer 403，旧公共区只根可删；清空只动调用者可删集合，
不可见条目不删不计数；真删写审计。
"""
from __future__ import annotations

import json
import os

import pytest
from fastapi import HTTPException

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
BOB = _ctx("bob")  # 另一棵树成员


@pytest.fixture(autouse=True)
def _ws(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "dataroot"))
    (tmp_path / "dataroot/file_trash").mkdir(parents=True)
    return tmp_path


@pytest.fixture
def audits(monkeypatch):
    seen = []
    monkeypatch.setattr(
        files_mod, "_audit_trash_purge",
        lambda ctx, action, details: seen.append((ctx.principal, action, details)))
    return seen


def _entry(ws, backup_id, *, account="alice", space_id="", area="legacy",
           path=None, stored="gone.txt", content="secret"):
    d = ws / "dataroot/file_trash" / backup_id
    d.mkdir(parents=True)
    (d / stored).write_text(content, encoding="utf-8")
    (d / "backup.json").write_text(json.dumps({
        "backup_id": backup_id, "account": account, "space_id": space_id,
        "area": area, "path": path or f"accounts/{account}/{stored}",
        "kind": "文件", "deleted_by": account, "deleted_at": 1766000000,
        "stored_name": stored}), encoding="utf-8")
    return d


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value


CONFIRM = files_mod.TrashPurgeRequest(confirm=True)
NO_CONFIRM = files_mod.TrashPurgeRequest()


def test_owner_purge_with_confirm_removes_and_audits(_ws, audits):
    d = _entry(_ws, "bk1")
    out = files_mod.purge_deleted_file("bk1", CONFIRM, context=ALICE)
    assert out == {"purged": True, "path": "accounts/alice/gone.txt",
                   "backup_id": "bk1"}
    assert not d.exists()
    assert audits == [("alice", "files.trash.purge", {
        "backup_id": "bk1", "path": "accounts/alice/gone.txt",
        "space_id": "", "area": "legacy", "account": "alice"})]


def test_purge_without_confirm_400_and_intact(_ws, audits):
    d = _entry(_ws, "bk1")
    e = _status(lambda: files_mod.purge_deleted_file(
        "bk1", NO_CONFIRM, context=ALICE))
    assert e.status_code == 400
    assert e.detail["code"] == "trash_purge_confirm_required"
    assert (d / "gone.txt").exists() and audits == []


def test_other_account_and_missing_and_traversal_404(_ws, audits):
    d = _entry(_ws, "bk1")
    # 他人猜中 backup_id：中性 404，文件原样在
    assert _status(lambda: files_mod.purge_deleted_file(
        "bk1", CONFIRM, context=BOB)).status_code == 404
    assert (d / "gone.txt").exists()
    e = _status(lambda: files_mod.purge_deleted_file(
        "nope99", CONFIRM, context=ALICE))
    assert e.status_code == 404 and e.detail["code"] == "backup_not_found"
    assert _status(lambda: files_mod.purge_deleted_file(
        "../../etc", CONFIRM, context=ROOT_A)).status_code == 404
    assert audits == []


def test_folder_entry_purged_recursively(_ws, audits):
    d = _ws / "dataroot/file_trash/bkfolder"
    (d / "sub").mkdir(parents=True)
    (d / "sub/a.txt").write_text("a", encoding="utf-8")
    (d / "backup.json").write_text(json.dumps({
        "backup_id": "bkfolder", "account": "alice", "space_id": "",
        "area": "legacy", "path": "accounts/alice/sub", "kind": "文件夹",
        "stored_name": "sub"}), encoding="utf-8")
    assert files_mod.purge_deleted_file(
        "bkfolder", CONFIRM, context=ALICE)["purged"] is True
    assert not d.exists()


def test_symlinked_backup_dir_unlinks_link_only(_ws, audits):
    outside = _ws / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep", encoding="utf-8")
    (outside / "backup.json").write_text(json.dumps({
        "backup_id": "bklink", "account": "alice", "space_id": "",
        "area": "legacy", "path": "accounts/alice/keep.txt",
        "stored_name": "keep.txt"}), encoding="utf-8")
    link = _ws / "dataroot/file_trash/bklink"
    try:
        os.symlink(outside, link)
    except OSError:
        pytest.skip("no symlink")
    assert files_mod.purge_deleted_file(
        "bklink", CONFIRM, context=ALICE)["purged"] is True
    assert not os.path.lexists(link)
    assert (outside / "keep.txt").exists()  # 绝不跟随删目标


def _space_roles(monkeypatch, roles):
    monkeypatch.setattr(
        files_mod.file_space, "context_space_role",
        lambda ctx, sid: roles.get((ctx.principal, sid)))


def test_space_shared_viewer_403_member_ok_cross_space_404(
        _ws, audits, monkeypatch):
    _space_roles(monkeypatch, {("alice", "s1"): "viewer",
                               ("bob", "s1"): "member"})
    d = _entry(_ws, "bkshared", account="bob", space_id="s1",
               area="shared", path="spaces/s1/shared/gone.txt")
    # viewer 可见但只读：403 明示，条目原样在
    assert _status(lambda: files_mod.purge_deleted_file(
        "bkshared", CONFIRM, context=ALICE)).status_code == 403
    assert (d / "gone.txt").exists()
    # 跨 Space 非成员（无角色）：中性 404
    carol = _ctx("carol")
    assert _status(lambda: files_mod.purge_deleted_file(
        "bkshared", CONFIRM, context=carol)).status_code == 404
    assert (d / "gone.txt").exists()
    # 共享区普通成员可彻底删除（与恢复同门）
    assert files_mod.purge_deleted_file(
        "bkshared", CONFIRM, context=BOB)["purged"] is True
    assert not d.exists()


def test_space_private_other_member_404(_ws, audits, monkeypatch):
    _space_roles(monkeypatch, {("alice", "s1"): "member",
                               ("bob", "s1"): "member"})
    d = _entry(_ws, "bkpriv", account="alice", space_id="s1",
               area="private", path="spaces/s1/accounts/alice/gone.txt")
    assert _status(lambda: files_mod.purge_deleted_file(
        "bkpriv", CONFIRM, context=BOB)).status_code == 404
    assert (d / "gone.txt").exists()
    assert files_mod.purge_deleted_file(
        "bkpriv", CONFIRM, context=ALICE)["purged"] is True


def test_public_entry_member_404_root_ok(_ws, audits):
    d = _entry(_ws, "bkpub", account="", area="public", path="pub.txt")
    assert _status(lambda: files_mod.purge_deleted_file(
        "bkpub", CONFIRM, context=ALICE)).status_code == 404
    assert (d / "gone.txt").exists()
    assert files_mod.purge_deleted_file(
        "bkpub", CONFIRM, context=ROOT_A)["purged"] is True
    assert not d.exists()


def test_purge_all_only_own_purgeable_set(_ws, audits, monkeypatch):
    _space_roles(monkeypatch, {("alice", "s1"): "viewer"})
    mine1 = _entry(_ws, "mine1")
    mine2 = _entry(_ws, "mine2", stored="gone2.txt")
    bobs = _entry(_ws, "bobs1", account="bob")
    shared = _entry(_ws, "shared1", account="bob", space_id="s1",
                    area="shared", path="spaces/s1/shared/gone.txt")
    # 未确认：400，什么都不删
    assert _status(lambda: files_mod.purge_all_deleted_files(
        NO_CONFIRM, context=ALICE)).status_code == 400
    assert all(d.exists() for d in (mine1, mine2, bobs, shared))
    out = files_mod.purge_all_deleted_files(CONFIRM, context=ALICE)
    assert out["purged"] == 2
    assert sorted(out["backup_ids"]) == ["mine1", "mine2"]
    assert out["skipped"] == 1 and out["failed"] == []
    assert not mine1.exists() and not mine2.exists()
    # 他人条目不删、不计数；viewer 共享区条目跳过如实报
    assert (bobs / "gone.txt").exists() and (shared / "gone.txt").exists()
    assert audits[-1][1] == "files.trash.purge_all"
    assert audits[-1][2]["purged_count"] == 2
    assert audits[-1][2]["skipped_count"] == 1


def test_audit_helper_writes_log_event(monkeypatch):
    import src.kernels.audit as audit_mod
    seen = []
    monkeypatch.setattr(
        audit_mod, "log_event",
        lambda *a, **k: seen.append((a, k)))
    files_mod._audit_trash_purge(
        ALICE, "files.trash.purge", {"backup_id": "bk1"})
    assert len(seen) == 1
    args, _ = seen[0]
    assert args[1] == "alice" and args[3] == "allow"
    assert args[4] == {"action": "files.trash.purge", "backup_id": "bk1"}
