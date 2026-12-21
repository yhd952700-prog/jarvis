"""H2 配置消费测试：Memory 共享检索/通知偏好过滤/预算主动推送/
delegate 协作判定。含越权负测与撤销即失效。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.workbench.store import _reset_workbench_store
from tests.auth_fixture import login_response, register_response

OWNER = "boss"
PASSWORD = "h2-config-consumption-1"


def _cfg(memory=None, notifications=None, collaboration=None, budget=None):
    return {
        "model_memory": {"provider_id": "", "memory": memory or {
            "private": True, "department_shared": False,
            "space_knowledge": False, "company_knowledge": False}},
        "collaboration": collaboration or {
            "mode": "same_space", "peer_agent_ids": [],
            "notifications": notifications or {
                "completed": True, "blocked": True,
                "approval": True, "budget": True}},
        "budget": budget or {"soft_limit_usd": None, "warn_at_ratio": 0.8},
    }


@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "h2-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_ACCOUNT_MEMORY_DB": str(tmp_path / "memory.db"),
        "JARVIS_A2A_STATE_FILE": str(tmp_path / "a2a_state.json"),
        "JARVIS_A2B_STATE_FILE": str(tmp_path / "a2b_state.json"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in values.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as identity_module
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()


@pytest.fixture
def store(env):
    from src.workbench.store import get_workbench_store
    return get_workbench_store()


def _bot(store, name, **fields):
    return store.create_bot(OWNER, {"name": name, **fields})


def _remember(bot_id, text):
    from src.gateway.account_memory import BOT_SOURCE, bot_tag, record_entry_for_owner
    return record_entry_for_owner(OWNER, text, source=BOT_SOURCE,
                                  tags=[bot_tag(bot_id)])


# -- Memory 共享检索 ----------------------------------------------------

def test_memory_department_shared_and_private_negative(store):
    from src.gateway.config_consumption import retrieve_shared_memories
    src = _bot(store, "增长源", department="增长", advanced_config=_cfg(memory={
        "private": True, "department_shared": True,
        "space_knowledge": False, "company_knowledge": False}))
    priv = _bot(store, "私有源", department="增长", advanced_config=_cfg())
    reader = _bot(store, "同部门读者", department="增长")
    outsider = _bot(store, "外部门读者", department="财务")
    _remember(src["id"], "增长部周会改到周三上午")
    _remember(priv["id"], "私有秘密不要外传")
    got = retrieve_shared_memories(OWNER, reader, query="增长部周会")
    assert [e["source_bot_id"] for e in got] == [src["id"]]
    assert got[0]["scope"] == "department"
    # 越权负测：外部门读不到；私有条目谁都读不到
    assert retrieve_shared_memories(OWNER, outsider, query="增长部周会") == []
    assert retrieve_shared_memories(OWNER, reader, query="私有秘密") == []


def test_memory_space_and_company_scope(store):
    from src.gateway.config_consumption import retrieve_shared_memories
    space_src = _bot(store, "Space源", company_id="co1", space_id="sp1",
                     advanced_config=_cfg(memory={
                         "private": True, "department_shared": False,
                         "space_knowledge": True, "company_knowledge": False}))
    company_src = _bot(store, "公司源", company_id="co1", space_id="sp1",
                       advanced_config=_cfg(memory={
                           "private": True, "department_shared": False,
                           "space_knowledge": False, "company_knowledge": True}))
    same_space = _bot(store, "同Space", company_id="co1", space_id="sp1")
    other_space_same_company = _bot(store, "同公司异Space",
                                    company_id="co1", space_id="sp2")
    other_company = _bot(store, "异公司", company_id="co2", space_id="sp9")
    unbound = _bot(store, "未绑定")
    _remember(space_src["id"], "Space 知识库条目甲")
    _remember(company_src["id"], "公司知识库条目乙")
    ids = {e["source_bot_id"] for e in
           retrieve_shared_memories(OWNER, same_space, query="知识库条目")}
    assert ids == {space_src["id"], company_src["id"]}
    # 同公司异 Space：只读公司知识，读不到 Space 知识
    ids = {e["source_bot_id"] for e in retrieve_shared_memories(
        OWNER, other_space_same_company, query="知识库条目")}
    assert ids == {company_src["id"]}
    # 异公司/未绑定：全读不到
    assert retrieve_shared_memories(OWNER, other_company, query="知识库条目") == []
    assert retrieve_shared_memories(OWNER, unbound, query="知识库条目") == []


def test_memory_revoke_immediate_and_search_reader_filter(store):
    from src.gateway.account_memory import search_memories_cross_bot
    from src.gateway.config_consumption import retrieve_shared_memories
    src = _bot(store, "源", department="增长", advanced_config=_cfg(memory={
        "private": True, "department_shared": True,
        "space_knowledge": False, "company_knowledge": False}))
    reader = _bot(store, "读者", department="增长")
    _remember(src["id"], "采购部例会每周五召开")
    assert retrieve_shared_memories(OWNER, reader, query="采购部例会")
    hits = search_memories_cross_bot(OWNER, "采购部例会",
                                     reader_bot_id=reader["id"])
    assert [h["bot_id"] for h in hits] == [src["id"]]
    # 撤销共享（改回私有）即时失效：共享检索与 reader 检索都读不到
    store.update_bot([OWNER], src["id"], {"advanced_config": _cfg()})
    reader = store.get_bot([OWNER], reader["id"])
    assert retrieve_shared_memories(OWNER, reader, query="采购部例会") == []
    assert search_memories_cross_bot(
        OWNER, "采购部例会", reader_bot_id=reader["id"]) == []
    # 账号本人检索口径不变
    assert search_memories_cross_bot(OWNER, "采购部例会")


# -- 通知偏好过滤 -------------------------------------------------------

def test_notification_preference_filters_send(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import notify_bot_event
    bot = _bot(store, "安静员工", advanced_config=_cfg(notifications={
        "completed": False, "blocked": True, "approval": True, "budget": True}))
    suppressed = notify_bot_event(OWNER, bot["id"], "completed", "搞定了", "x")
    assert suppressed["suppressed"] is True
    assert list_notices(OWNER) == []
    sent = notify_bot_event(OWNER, bot["id"], "blocked", "卡住了", "缺材料")
    assert not sent.get("suppressed")
    assert [n["kind"] for n in list_notices(OWNER)] == ["stuck"]
    assert list_notices(OWNER)[0]["bot_id"] == bot["id"]


# -- 预算主动推送 -------------------------------------------------------

def test_budget_alert_push_dedup_soft(store):
    from src.gateway.a2a import _HUB, list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, "花钱员工", advanced_config=_cfg(
        budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}))
    usage = {"cost": 9.0, "total_tokens": 12345}
    first = check_budget_alert(OWNER, bot, month="2026-12", usage=usage)
    assert first["level"] == "near_soft_limit"
    assert first["alert_pushed"] is True and first["blocks_work"] is False
    assert _HUB.last_events()["budget.alert"]["data"]["bot_id"] == bot["id"]
    assert [n["kind"] for n in list_notices(OWNER)] == ["budget"]
    # 同月同级去重：不重复推、不重复通知
    second = check_budget_alert(OWNER, bot, month="2026-12", usage=usage)
    assert second["alert_pushed"] is False
    assert second["alert_deduplicated"] is True
    assert len(list_notices(OWNER)) == 1
    # 升级到 over 再推一次
    over = check_budget_alert(OWNER, bot, month="2026-12",
                              usage={"cost": 11.0, "total_tokens": 1})
    assert over["level"] == "over_soft_limit" and over["alert_pushed"] is True
    assert len(list_notices(OWNER)) == 2
    # 次月重新提醒
    nxt = check_budget_alert(OWNER, bot, month="2027-01", usage=usage)
    assert nxt["alert_pushed"] is True


def test_budget_notice_preference_off_still_soft(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, "不要预算通知", advanced_config=_cfg(
        notifications={"completed": True, "blocked": True,
                       "approval": True, "budget": False},
        budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}))
    result = check_budget_alert(OWNER, bot, month="2026-12",
                                usage={"cost": 99.0, "total_tokens": 1})
    assert result["alert_pushed"] is True
    assert result["notice_suppressed"] is True
    assert result["blocks_work"] is False
    assert list_notices(OWNER) == []


# -- delegate 协作判定 --------------------------------------------------

def test_delegate_only_listed_same_space_and_revoke(store):
    from src.gateway.a2b import delegate_subtask
    from src.gateway.config_consumption import (
        DelegateNotAllowed, assert_delegate_allowed)
    a = _bot(store, "甲", company_id="co1", space_id="sp1")
    b = _bot(store, "乙", company_id="co1", space_id="sp1",
             advanced_config=_cfg(collaboration={
                 "mode": "selected", "peer_agent_ids": [a["id"]],
                 "notifications": {"completed": True, "blocked": True,
                                   "approval": True, "budget": True}}))
    store.update_bot([OWNER], a["id"], {"advanced_config": _cfg(collaboration={
        "mode": "selected", "peer_agent_ids": [b["id"]],
        "notifications": {"completed": True, "blocked": True,
                          "approval": True, "budget": True}})})
    assert_delegate_allowed(OWNER, a["id"], b["id"])  # 双向名单内同 Space
    # 名单外员工拒绝
    c = _bot(store, "丙", company_id="co1", space_id="sp1")
    with pytest.raises(DelegateNotAllowed):
        assert_delegate_allowed(OWNER, a["id"], c["id"])
    # 跨 Space 拒绝（哪怕默认 same_space 模式）
    d = _bot(store, "丁", company_id="co1", space_id="sp2")
    e = _bot(store, "戊", company_id="co1", space_id="sp1")
    with pytest.raises(DelegateNotAllowed) as exc:
        delegate_subtask(from_bot=e["id"], to_bot=d["id"], title="活",
                         submitted_by=OWNER, owner=OWNER)
    assert exc.value.code == "delegate_cross_space"
    # 撤销名单即失效
    store.update_bot([OWNER], b["id"], {"advanced_config": _cfg(collaboration={
        "mode": "none", "peer_agent_ids": [],
        "notifications": {"completed": True, "blocked": True,
                          "approval": True, "budget": True}})})
    with pytest.raises(DelegateNotAllowed):
        assert_delegate_allowed(OWNER, a["id"], b["id"])


# -- 真网关端点 ---------------------------------------------------------

@pytest.fixture
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c


def _headers(client):
    r = register_response(principal=OWNER, password=PASSWORD)
    assert r.status_code == 200, r.text
    r = login_response(principal=OWNER, secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_gateway_shared_memory_budget_and_delegate_reject(client):
    h = _headers(client)
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "源员工", "department": "增长",
        "advanced_config": _cfg(memory={
            "private": True, "department_shared": True,
            "space_knowledge": False, "company_knowledge": False},
            budget={"soft_limit_usd": 0.01, "warn_at_ratio": 0.8})})
    assert r.status_code == 201, r.text
    src = r.json()["bot"]
    r = client.post("/v1/workbench/bots", headers=h, json={
        "name": "读者员工", "department": "增长"})
    reader = r.json()["bot"]
    r = client.post(f"/v1/workbench/bots/{src['id']}/memory", headers=h,
                    json={"text": "增长部周会改到周三"})
    assert r.status_code == 201, r.text
    r = client.get(f"/v1/workbench/bots/{reader['id']}/memory/shared",
                   headers=h, params={"q": "增长部周会"})
    assert r.status_code == 200, r.text
    assert [e["source_bot_id"] for e in r.json()["entries"]] == [src["id"]]
    # 预算状态端点：无用量时 ok 且不中断
    r = client.get(f"/v1/workbench/bots/{src['id']}/budget-status", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["blocks_work"] is False
    # delegate 网关面已随遗留清理批5 删除（Hughes 批准）：404；
    # 进程内 delegate_subtask 判定由上方用例继续钉住。
    r = client.patch(f"/v1/workbench/bots/{reader['id']}", headers=h, json={
        "advanced_config": _cfg(collaboration={
            "mode": "none", "peer_agent_ids": [],
            "notifications": {"completed": True, "blocked": True,
                              "approval": True, "budget": True}})})
    assert r.status_code == 200, r.text
    r = client.post("/v1/a2b/delegate", headers=h, json={
        "from_bot": src["id"], "to_bot": reader["id"], "title": "帮忙查数据"})
    assert r.status_code == 404, r.text
