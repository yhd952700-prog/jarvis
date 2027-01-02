"""文件 Space 迁移负向测试：一 Space 一文件区。

跨 Space 猜 ID（读/下载/列举/搜索/上传/建目录/改名/删除/trash
restore/聊天附件/file_write）全拒；同 Space 他人私有拒；viewer
共享只读；旧 accounts/<owner> 迁移后可读、旧路径保留、重启保留、
回滚可逆。服务端 membership 推导，不靠客户端自报 space_id。
"""
from __future__ import annotations

import asyncio
import io
import json
import os

import pytest
from fastapi import HTTPException, UploadFile

from src.company_space import _reset_company_space_store
from src.gateway import file_space, files as files_mod
from src.gateway.account_context import AccountContext
from src.kernels.identity import _accounts


def _ctx(principal, *, root=False, subtree=None, root_id=None):
    node = _accounts.AccountNode(
        principal=principal,
        parent_id=None if root else (root_id or "root-a"),
        depth=0 if root else 1,
        root_id=principal if root else (root_id or "root-a"),
    )
    return AccountContext(
        principal=principal, node=node,
        subtree=tuple(subtree or (principal,)))


ROOT_A = _ctx("root-a", root=True, subtree=("root-a", "alice", "carol", "dave"))
ROOT_B = _ctx("root-b", root=True, subtree=("root-b", "bob"))
ALICE = _ctx("alice")
CAROL = _ctx("carol")   # SA viewer
DAVE = _ctx("dave")     # SA member
BOB = _ctx("bob", root_id="root-b")  # SB member


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "dataroot"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "wf.db"))
    _reset_company_space_store()
    from src.workflow.store import reset_workflow_stores
    reset_workflow_stores()
    from src.company_space import get_company_space_store
    store = get_company_space_store()
    comp_a = store.create_company("甲公司", "root-a")
    comp_b = store.create_company("乙公司", "root-b")
    sa, sb = comp_a["space_id"], comp_b["space_id"]
    store.add_member(sa, "alice", "member")
    store.add_member(sa, "carol", "viewer")
    store.add_member(sa, "dave", "member")
    store.add_member(sb, "bob", "member")
    store.bind_bot("bot-a", comp_a["company_id"])

    def w(rel, text="x"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    w(f"spaces/{sa}/shared/team-needle.txt", "needle team-a")
    w(f"spaces/{sb}/shared/secret-needle.txt", "needle secret-b")
    w(f"spaces/{sa}/accounts/alice/priv-needle.txt", "needle alice-priv")
    w(f"spaces/{sb}/accounts/bob/priv-needle.txt", "needle bob-priv")
    w("accounts/alice/legacy-needle.txt", "needle alice-legacy")
    w("accounts/bob/legacy-needle.txt", "needle bob-legacy")
    w("public-needle.txt", "needle public")
    yield {"ws": tmp_path, "store": store, "sa": sa, "sb": sb,
           "comp_a": comp_a, "comp_b": comp_b}
    _reset_company_space_store()
    reset_workflow_stores()


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


# ── 正向：成员共享/私有、发现入口 ────────────────────────────
def test_member_shared_private_and_discovery(env):
    sa = env["sa"]
    body = files_mod.read_file(
        path=f"spaces/{sa}/shared/team-needle.txt", account=None, context=ALICE)
    assert "team-a" in body["content"]
    assert body["scope"]["space_id"] == sa
    assert body["scope"]["spaces"][0]["shared_path"] == f"spaces/{sa}/shared"
    body = files_mod.read_file(
        path=f"spaces/{sa}/accounts/alice/priv-needle.txt",
        account=None, context=ALICE)
    assert "alice-priv" in body["content"]
    names = {e["name"] for e in files_mod.list_files(
        path="spaces", account=None, context=ALICE)["entries"]}
    assert names == {sa}
    names = {e["name"] for e in files_mod.list_files(
        path=f"spaces/{sa}", account=None, context=ALICE)["entries"]}
    assert names == {"shared", "accounts"}
    # accounts_root 只见本人，不枚举同 Space 他人私有区
    names = {e["name"] for e in files_mod.list_files(
        path=f"spaces/{sa}/accounts", account=None, context=ALICE)["entries"]}
    assert names == {"alice"}


def test_member_upload_shared_and_private(env):
    sa, ws = env["sa"], env["ws"]
    up = UploadFile(filename="up.txt", file=io.BytesIO(b"hi"))
    resp = asyncio.run(files_mod.upload_file(
        file=up, path=f"spaces/{sa}/shared", account=None, context=ALICE))
    body = json.loads(resp.body) if hasattr(resp, "body") else resp
    assert body["path"] == f"spaces/{sa}/shared/up.txt"
    assert (ws / f"spaces/{sa}/shared/up.txt").exists()
    up = UploadFile(filename="mine.txt", file=io.BytesIO(b"hi"))
    resp = asyncio.run(files_mod.upload_file(
        file=up, path=f"spaces/{sa}/accounts/alice",
        account=None, context=ALICE))
    body = json.loads(resp.body) if hasattr(resp, "body") else resp
    assert (ws / f"spaces/{sa}/accounts/alice/mine.txt").exists()


# ── 负向：跨 Space 猜 ID 全路径拒 ────────────────────────────
def test_cross_space_guess_all_paths_denied(env):
    sa, sb = env["sa"], env["sb"]
    # bob 猜 SA；alice 猜 SB
    for ctx, sid, shared in ((BOB, sa, "team-needle.txt"),
                             (ALICE, sb, "secret-needle.txt")):
        assert _status(lambda: files_mod.read_file(
            path=f"spaces/{sid}/shared/{shared}",
            account=None, context=ctx)) == 404
        assert _status(lambda: files_mod.download_file(
            path=f"spaces/{sid}/shared/{shared}",
            account=None, context=ctx)) == 404
        assert _status(lambda: files_mod.list_files(
            path=f"spaces/{sid}/shared", account=None, context=ctx)) == 404
        assert _status(lambda: files_mod.list_files(
            path=f"spaces/{sid}", account=None, context=ctx)) == 404
        assert _status(lambda: files_mod.make_directory(
            files_mod.MkdirRequest(path=f"spaces/{sid}/shared/evil"),
            context=ctx)) == 404
        assert _status(lambda: files_mod.rename_file(
            files_mod.RenameFileRequest(
                path=f"spaces/{sid}/shared/{shared}", new_name="evil.txt"),
            context=ctx)) == 404
        assert _status(lambda: files_mod.request_delete_file(
            path=f"spaces/{sid}/shared/{shared}",
            account=None, context=ctx)) == 404
        up = UploadFile(filename="evil.txt", file=io.BytesIO(b"x"))
        assert _status(lambda: asyncio.run(files_mod.upload_file(
            file=up, path=f"spaces/{sid}/shared",
            account=None, context=ctx))) == 404
        assert _status(lambda: files_mod.search_files(
            q="needle", limit=50, account=None, space_id=sid,
            context=ctx)) == 404
    # 另一棵树的根猜 SA 同样拒（root 等效只认自己子树）
    assert _status(lambda: files_mod.read_file(
        path=f"spaces/{sa}/shared/team-needle.txt",
        account=None, context=ROOT_B)) == 404


def test_cross_space_search_no_leak(env):
    body = files_mod.search_files(
        q="needle", limit=50, account=None, context=BOB)
    paths = [e["rel_path"] for e in body["entries"]]
    assert any(env["sb"] in p for p in paths)
    assert not any(env["sa"] in p for p in paths)
    assert not any("team-a" in (e.get("snippet") or "")
                   for e in body["entries"])
    # 根全盘 walk：只见自己 Space，不见乙公司共享/私有
    body = files_mod.search_files(
        q="needle", limit=50, account=None, context=ROOT_A)
    paths = [e["rel_path"] for e in body["entries"]]
    assert any(env["sa"] in p for p in paths)
    assert not any(env["sb"] in p for p in paths)
    assert not any("secret-b" in (e.get("snippet") or "")
                   for e in body["entries"])


def test_symlink_in_shared_to_other_space_denied(env):
    sa, sb, ws = env["sa"], env["sb"], env["ws"]
    try:
        os.symlink(ws / f"spaces/{sb}/shared/secret-needle.txt",
                   ws / f"spaces/{sa}/shared/link-needle.txt")
    except OSError:
        pytest.skip("no symlink")
    assert _status(lambda: files_mod.read_file(
        path=f"spaces/{sa}/shared/link-needle.txt",
        account=None, context=ALICE)) == 404
    body = files_mod.search_files(
        q="secret-b", limit=50, account=None, context=ALICE)
    assert body["entries"] == []


def test_same_space_other_private_denied_and_viewer_readonly(env):
    sa = env["sa"]
    # 同 Space 成员也读不了他人私有区（私有 vs 共享分明）
    assert _status(lambda: files_mod.read_file(
        path=f"spaces/{sa}/accounts/alice/priv-needle.txt",
        account=None, context=DAVE)) == 404
    assert _status(lambda: files_mod.list_files(
        path=f"spaces/{sa}/accounts/alice",
        account=None, context=DAVE)) == 404
    # viewer 共享可读不可写
    assert files_mod.read_file(
        path=f"spaces/{sa}/shared/team-needle.txt",
        account=None, context=CAROL)["content"]
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path=f"spaces/{sa}/shared/nope"),
        context=CAROL)) == 403
    assert _status(lambda: files_mod.request_delete_file(
        path=f"spaces/{sa}/shared/team-needle.txt",
        account=None, context=CAROL)) == 403
    up = UploadFile(filename="nope.txt", file=io.BytesIO(b"x"))
    assert _status(lambda: asyncio.run(files_mod.upload_file(
        file=up, path=f"spaces/{sa}/shared",
        account=None, context=CAROL))) == 403


def test_root_admin_reads_subtree_private_but_not_write(env):
    sa = env["sa"]
    body = files_mod.read_file(
        path=f"spaces/{sa}/accounts/alice/priv-needle.txt",
        account=None, context=ROOT_A)
    assert "alice-priv" in body["content"]
    assert _status(lambda: files_mod.rename_file(
        files_mod.RenameFileRequest(
            path=f"spaces/{sa}/accounts/alice/priv-needle.txt",
            new_name="x.txt"), context=ROOT_A)) == 403


# ── trash：跨 Space 不可见/不可恢复，成员可恢复 ──────────────
def test_trash_space_isolation_and_restore(env):
    sa, ws = env["sa"], env["ws"]
    trash = ws / "dataroot/file_trash/sp1"
    trash.mkdir(parents=True)
    (trash / "team-needle.txt").write_text("needle team-a", encoding="utf-8")
    (trash / "backup.json").write_text(json.dumps({
        "backup_id": "sp1", "account": "", "space_id": sa,
        "area": "shared", "path": f"spaces/{sa}/shared/team-needle.txt",
        "stored_name": "team-needle.txt"}), encoding="utf-8")
    assert files_mod.list_trash(context=BOB)["count"] == 0
    assert files_mod.list_trash(context=ALICE)["count"] == 1
    assert _status(lambda: files_mod.restore_deleted_file(
        "sp1", context=BOB)) == 404
    assert _status(lambda: files_mod.restore_deleted_file(
        "sp1", context=CAROL)) == 403  # viewer 只读
    # 目标已存在先移走，再由成员恢复
    (ws / f"spaces/{sa}/shared/team-needle.txt").unlink()
    out = files_mod.restore_deleted_file("sp1", context=ALICE)
    assert out["restored"] is True
    assert (ws / f"spaces/{sa}/shared/team-needle.txt").exists()


def test_shared_delete_approval_flow(env):
    sa, ws = env["sa"], env["ws"]
    target = ws / f"spaces/{sa}/shared/del-me.txt"
    target.write_text("bye", encoding="utf-8")
    created = files_mod.request_delete_file(
        path=f"spaces/{sa}/shared/del-me.txt", account=None, context=ALICE)
    assert created["approver"] == "root-a"  # Space owner 批
    from src.workflow.store import get_workflow_store
    get_workflow_store().decide_approval(
        created["approval_id"], decision="approved", decided_by="root-a")
    # 跨 Space 猜 approval_id 执行拒
    assert _status(lambda: files_mod.execute_delete_file(
        created["approval_id"], context=BOB)) == 404
    out = files_mod.execute_delete_file(created["approval_id"], context=ALICE)
    assert out["deleted"] is True and not target.exists()
    record = files_mod._read_trash_record(out["backup_id"])
    assert record["space_id"] == sa and record["area"] == "shared"
    # 幂等回执跨 Space 不泄 path/backup_id
    assert _status(lambda: files_mod.execute_delete_file(
        created["approval_id"], context=BOB)) == 404


# ── 迁移：复制不删、迁移后可读、重启保留、回滚 ───────────────
def test_migration_copy_map_restart_and_rollback(env):
    sa, sb, ws, store = env["sa"], env["sb"], env["ws"], env["store"]
    # dry-run 不落盘不写映射
    report = file_space.migrate_legacy_accounts(
        str(ws), store=store, dry_run=True)
    assert report["dry_run"] is True
    assert store.get_file_space_map("alice", sa) is None
    # 多 Space 时公共区不猜归属
    assert report["public"]["skipped"] is True

    report = file_space.migrate_legacy_accounts(str(ws), store=store)
    migrated = {m["owner"]: m for m in report["migrated"]}
    assert migrated["alice"]["space_id"] == sa
    assert migrated["bob"]["space_id"] == sb
    # 旧路径保留，新区可读（经文件面 Space 路径）
    assert (ws / "accounts/alice/legacy-needle.txt").exists()
    body = files_mod.read_file(
        path=f"spaces/{sa}/accounts/alice/legacy-needle.txt",
        account=None, context=ALICE)
    assert "alice-legacy" in body["content"]
    # 幂等重跑不覆盖：改新区文件后重跑内容不变
    new_file = ws / f"spaces/{sa}/accounts/alice/legacy-needle.txt"
    new_file.write_text("edited in space", encoding="utf-8")
    file_space.migrate_legacy_accounts(str(ws), store=store)
    assert new_file.read_text(encoding="utf-8") == "edited in space"

    # 重启保留：重置单例后映射与文件仍在
    _reset_company_space_store()
    from src.company_space import get_company_space_store
    store2 = get_company_space_store()
    assert store2.get_file_space_map("alice", sa) is not None
    body = files_mod.read_file(
        path=f"spaces/{sa}/accounts/alice/legacy-needle.txt",
        account=None, context=ALICE)
    assert "edited in space" in body["content"]

    # 回滚：新区新文件回拷旧区，映射删除，新区文件保留
    (ws / f"spaces/{sa}/accounts/alice/after.txt").write_text(
        "after", encoding="utf-8")
    out = file_space.rollback_file_space(str(ws), "alice", sa, store=store2)
    assert out["rolled_back"] is True
    assert (ws / "accounts/alice/after.txt").exists()
    assert (ws / f"spaces/{sa}/accounts/alice/after.txt").exists()
    assert store2.get_file_space_map("alice", sa) is None


def test_generated_space_id_path_not_pii_refused():
    # ci53218272052 shard10: sp-<hex16> + following segments
    # folded to spaces randomly read as a mod-97-valid IBAN,
    # so put_file_space_map refused the migration new_rel.
    from src.common.space_value import rel_path_or_none
    path = "spaces/sp-eb841c5d9071d392/accounts/alice"
    assert rel_path_or_none(path) == path
    assert rel_path_or_none(
        "spaces/sp-eb841c5d9071d392/shared") is not None
    # Leet glued-label shadow suffixes (_tel/_dob) likewise.
    for sid in ("sp-abfa4f7e1596a3ea", "sp-79158dcd8d0b8d1c"):
        path = f"spaces/{sid}/accounts/alice"
        assert rel_path_or_none(path) == path
    # Labelled PII filenames still refuse.
    assert rel_path_or_none(
        "银行卡号-6222021234567890123.txt") is None


def test_migration_public_single_space(env):
    # 删乙公司后全库恰一 Space，公共区复制进 shared，旧文件保留
    store, sa, ws = env["store"], env["sa"], env["ws"]
    assert store.delete_company(env["comp_b"]["company_id"], ["root-b"])
    report = file_space.migrate_legacy_accounts(str(ws), store=store)
    assert report["public"]["skipped"] is False
    assert (ws / f"spaces/{sa}/shared/public-needle.txt").exists()
    assert (ws / "public-needle.txt").exists()
    body = files_mod.read_file(
        path=f"spaces/{sa}/shared/public-needle.txt",
        account=None, context=ALICE)
    assert "public" in body["content"]


def test_legacy_path_cross_space_guard(env):
    # bob 旧区已属 SB：alice 猜旧路径拒；本人可读
    assert _status(lambda: files_mod.read_file(
        path="accounts/bob/legacy-needle.txt",
        account="bob", context=ALICE)) == 404
    assert files_mod.read_file(
        path="accounts/bob/legacy-needle.txt",
        account=None, context=BOB)["content"]


# ── 聊天附件 / 员工 file_write ───────────────────────────────
def test_chat_attachments_space_rules(env, monkeypatch):
    sa, sb = env["sa"], env["sb"]
    from types import SimpleNamespace

    from src.gateway import chat as chat_mod
    monkeypatch.setattr(chat_mod, "_root_principal", lambda: "root-a")

    def req(path):
        return SimpleNamespace(
            attachments=[SimpleNamespace(path=path, name="", size=0)])

    ok = chat_mod._validated_attachments(
        req(f"spaces/{sa}/shared/team-needle.txt"), "alice")
    assert ok and ok[0]["size"] > 0
    ok = chat_mod._validated_attachments(
        req(f"spaces/{sa}/accounts/alice/priv-needle.txt"), "alice")
    assert ok
    for principal, path in (
            ("bob", f"spaces/{sa}/shared/team-needle.txt"),
            ("alice", f"spaces/{sb}/shared/secret-needle.txt"),
            ("dave", f"spaces/{sa}/accounts/alice/priv-needle.txt")):
        assert _status(lambda p=principal, q=path:
                       chat_mod._validated_attachments(req(q), p)) == 404


def test_file_write_lands_in_space_private_and_shared_rules(env):
    sa, sb, ws = env["sa"], env["sb"], env["ws"]
    from src.ai.tools_local import _make_file_write
    fw = _make_file_write(str(ws))
    # 员工 bot-a 绑定甲公司：普通路径落 Space 私有区
    r = fw(path="report.txt", content="x", owner_account_id="bot-a")
    assert r["success"] is True
    assert (ws / f"spaces/{sa}/accounts/bot-a/report.txt").exists()
    # 写本 Space 共享区可，写乙公司共享区拒，他人私有拒
    r = fw(path=f"spaces/{sa}/shared/from-bot.txt", content="x",
           owner_account_id="bot-a")
    assert r["success"] is True
    r = fw(path=f"spaces/{sb}/shared/evil.txt", content="x",
           owner_account_id="bot-a")
    assert r["success"] is False
    assert not (ws / f"spaces/{sb}/shared/evil.txt").exists()
    r = fw(path=f"spaces/{sa}/accounts/alice/evil.txt", content="x",
           owner_account_id="bot-a")
    assert r["success"] is False
    # 无 owner 写 spaces/ fail-closed
    r = fw(path=f"spaces/{sa}/shared/anon.txt", content="x")
    assert r["success"] is False
