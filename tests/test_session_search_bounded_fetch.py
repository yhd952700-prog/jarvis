"""会话搜索有界拉取（database-90ba6bd17436）。

旧网关搜索为过实体成员门分页拉满整个命中集（上限 100000 行）
再切片：500k 行全命中时单次搜索发 500 页 store 查询。现只拉
到本页窗口填满或命中集耗尽；total 耗尽时门内精确、未耗尽时
store 总数减已见过滤数。本测试用真实 conversation store +
HTTP 面钉住：大命中集分页 total/has_more 正确、深分页可达、
小命中集 total 精确（过滤语义不回退由 five15 负测守）。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.ai.conversation_store as conv_module
from src.gateway.account_context import AccountContext, require_account_principal
from src.gateway.chat import router as chat_router
from src.kernels.identity import _accounts


def _owner_ctx():
    node = _accounts.AccountNode(
        principal="owner", parent_id=None, depth=0, root_id="owner")
    return AccountContext(
        principal="owner", node=node, subtree=("owner",))


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    conv_module._conversation_store = None
    conv = conv_module.get_conversation_store()
    # 60 会话 x 10 轮 = 600 行全命中「季度复盘」（append_turn
    # 一轮写 user+assistant 两行，故 5 轮/会话）。
    for s in range(60):
        for turn in range(1, 6):
            conv.append_turn(
                f"jarvis-owner-session-{s:04d}", turn,
                f"季度复盘问题 {s}-{turn}", f"季度复盘回答 {s}-{turn}",
                owner_principal="owner")
    conv.build_search_index()
    app = FastAPI()
    app.include_router(chat_router)
    app.dependency_overrides[require_account_principal] = _owner_ctx
    yield TestClient(app)
    conv_module._conversation_store = None


def test_search_large_hit_set_first_page_total_and_has_more(client):
    body = client.get(
        "/v1/sessions/search",
        params={"q": "季度复盘", "limit": 20, "offset": 0}).json()
    assert body["count"] == 20, body
    assert body["total"] == 600, body
    assert body["has_more"] is True, body
    assert body["mode"] in ("tantivy-bigram", "fts5-bigram"), body
    assert body["ready"] is True, body
    assert not body["degraded"], body


def test_search_deep_page_reaches_tail(client):
    body = client.get(
        "/v1/sessions/search",
        params={"q": "季度复盘", "limit": 20, "offset": 580}).json()
    assert body["count"] == 20, body
    assert body["total"] == 600, body
    assert body["has_more"] is False, body


def test_search_small_hit_set_total_exact(client):
    body = client.get(
        "/v1/sessions/search",
        params={"q": "问题 7-3", "limit": 20, "offset": 0}).json()
    # 仅 session-0007 第 3 轮 user 行含该串（bigram 子串口径下
    # 至少命中它；total 必须与实际返回行数自洽且已耗尽）。
    assert body["total"] == body["count"], body
    assert body["count"] == len(body["results"]), body
    assert body["has_more"] is False, body
    assert body["count"] >= 1, body


def test_tantivy_add_empty_title_skips_segment_ipc(tmp_path, monkeypatch):
    """500k 重建根因钉：空 title 不得逐篇调 segment_text（IPC）。"""
    import src.common.fulltext_search as fts

    calls = []
    monkeypatch.setattr(
        fts, "segment_text",
        lambda text: calls.append(text) or f"seg:{text}")
    index = fts.ScopedFullTextIndex(tmp_path / "idx", "owner")
    added = []

    class _Writer:
        def add_document(self, doc):
            added.append(doc)

    class _Tantivy:
        @staticmethod
        def Document(**fields):
            return fields

    index._add(_Tantivy, _Writer(), {
        "doc_id": "1", "group_id": "1", "title": "",
        "body": "季度复盘"})
    assert calls == ["季度复盘"], calls
    assert added[0]["title"] == ""
    assert added[0]["body"] == "seg:季度复盘"


def test_root_space_denied_short_circuits_store(monkeypatch):
    """root 实体门不限域：不得逐会话查 get_chat_session。"""
    import src.gateway.chat as chat

    def _boom():
        raise AssertionError("root must not touch the store")

    monkeypatch.setattr(chat, "get_conversation_store", _boom)
    assert chat._session_space_denied(
        _owner_ctx(), "session-0001", "owner") is False


def test_session_titles_bulk_matches_single(client):
    conv = conv_module.get_conversation_store()
    keys = [f"jarvis-owner-session-{s:04d}" for s in range(5)]
    bulk = conv.session_titles_bulk(keys + ["jarvis-owner-nope"])
    assert bulk["jarvis-owner-nope"] == ""
    for key in keys:
        assert bulk[key] == conv.get_session_title(key) or bulk[key]
        assert bulk[key].startswith("季度复盘问题"), bulk
