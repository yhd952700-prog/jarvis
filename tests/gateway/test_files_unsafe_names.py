"""文件面新建名统一守卫（files-sweep2）。

残余：upload/save/tus 拒可执行后缀，但 rename 能把 a.txt 改成
a.exe/a.ps1 绕过；尾点名 evil.exe. 在 Windows 落盘被剥成 evil.exe，
upload/tus 后缀判定看不见；CON/NUL 等 Windows 保留名与冒号
（ADS）在 upload/rename/mkdir 都能建，Windows 真机必炸或串流。
口径：新建名单一权威——可执行/存储后缀（含尾点剥离后）415，
保留名/冒号/非法字符/尾点尾空格/超长分量 422；正常名不误杀。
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
    (tmp_path / "report.txt").write_text("report", encoding="utf-8")
    (tmp_path / "projects").mkdir()
    (tmp_path / "projects/keep.txt").write_text("keep", encoding="utf-8")
    yield tmp_path
    _reset_company_space_store()
    reset_workflow_stores()


def _status(fn):
    with pytest.raises(HTTPException) as e:
        fn()
    return e.value.status_code


def _upload(filename, path, context=ROOT_A):
    return asyncio.run(files_mod.upload_file(
        file=UploadFile(file=io.BytesIO(b"x"), filename=filename),
        path=path, account=None, context=context, idempotency_key=None))


def test_rename_to_executable_refused(env):
    for name in ("evil.exe", "evil.ps1", "evil.sh", "evil.exe.",
                 "data.db", "data.sqlite-wal"):
        assert _status(lambda n=name: files_mod.rename_file(
            files_mod.RenameFileRequest(path="report.txt", new_name=n),
            context=ROOT_A)) in (400, 415), name
    assert (env / "report.txt").exists()


def test_upload_trailing_dot_executable_refused(env):
    for name in ("evil.exe.", "evil.ps1...", "evil.bat. ."):
        assert _status(lambda n=name: _upload(n, "")) == 415, name
    assert not list(env.glob("evil*"))


def test_windows_reserved_and_ads_names_refused_all_faces(env):
    for name in ("CON.txt", "nul", "AUX.md", "com1.txt", "LPT9",
                 "a.txt:hidden", "a<b.txt", "trailing."):
        assert _status(lambda n=name: _upload(n, "projects")) == 422, name
        assert _status(lambda n=name: files_mod.rename_file(
            files_mod.RenameFileRequest(
                path="projects/keep.txt", new_name=n),
            context=ROOT_A)) == 422, name
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path="projects/CON"),
        context=ROOT_A, idempotency_key=None)) == 422
    assert _status(lambda: files_mod.make_directory(
        files_mod.MkdirRequest(path="projects/aux.txt/sub"),
        context=ROOT_A, idempotency_key=None)) == 422
    assert _status(lambda: _upload("ok.txt", "projects/NUL")) == 422
    assert (env / "projects/keep.txt").exists()


def test_tus_target_unsafe_name_refused(env):
    assert _status(lambda: tus_uploads._resolve_target(
        ROOT_A, None, "projects", "evil.exe.")) == 415
    assert _status(lambda: tus_uploads._resolve_target(
        ROOT_A, None, "projects", "CON.txt")) == 422


def test_normal_names_still_allowed(env):
    _upload("console.txt", "projects")
    _upload("auxiliary-notes.md", "projects")
    _upload("archive.tar.gz", "projects")
    out = files_mod.rename_file(
        files_mod.RenameFileRequest(
            path="projects/keep.txt", new_name="console-keep.txt"),
        context=ROOT_A)
    assert out["path"] == "projects/console-keep.txt"
    files_mod.make_directory(
        files_mod.MkdirRequest(path="projects/conference"),
        context=ROOT_A, idempotency_key=None)
    assert (env / "projects/conference").is_dir()
