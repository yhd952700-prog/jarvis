"""工作区根内部名写守卫统一（files-next）。

残余：save（PUT /content）已拒根一级内部名，但 upload/tus/mkdir/
rename/delete 五面未拒——root 在公共区上传 models.json 会
os.replace 覆盖运行期配置（list 还隐藏该名，用户看不见同名冲突），
rename 能把内部文件改走、delete 能申请删它。口径：mode=all 且
首分量为内部名一律 403；用户区同名（自己账号区/Space 共享/
公共子目录 projects/models.json）不误杀。
"""
from __future__ import annotations

import asyncio
import io

import pytest
from fastapi import HTTPException, UploadFile

from src.company_space import _reset_company_space_store
from src.gateway import files as files_mod
from src.gateway import tus_uploads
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
        subtree=tuple(subtree or (principal,)))


ROOT_A = _ctx("root-a", root=True, subtree=("root-a", "alice"))
ALICE = _ctx("alice")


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
    comp = store.create_company("甲公司", "root-a")
    sa = comp["space_id"]
    store.add_member(sa, "alice", "member")

    def w(rel, text="x"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    w("models.json", "runtime-models")
    w("auth_secrets.json", "runtime-secrets")
    w(".jarvis_employees.json", "runtime-employees")
    w("public-report.txt", "report")
    w("projects/keep.txt", "keep")
    yield {"ws": tmp_path, "sa": sa}
    _reset_company_space_store()
    reset_workflow_stores()


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


def _upload(filename, path, context):
    return asyncio.run(files_mod.upload_file(
        file=UploadFile(file=io.BytesIO(b"evil"), filename=filename),
        path=path, account=None, context=context, idempotency_key=None))


def test_upload_internal_root_name_refused_not_overwritten(env):
    ws = env["ws"]
    for name in ("models.json", "auth_secrets.json",
                 ".jarvis_employees.json", "MODELS.JSON"):
        assert _status(lambda n=name: _upload(n, "", ROOT_A)) == 403, name
    assert (ws / "models.json").read_text() == "runtime-models"
    assert (ws / "auth_secrets.json").read_text() == "runtime-secrets"


def test_upload_user_area_same_name_still_allowed(env):
    ws, sa = env["ws"], env["sa"]
    # 公共子目录同名是用户文件；自己账号区、Space 共享同名不误杀。
    _upload("models.json", "projects", ROOT_A)
    assert (ws / "projects/models.json").exists()
    _upload("models.json", "", ALICE)
    assert (ws / "accounts/alice/models.json").exists()
    _upload("models.json", f"spaces/{sa}/shared", ALICE)
    assert (ws / f"spaces/{sa}/shared/models.json").exists()


def test_tus_target_internal_root_name_refused(env):
    assert _status(lambda: tus_uploads._resolve_target(
        ROOT_A, None, "", "models.json")) == 403
    assert _status(lambda: tus_uploads._resolve_target(
        ROOT_A, None, "models.json", "inner.txt")) == 403
    abs_path, logical = tus_uploads._resolve_target(
        ROOT_A, None, "projects", "models.json")
    assert logical == "projects/models.json"


def test_mkdir_rename_delete_internal_root_refused(env):
    ws = env["ws"]
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path="planner_state.json"),
        context=ROOT_A, idempotency_key=None)) == 403
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path="models.json/sub"),
        context=ROOT_A, idempotency_key=None)) == 403
    # 改名成内部名 / 把内部文件改走都拒，源文件原样。
    assert _status(lambda: files_mod.rename_file(
        files_mod.RenameFileRequest(
            path="public-report.txt", new_name="jarvis_employees.json"),
        context=ROOT_A)) == 403
    assert _status(lambda: files_mod.rename_file(
        files_mod.RenameFileRequest(
            path="models.json", new_name="stolen.txt"),
        context=ROOT_A)) == 403
    assert (ws / "models.json").read_text() == "runtime-models"
    assert (ws / "public-report.txt").exists()
    # 删除申请拒（不建审批待办）。
    assert _status(lambda: files_mod.request_delete_file(
        path="auth_secrets.json", account=None, context=ROOT_A)) == 403
    assert (ws / "auth_secrets.json").exists()


def test_user_area_mkdir_rename_same_name_still_allowed(env):
    files_mod.make_directory(
        files_mod.MkdirRequest(path="projects/planner_state.json"),
        context=ROOT_A, idempotency_key=None)
    assert (env["ws"] / "projects/planner_state.json").is_dir()
    out = files_mod.rename_file(
        files_mod.RenameFileRequest(
            path="projects/keep.txt", new_name="models.json"),
        context=ROOT_A)
    assert out["path"] == "projects/models.json"
