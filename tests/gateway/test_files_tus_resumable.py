"""tus 1.0 断点续传（arch/tus）：创建→分片→中断 HEAD 续传→完成落盘。

口径与 ``POST /v1/files/upload`` 逐字一致：Space/账号分区、非成员
中性 404、10MB 上限、可执行后缀拒绝、同名覆盖。协议面按 tus 官方
1.0.0 规范（core + creation + termination + expiration）。
"""
from __future__ import annotations

import base64
import os
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.company_space import _reset_company_space_store
from src.gateway.account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from src.gateway.tus_uploads import cleanup_expired_tus_uploads, router as tus_router
from src.kernels.identity import _accounts

TUS = {"Tus-Resumable": "1.0.0"}
PATCH_CT = {"Content-Type": "application/offset+octet-stream"}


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


ALICE = _ctx("alice")
BOB = _ctx("bob", root_id="root-b")
CAROL = _ctx("carol")  # SA viewer


def _meta(**kw):
    return ",".join(
        f"{k} {base64.b64encode(str(v).encode()).decode()}"
        for k, v in kw.items())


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
    app = FastAPI()
    app.include_router(tus_router)
    state = {"ctx": ALICE}
    app.dependency_overrides[require_account_principal] = lambda: state["ctx"]
    # viewer write sweep 后写路由走 require_write_account_principal；
    # 夹具以合成 ctx 注入本人/成员/Space viewer，须同 override 写依赖，
    # 否则无令牌 401（Space viewer 共享区 403 仍由 handler 内门判定）。
    app.dependency_overrides[require_write_account_principal] = (
        lambda: state["ctx"])
    client = TestClient(app, raise_server_exceptions=False)
    yield {"ws": tmp_path, "sa": sa, "sb": sb, "client": client,
           "state": state, "store": store}
    _reset_company_space_store()
    reset_workflow_stores()


def _create(client, length, **meta):
    return client.post("/v1/files/tus", headers={
        **TUS, "Upload-Length": str(length),
        "Upload-Metadata": _meta(**meta)})


def _patch(client, loc, offset, data):
    return client.patch(loc, content=data, headers={
        **TUS, **PATCH_CT, "Upload-Offset": str(offset)})


def test_create_patch_interrupt_head_resume_complete(env):
    c, ws = env["client"], env["ws"]
    payload = b"hello resumable world" * 10
    r = _create(c, len(payload), filename="note.txt")
    assert r.status_code == 201, r.text
    assert r.headers["Tus-Resumable"] == "1.0.0"
    assert r.headers["Upload-Offset"] == "0"
    assert "Upload-Expires" in r.headers
    loc = r.headers["Location"]
    assert loc.startswith("/v1/files/tus/")
    # 第一片后"中断"：HEAD 查 offset 续传
    r = _patch(c, loc, 0, payload[:50])
    assert r.status_code == 204 and r.headers["Upload-Offset"] == "50"
    r = c.head(loc, headers=TUS)
    assert r.status_code == 200
    assert r.headers["Upload-Offset"] == "50"
    assert r.headers["Upload-Length"] == str(len(payload))
    r = _patch(c, loc, 50, payload[50:])
    assert r.status_code == 204
    assert r.headers["Upload-Offset"] == str(len(payload))
    # 完成落入与 upload 同一账号分区，内容一致；会话已清
    landed = ws / "accounts/alice/note.txt"
    assert landed.read_bytes() == payload
    assert c.head(loc, headers=TUS).status_code == 404


def test_offset_mismatch_409_and_no_write(env):
    c = env["client"]
    loc = _create(c, 10, filename="a.txt").headers["Location"]
    assert _patch(c, loc, 0, b"12345").status_code == 204
    r = _patch(c, loc, 0, b"XXXXX")  # 旧 offset 重放
    assert r.status_code == 409
    r = _patch(c, loc, 9, b"Y")  # 跳跃 offset
    assert r.status_code == 409
    head = c.head(loc, headers=TUS)
    assert head.headers["Upload-Offset"] == "5"  # 未被改写
    assert _patch(c, loc, 5, b"67890").status_code == 204
    assert (env["ws"] / "accounts/alice/a.txt").read_bytes() == b"1234567890"


def test_cross_space_and_other_principal_neutral_404(env):
    c, ws, sa = env["client"], env["ws"], env["sa"]
    # alice 在 SA 共享区建上传；bob（SB 成员）猜 Location 一律中性 404
    r = _create(c, 4, filename="team.txt", path=f"spaces/{sa}/shared")
    assert r.status_code == 201, r.text
    loc = r.headers["Location"]
    env["state"]["ctx"] = BOB
    assert c.head(loc, headers=TUS).status_code == 404
    assert _patch(c, loc, 0, b"evil").status_code == 404
    assert c.delete(loc, headers=TUS).status_code == 404
    # bob 直接往 SA 共享区创建也 404（与 upload 同口径）
    r = _create(c, 4, filename="x.txt", path=f"spaces/{sa}/shared")
    assert r.status_code == 404
    # alice 本人续传完成，落 Space 共享区
    env["state"]["ctx"] = ALICE
    assert _patch(c, loc, 0, b"team").status_code == 204
    assert (ws / f"spaces/{sa}/shared/team.txt").read_bytes() == b"team"
    # viewer 往共享区创建被拒（只读，与 upload 一致 403）
    env["state"]["ctx"] = CAROL
    r = _create(c, 4, filename="v.txt", path=f"spaces/{sa}/shared")
    assert r.status_code == 403


def test_termination_removes_partial(env):
    c, ws = env["client"], env["ws"]
    loc = _create(c, 10, filename="gone.txt").headers["Location"]
    assert _patch(c, loc, 0, b"123").status_code == 204
    r = c.delete(loc, headers=TUS)
    assert r.status_code == 204
    assert c.head(loc, headers=TUS).status_code == 404
    assert not (ws / "accounts/alice/gone.txt").exists()
    parts = list((ws / ".data/tus_uploads").glob("*.part")) \
        if (ws / ".data/tus_uploads").exists() else []
    assert parts == []


def test_expiration_cleanup_and_410(env):
    c, ws = env["client"], env["ws"]
    loc = _create(c, 10, filename="old.txt").headers["Location"]
    assert _patch(c, loc, 0, b"123").status_code == 204
    # 过期后 HEAD 410 且分片被清；清理函数幂等
    removed = cleanup_expired_tus_uploads(now=time.time() + 10 * 86400)
    assert removed >= 1
    assert c.head(loc, headers=TUS).status_code == 404
    assert cleanup_expired_tus_uploads(now=time.time() + 10 * 86400) == 0
    # 未过期不误清
    loc2 = _create(c, 10, filename="fresh.txt").headers["Location"]
    assert cleanup_expired_tus_uploads() == 0
    assert c.head(loc2, headers=TUS).status_code == 200


def test_creation_validation_same_as_upload(env):
    c = env["client"]
    # 超 10MB 上限 413（与 upload _MAX_UPLOAD_BYTES 一致）
    assert _create(c, 10_000_001, filename="big.bin").status_code == 413
    # 可执行后缀 415
    assert _create(c, 4, filename="evil.exe").status_code == 415
    assert _create(c, 4, filename="x.db").status_code == 415
    # 缺 filename / 缺 Upload-Length / 版本不对
    r = c.post("/v1/files/tus", headers={**TUS, "Upload-Length": "4"})
    assert r.status_code in (400, 422)
    r = c.post("/v1/files/tus", headers={
        **TUS, "Upload-Metadata": _meta(filename="a.txt")})
    assert r.status_code == 400
    r = c.post("/v1/files/tus", headers={
        "Tus-Resumable": "0.2.2", "Upload-Length": "4",
        "Upload-Metadata": _meta(filename="a.txt")})
    assert r.status_code == 412
    assert r.headers.get("Tus-Version") == "1.0.0"
    # 路径穿越 filename 只取 basename（与 upload 一致）
    loc = _create(c, 2, filename="../../escape.txt").headers["Location"]
    assert _patch(c, loc, 0, b"hi").status_code == 204
    assert (env["ws"] / "accounts/alice/escape.txt").exists()
    assert not (env["ws"] / "escape.txt").exists()


def test_patch_guards(env):
    c = env["client"]
    loc = _create(c, 5, filename="g.txt").headers["Location"]
    # Content-Type 不对 415
    r = c.patch(loc, content=b"12345", headers={
        **TUS, "Content-Type": "text/plain", "Upload-Offset": "0"})
    assert r.status_code == 415
    # 超出 Upload-Length 413 且不写
    r = _patch(c, loc, 0, b"123456")
    assert r.status_code == 413
    assert c.head(loc, headers=TUS).headers["Upload-Offset"] == "0"
    # 伪造 id / 穿越 id 中性 404
    assert c.head("/v1/files/tus/" + "0" * 32, headers=TUS).status_code == 404
    assert c.head("/v1/files/tus/..%2f..%2fetc", headers=TUS).status_code == 404


def test_options_discovery(env):
    r = env["client"].options("/v1/files/tus")
    assert r.status_code == 204
    assert r.headers["Tus-Version"] == "1.0.0"
    ext = r.headers["Tus-Extension"]
    for name in ("creation", "termination", "expiration"):
        assert name in ext
    assert int(r.headers["Tus-Max-Size"]) == 10_000_000


def test_same_name_overwrite_and_subdir(env):
    c, ws = env["client"], env["ws"]
    target = ws / "accounts/alice/docs/report.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"old-content")
    loc = _create(c, 3, filename="report.txt", path="docs") \
        .headers["Location"]
    assert _patch(c, loc, 0, b"new").status_code == 204
    assert target.read_bytes() == b"new"  # 与 upload 同名覆盖策略一致
    assert os.path.getsize(target) == 3


def test_expired_head_410_and_partial_removed(env):
    import json as _json
    c, ws = env["client"], env["ws"]
    loc = _create(c, 10, filename="stale.txt").headers["Location"]
    assert _patch(c, loc, 0, b"123").status_code == 204
    uid = loc.rsplit("/", 1)[-1]
    rec_path = ws / f".data/tus_uploads/{uid}.json"
    record = _json.loads(rec_path.read_text())
    record["expires_at"] = time.time() - 1
    rec_path.write_text(_json.dumps(record))
    assert c.head(loc, headers=TUS).status_code == 410
    assert not (ws / f".data/tus_uploads/{uid}.part").exists()
    assert c.head(loc, headers=TUS).status_code == 404


def test_concurrent_patch_same_offset_one_wins(env):
    import threading
    c = env["client"]
    loc = _create(c, 10, filename="race.txt").headers["Location"]
    results = []

    def worker():
        results.append(_patch(c, loc, 0, b"12345").status_code)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [204, 409, 409, 409]
    assert c.head(loc, headers=TUS).headers["Upload-Offset"] == "5"
