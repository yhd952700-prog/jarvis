"""Wave 2 P1-7：后端 Bot 搜索（GET /bots?q=）。

验收：建 3 个 Bot，搜其中一个名字只出 1 个；按职责/性格子串同样可搜；
空 q / 空白 q 不过滤；大小写不敏感。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import WorkbenchStore

ALICE = ["alice"]


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def _bot(store, **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot("alice", fields)


def test_store_search_by_name_returns_one(store):
    _bot(store, name="红茶管家", job="泡茶顾问")
    _bot(store, name="咖啡师傅", job="冲调顾问")
    _bot(store, name="园丁老张", job="园艺顾问")
    assert len(store.list_bots(ALICE)) == 3
    hits = store.list_bots(ALICE, q="红茶")
    assert [b["name"] for b in hits] == ["红茶管家"]
    assert store.list_bots(ALICE, q="不存在的名字") == []
    assert len(store.list_bots(ALICE, q="")) == 3
    assert len(store.list_bots(ALICE, q="   ")) == 3


def test_store_search_matches_job_and_personality(store):
    _bot(store, name="甲", job="泡茶顾问", personality="热情开朗")
    _bot(store, name="乙", job="冲调顾问", personality="冷静克制")
    assert [b["name"] for b in store.list_bots(ALICE, q="泡茶")] == ["甲"]
    assert [b["name"] for b in store.list_bots(ALICE, q="冷静")] == ["乙"]
    # 英文大小写不敏感。
    _bot(store, name="Tea Master", job="tea advisor")
    assert [b["name"] for b in store.list_bots(ALICE, q="tea")] == ["Tea Master"]
    assert [b["name"] for b in store.list_bots(ALICE, q="TEA")] == ["Tea Master"]


@pytest.fixture
def http_env(monkeypatch, tmp_path, store):
    monkeypatch.setattr(
        "src.gateway.workbench.get_workbench_store", lambda: store
    )
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store


def test_http_search_returns_one_of_three(http_env, auth_headers):
    client, store = http_env
    for name, job in (
        ("红茶管家", "泡茶顾问"),
        ("咖啡师傅", "冲调顾问"),
        ("园丁老张", "园艺顾问"),
    ):
        store.create_bot("test-human", {"name": name, "job": job})
    resp = client.get("/v1/workbench/bots", params={"q": "红茶"}, headers=auth_headers)
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["count"] == 1, payload
    assert [b["name"] for b in payload["bots"]] == ["红茶管家"]
    all_resp = client.get("/v1/workbench/bots", headers=auth_headers)
    # Hughes 定版：Bot 列表初始为空、无系统预建 Bot；全列表只有
    # 本例自建的 3 只，绝不混入 jarvis-bot* 预建行。
    assert all_resp.json()["count"] == 3
    assert {b["name"] for b in all_resp.json()["bots"]} == {
        "红茶管家", "咖啡师傅", "园丁老张"}
    assert not any(
        b["id"].startswith("jarvis-bot") for b in all_resp.json()["bots"])
