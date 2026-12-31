"""MCP 预置服务目录（常用服务 6 卡）真接测试。

目录后端唯一真源；添加落既有 store 注册面（默认停用）；GitHub
只登记 vault 引用、无明文；状态诚实（未添加/停用/启用未发现/
已连接）；网关端点 Owner-only。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.ai_management import GoalViewer
from src.gateway.mcp import build_router
from src.mcp_client import presets, store


@pytest.fixture(autouse=True)
def _cfg_env(monkeypatch, tmp_path):
    cfg = tmp_path / "servers.json"
    monkeypatch.setenv(store.CONFIG_ENV, str(cfg))
    return cfg


def _client(viewer):
    app = FastAPI()
    app.include_router(build_router(lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


ROOT = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
MEMBER = GoalViewer(principal="m1", subtree=("m1",), is_root=False)


def test_catalog_fifteen_presets_honest_not_added():
    items = presets.list_presets()
    assert [i["id"] for i in items] == [
        "filesystem", "memory", "fetch", "time",
        "sequential-thinking", "git", "github", "playwright",
        "chrome-devtools", "markitdown", "excel", "duckduckgo",
        "arxiv", "wikipedia", "calculator", "context7"]
    assert [i["title"] for i in items] == [
        "文件系统", "记忆", "网页抓取", "时间", "顺序思考", "Git 仓库", "GitHub",
        "浏览器操作", "Chrome 调试", "文档转 Markdown", "Excel 表格",
        "免费搜索", "arXiv 论文", "维基百科", "计算器",
        "Context7 文档检索"]
    assert all(i["status"] == "not_added" and not i["added"]
               for i in items)
    gh = items[6]
    assert gh["requires_credential"] is True
    assert gh["credential_ref"] == presets.GITHUB_TOKEN_REF
    # 保险库未配/不可用都不冒充已配
    assert gh["credential_configured"] in (False, None)


def test_install_registers_disabled_then_enable_status(_cfg_env):
    entry = presets.install_preset("time")
    assert entry["enabled"] is False
    raw = json.loads(Path(_cfg_env).read_text(encoding="utf-8"))
    assert raw["servers"][0]["name"] == "time"
    assert raw["servers"][0]["command"] == "uvx"
    item = next(i for i in presets.list_presets() if i["id"] == "time")
    assert item["status"] == "added_disabled"
    store.set_enabled("time", True)
    item = next(i for i in presets.list_presets() if i["id"] == "time")
    assert item["status"] == "enabled_undiscovered"
    store.save_discovered("time", [{"name": "get_current_time"}], {})
    item = next(i for i in presets.list_presets() if i["id"] == "time")
    assert item["status"] == "connected"
    assert item["discovered_tools"] == ["get_current_time"]


def test_install_github_vault_ref_only_no_plaintext(_cfg_env):
    entry = presets.install_preset("github")
    assert entry["env"] == {
        presets.GITHUB_TOKEN_ENV:
            store.VAULT_REF_PREFIX + presets.GITHUB_TOKEN_REF}
    raw_text = Path(_cfg_env).read_text(encoding="utf-8")
    assert "vault:" + presets.GITHUB_TOKEN_REF in raw_text
    # 回显脱敏：引用名也不回显
    assert store.redact_server(entry)["env"] == {
        presets.GITHUB_TOKEN_ENV: store.REDACTED}


def test_install_unknown_and_duplicate_human_errors():
    with pytest.raises(store.MCPConfigError, match="没有叫"):
        presets.install_preset("nope")
    presets.install_preset("memory")
    with pytest.raises(store.MCPConfigError, match="已经有一个叫"):
        presets.install_preset("memory")


def test_gateway_presets_owner_only_and_install_flow():
    member = _client(MEMBER)
    assert member.get("/v1/mcp/presets").status_code == 403
    assert member.post(
        "/v1/mcp/presets/time/install").status_code == 403

    root = _client(ROOT)
    r = root.get("/v1/mcp/presets")
    assert r.status_code == 200
    assert r.json()["count"] == 16
    assert root.post(
        "/v1/mcp/presets/nope/install").status_code == 404
    r = root.post("/v1/mcp/presets/github/install")
    assert r.status_code == 200
    body = r.json()
    assert body["preset"]["status"] == "added_disabled"
    assert body["server"]["enabled"] is False
    assert body["server"]["env"] == {
        presets.GITHUB_TOKEN_ENV: store.REDACTED}
    assert root.post(
        "/v1/mcp/presets/github/install").status_code == 409
    # 启停走既有端点，预置状态随之真变
    assert root.post("/v1/mcp/servers/github/enable").status_code == 200
    item = next(i for i in root.get("/v1/mcp/presets").json()["presets"]
                if i["id"] == "github")
    assert item["status"] == "enabled_undiscovered"
    assert root.post("/v1/mcp/servers/github/disable").status_code == 200
    item = next(i for i in root.get("/v1/mcp/presets").json()["presets"]
                if i["id"] == "github")
    assert item["status"] == "added_disabled"
