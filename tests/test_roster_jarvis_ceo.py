"""live缺陷回归：首位CEO预填名「贾维斯」建后名册仍空。

根因：后端按名字把自建Bot标 prebuilt，前端名册排除 prebuilt，
Hughes 自己创建的第一位 CEO（预填名贾维斯）被当历史预建行隐藏。
历史预建行真标识是 id 前缀 jarvis-bot-*，自建为 bot-*。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _seed(tmp_path, monkeypatch):
    wb = str(tmp_path / "workbench.db")
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", wb)
    from src.workbench.store import WorkbenchStore, _reset_workbench_store
    _reset_workbench_store()
    store = WorkbenchStore(wb)
    # 历史预建行：jarvis-bot-* + 名贾维斯
    store.create_bot("alice", {"id": "jarvis-bot-legacy1", "name": "贾维斯"})
    yield tmp_path
    _reset_workbench_store()


def _client():
    from src.gateway import workbench as wb
    from src.gateway.account_context import (
        AccountContext, _standalone_node, require_account_principal,
        require_write_account_principal)
    app = FastAPI()
    app.include_router(wb.router)
    ctx = lambda: AccountContext(  # noqa: E731
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    app.dependency_overrides[require_account_principal] = ctx
    app.dependency_overrides[require_write_account_principal] = ctx
    return TestClient(app, raise_server_exceptions=False)


def test_user_created_jarvis_ceo_in_roster_not_prebuilt():
    client = _client()
    resp = client.post("/v1/workbench/bots", json={
        "name": "贾维斯", "sentence": "管全部空间，向你汇报",
        "advanced_config": {"identity": {
            "collaboration_role": "chief", "is_chief": True}}})
    assert resp.status_code in (200, 201), resp.text
    created = resp.json().get("bot") or resp.json()
    assert not created["id"].startswith("jarvis-bot-")

    data = client.get(
        "/v1/workbench/bots?include_archived=true").json()
    by_id = {b["id"]: b for b in data["bots"]}
    # 自建CEO：不是prebuilt，前端名册（非prebuilt过滤）必须含之
    assert by_id[created["id"]]["prebuilt"] is False
    roster = [b for b in data["bots"] if not b.get("prebuilt")]
    assert created["id"] in {b["id"] for b in roster}
    # 历史预建行仍标prebuilt，不进名册
    assert by_id["jarvis-bot-legacy1"]["prebuilt"] is True
    assert "jarvis-bot-legacy1" not in {b["id"] for b in roster}
    # 单查口径一致
    got = client.get(f"/v1/workbench/bots/{created['id']}").json()["bot"]
    assert got["prebuilt"] is False
