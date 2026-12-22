"""RSS 监测 HTTP 面权限测试（能力差距分片B）。

owner/Space membership 门：读须成员、写须 member+ 角色；
非成员中性 404 不泄漏存在性；SSRF 非法源 422 fail-closed。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
RSS_XML = (b'<?xml version="1.0"?><rss version="2.0"><channel>'
           b'<title>T</title><link>https://example.com/</link>'
           b'<item><title>One</title><link>https://example.com/1</link>'
           b'<guid>g1</guid></item></channel></rss>')


def _client(monkeypatch, tmp_path, *, member=True, write_ok=True):
    import src.gateway.rss_api as rss_api
    from src.ai import rss_monitor as rss
    from src.gateway.account_context import (
        AccountContext, require_account_principal,
        require_write_account_principal)
    from src.kernels.identity import _accounts

    store = tmp_path / "rss.json"
    monkeypatch.setattr(rss_api, "_store_path", lambda: store)

    def fake_space_context(context, space_id, required_roles=None):
        if not member:
            raise HTTPException(404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该员工/Space"})
        if required_roles and not write_ok:
            raise HTTPException(403, detail={
                "code": "space_role_required",
                "message": "该操作需要更高的 Space 角色。"})
        return object()

    monkeypatch.setattr(rss_api, "require_space_context",
                        fake_space_context)
    monkeypatch.setattr(
        rss, "_default_fetcher",
        lambda url, **kw: rss.FetchResult(status=200, body=RSS_XML,
                                          headers={}))
    app = FastAPI()
    app.include_router(rss_api.router)
    node = _accounts.AccountNode(principal="jarvis", parent_id=None,
                                 depth=0, root_id="jarvis")
    ctx = AccountContext(principal="jarvis", node=node,
                         subtree=("jarvis",))
    app.dependency_overrides[require_account_principal] = lambda: ctx
    app.dependency_overrides[require_write_account_principal] = \
        lambda: ctx
    return TestClient(app, raise_server_exceptions=False)


def test_member_crud_fetch_entries_status(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    resp = client.post("/v1/rss/subscriptions", json={
        "space_id": "sp-a", "name": "Example",
        "url": "https://example.com/feed.xml", "interval_seconds": 3600})
    assert resp.status_code == 201, resp.text
    sub_id = resp.json()["id"]
    resp = client.get("/v1/rss/subscriptions", params={"space_id": "sp-a"})
    assert resp.status_code == 200 and resp.json()["total"] == 1
    resp = client.post(f"/v1/rss/subscriptions/{sub_id}/fetch",
                       json={"space_id": "sp-a"})
    assert resp.status_code == 200 and resp.json()["new_entries"] == 1
    resp = client.get("/v1/rss/entries", params={"space_id": "sp-a"})
    assert resp.json()["entries"][0]["title"] == "One"
    resp = client.get("/v1/rss/status", params={"space_id": "sp-a"})
    body = resp.json()
    assert body["subscriptions"] == 1 and body["entries"] == 1
    assert body["latest_title"] == "One"
    resp = client.patch(f"/v1/rss/subscriptions/{sub_id}",
                        json={"space_id": "sp-a", "enabled": False})
    assert resp.status_code == 200 and resp.json()["enabled"] is False
    resp = client.delete(f"/v1/rss/subscriptions/{sub_id}",
                         params={"space_id": "sp-a"})
    assert resp.status_code == 200
    resp = client.get("/v1/rss/subscriptions", params={"space_id": "sp-a"})
    assert resp.json()["total"] == 0


def test_nonmember_neutral_404_everywhere(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path, member=False)
    assert client.get("/v1/rss/subscriptions",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.get("/v1/rss/entries",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.get("/v1/rss/status",
                      params={"space_id": "sp-b"}).status_code == 404
    assert client.post("/v1/rss/subscriptions", json={
        "space_id": "sp-b", "name": "x",
        "url": "https://example.com/f"}).status_code == 404


def test_readonly_member_cannot_write(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path, write_ok=False)
    assert client.get("/v1/rss/subscriptions",
                      params={"space_id": "sp-a"}).status_code == 200
    assert client.post("/v1/rss/subscriptions", json={
        "space_id": "sp-a", "name": "x",
        "url": "https://example.com/f"}).status_code == 403


def test_ssrf_url_rejected_422(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    resp = client.post("/v1/rss/subscriptions", json={
        "space_id": "sp-a", "name": "evil",
        "url": "http://169.254.169.254/latest/meta-data/"})
    assert resp.status_code == 422


def test_frontend_consumes_rss_status_single_channel():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert 't="订阅监测"' in island
    assert "rssState" in island and "rssTag" in island
    assert "function opsRssView()" in page
    assert "rss:rss.text" in page
    assert "rssState:rss.state" in page
    assert "rssTag:rss.tag" in page
    assert "opsSt.rssErr" in page
    # 单通道：index 内联 ops 宿主与 host-settings 懒 chunk 各一处 rssCall 调 A.opsRss（host-modular 双宿主，2026-12-20 语义合并）
    assert page.count("A.opsRss(") == 1  # ci-i: single call site in host-settings
    assert page.count('"/v1/rss/status"') == 1
    for label in ("订阅源 ", "条目 ", "最近：", "读不到订阅监测",
                  "有新条目", "监测中"):
        assert label in page, label
    view = page[page.index("function opsRssView()"):]
    view = view[:view.index("function opsRadarView()")]
    for leaked in ("space_id", "subscription_id", "guid", "url"):
        assert leaked not in view, leaked
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench
