"""Monaco 保存后端面：PUT /v1/files/content 原地保存（global28 分片D）。

此前 Monaco 只是只读预览（files-island 明示「后端暂无原地保存面」）。
本面补齐：既有文本文件原地保存，Space 门与上传/改名同一口径
（共享成员可写、viewer 403、非成员/他人私有中性 404、subtree 只读
403），乐观并发 base_sha256 防覆盖他人刚改的内容，只改既有文件
不新建，可执行后缀/存储文件/内部根名拒绝、符号链接逃逸根拒绝，原子落盘。
前端入口：adapter saveFileContent 单通道 + files-island 保存钮，
宿主把 read 返回的 sha256/writable 透传，服务端裁定不靠前端猜。
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest
from fastapi import HTTPException

from src.company_space import _reset_company_space_store
from src.gateway import files as files_mod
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


ROOT_A = _ctx("root-a", root=True, subtree=("root-a", "alice", "carol"))
ALICE = _ctx("alice")    # SA member
CAROL = _ctx("carol")    # SA viewer
BOB = _ctx("bob", root_id="root-b")  # SB member, SA 非成员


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
    store.add_member(sb, "bob", "member")

    def w(rel, text="x"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    w(f"spaces/{sa}/shared/note.md", "旧内容\n")
    w(f"spaces/{sa}/accounts/alice/priv.md", "私有旧\n")
    w(f"spaces/{sb}/shared/secret.md", "乙空间秘密\n")
    w("public.md", "公共旧\n")
    w("models.json", "{}")
    w("accounts/alice/legacy.md", "旧区\n")
    yield {"ws": tmp_path, "sa": sa, "sb": sb}
    _reset_company_space_store()
    reset_workflow_stores()


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


def _save(path, content, base, ctx, account=None):
    return files_mod.save_file_content(
        files_mod.SaveFileContentRequest(
            path=path, content=content, base_sha256=base, account=account),
        context=ctx)


# ── 读面透传 sha256 / writable（服务端裁定） ──────────────────
def test_read_returns_sha_and_writable(env):
    sa = env["sa"]
    body = files_mod.read_file(
        path=f"spaces/{sa}/shared/note.md", account=None, context=ALICE)
    assert body["sha256"] == _sha("旧内容\n")
    assert body["writable"] is True
    viewer = files_mod.read_file(
        path=f"spaces/{sa}/shared/note.md", account=None, context=CAROL)
    assert viewer["writable"] is False


# ── 正向原地保存 ─────────────────────────────────────────────
def test_member_save_shared_in_place(env):
    sa, ws = env["sa"], env["ws"]
    body = _save(f"spaces/{sa}/shared/note.md", "新内容\n", _sha("旧内容\n"), ALICE)
    assert body["saved"] is True
    assert body["sha256"] == _sha("新内容\n")
    assert body["size"] == len("新内容\n".encode("utf-8"))
    assert (ws / f"spaces/{sa}/shared/note.md").read_text(
        encoding="utf-8") == "新内容\n"


def test_owner_save_private_and_root_save_public(env):
    sa, ws = env["sa"], env["ws"]
    _save(f"spaces/{sa}/accounts/alice/priv.md", "私有新\n", _sha("私有旧\n"), ALICE)
    assert (ws / f"spaces/{sa}/accounts/alice/priv.md").read_text(
        encoding="utf-8") == "私有新\n"
    _save("public.md", "公共新\n", _sha("公共旧\n"), ROOT_A)
    assert (ws / "public.md").read_text(encoding="utf-8") == "公共新\n"


# ── 负测：并发 / 权限 / Space ────────────────────────────────
def test_stale_base_sha_409_and_file_unchanged(env):
    sa, ws = env["sa"], env["ws"]
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/note.md", "覆盖\n", _sha("别人刚改的\n"),
        ALICE)) == 409
    assert (ws / f"spaces/{sa}/shared/note.md").read_text(
        encoding="utf-8") == "旧内容\n"


def test_viewer_save_403(env):
    sa = env["sa"]
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/note.md", "x", _sha("旧内容\n"), CAROL)) == 403


def test_cross_space_and_other_private_save_404(env):
    sa, sb = env["sa"], env["sb"]
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/note.md", "x", _sha("旧内容\n"), BOB)) == 404
    assert _status(lambda: _save(
        f"spaces/{sb}/shared/secret.md", "x", _sha("乙空间秘密\n"),
        ALICE)) == 404
    # 同 Space 他人私有：carol 是 SA 成员也碰不到 alice 私有区
    assert _status(lambda: _save(
        f"spaces/{sa}/accounts/alice/priv.md", "x", _sha("私有旧\n"),
        CAROL)) == 404


def test_root_subtree_save_403(env):
    assert _status(lambda: _save(
        "legacy.md", "x", _sha("旧区\n"), ROOT_A, account="alice")) == 403


# ── 负测：只改既有文本文件 ───────────────────────────────────
def test_save_missing_file_404_no_create(env):
    sa, ws = env["sa"], env["ws"]
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/ghost.md", "x", _sha(""), ALICE)) == 404
    assert not (ws / f"spaces/{sa}/shared/ghost.md").exists()


def test_save_blocked_suffix_storage_and_internal_root(env):
    sa, ws = env["sa"], env["ws"]
    (ws / f"spaces/{sa}/shared/run.sh").write_text("echo hi\n", encoding="utf-8")
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/run.sh", "echo pwn\n", _sha("echo hi\n"),
        ALICE)) == 415
    (ws / f"spaces/{sa}/shared/data.db").write_text("x", encoding="utf-8")
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/data.db", "y", _sha("x"), ALICE)) in (400, 404)
    assert _status(lambda: _save(
        "models.json", '{"evil":1}', _sha("{}"), ROOT_A)) in (400, 403, 404)


def test_save_oversize_413(env):
    sa = env["sa"]
    big = "a" * (files_mod._MAX_READ_BYTES + 1)
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/note.md", big, _sha("旧内容\n"), ALICE)) == 413


def test_save_symlink_escape_rejected_same_area_ok(env):
    # resolve_in_workspace 按 realpath 收敛：共享区内链接指向他人
    # 私有区 = 逃逸根，404 且目标不动；指向同区文件的链接保存
    # 落到目标本体（与编辑原文件同义，不造第二份）。
    sa, ws = env["sa"], env["ws"]
    priv = ws / f"spaces/{sa}/accounts/alice/priv.md"
    escape = ws / f"spaces/{sa}/shared/escape.md"
    target = ws / f"spaces/{sa}/shared/note.md"
    link = ws / f"spaces/{sa}/shared/link.md"
    try:
        os.symlink(priv, escape)
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("平台不支持符号链接")
    assert _status(lambda: _save(
        f"spaces/{sa}/shared/escape.md", "x", _sha("私有旧\n"),
        ALICE)) == 404
    assert priv.read_text(encoding="utf-8") == "私有旧\n"
    _save(f"spaces/{sa}/shared/link.md", "经链接保存\n", _sha("旧内容\n"), ALICE)
    assert target.read_text(encoding="utf-8") == "经链接保存\n"


# ── 前端入口契约：adapter 单通道 + island 保存钮 + 双入口一致 ──
def test_frontend_save_wiring_contract():
    root = Path(__file__).resolve().parents[2]
    clean = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    work = (root / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert clean == work, "双入口 index.html 必须一致（sync-workbench）"
    assert "function saveFileContent(path, content, baseSha256)" in clean
    assert "saveFileContent: saveFileContent" in clean
    assert clean.count("A.saveFileContent(") >= 1, "宿主须真调用保存通道"
    island = (root / "frontend/src/workbench/files-island.tsx").read_text(
        encoding="utf-8")
    assert "onSavePreview" in island
    assert "保存" in island
    assert "后端暂无原地保存面" not in island, "只读旧文案须随保存面更新"
