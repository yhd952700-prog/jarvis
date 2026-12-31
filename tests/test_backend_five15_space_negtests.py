"""后端融合第十五批分片 A：Space 负测扩面（员工/聊天读面/跨设备快照）。

新面（避十四批 workflow 运行、十三批审批三面、十二批知识/记忆、
十一批 automation/routines/reminders、十批 inbox/meetings/tasks、
九批 connector/usage、八批 plugins/TeamOrchestrator/jarvis 写面）：
1. workbench 员工面只认 owner 子树、省略 space_id 无成员门——非
   root 祖先借下属 owner、被移出成员 owner 本人均可列/读/改/删/
   归档甲 Space 员工，群聊（成员员工同 Space）同病，自报成员
   bot_id 可把甲员工拉进自己群聊。
2. chat 读面（history/list/search/stats）省略 space_id 无实体门，
   自报正确 space_id 也不验 membership——被移出成员 owner 本人
   仍可读甲 Space 会话全文/标题/搜索 snippet 与计数。
3. cross-device snapshot 员工/会话集合按账号子树全集——祖先与
   被移出成员仍见甲 Space 员工名/会话标题与计数、版本哈希。
修法收敛 space_guard 单权威（entity_space_member_ok 实体门 +
viewer_visible_space_ids 列表/计数门）；中性 404/不可见零副作用，
root/成员/无 Space legacy 口径不回退。真实 CompanySpaceStore /
workbench store / conversation store / HTTP，无业务 Mock。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.ai.conversation_store as conv_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway.account_context import (
    AccountContext, require_account_principal,
    require_write_account_principal)
from src.gateway.chat import router as chat_router
from src.gateway.cross_device import router as cross_router
from src.gateway.workbench import router as workbench_router
from src.kernels.identity import _accounts
from src.workbench.store import _reset_workbench_store, get_workbench_store


def _ctx(principal, subtree, root=False):
    node = _accounts.AccountNode(
        principal=principal, parent_id=None if root else "boss",
        depth=0 if root else 1, root_id="boss")
    return AccountContext(principal=principal, node=node,
                          subtree=tuple(subtree))


BOSS = _ctx("boss", ["boss", "manager", "alice", "dave"], root=True)
MANAGER = _ctx("manager", ["manager", "alice"])
ALICE = _ctx("alice", ["alice"])
DAVE = _ctx("dave", ["dave"])


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    _reset_company_space_store()
    _reset_workbench_store()
    conv_module._conversation_store = None
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    store.add_member(company["space_id"], "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    store.bind_bot("bot-d", company["company_id"])
    wb = get_workbench_store()
    wb.create_bot("alice", {"id": "bot-a", "name": "甲公司机密员工",
                            "company_id": company["company_id"],
                            "space_id": company["space_id"]})
    wb.create_bot("dave", {"id": "bot-d", "name": "乙成员机密员工",
                           "company_id": company["company_id"],
                           "space_id": company["space_id"]})
    wb.create_bot("alice", {"id": "bot-legacy", "name": "无空间员工"})
    chat = wb.create_group_chat("alice", "甲公司机密群聊", ["bot-a"])
    conv = conv_module.get_conversation_store()
    conv.append_turn("jarvis-alice-workbench-bot-a", 1,
                     "甲公司机密问题甲", "甲公司机密回答甲",
                     owner_principal="alice")
    conv.append_turn("jarvis-dave-workbench-bot-d", 1,
                     "甲公司机密问题乙", "甲公司机密回答乙",
                     owner_principal="dave")
    conv.append_turn("jarvis-dave-default", 1,
                     "个人普通问题", "个人普通回答",
                     owner_principal="dave")
    conv.backfill_chat_session_space_ids()
    holder = {"ctx": BOSS}
    app = FastAPI()
    app.include_router(workbench_router)
    app.include_router(chat_router)
    app.include_router(cross_router)
    app.dependency_overrides[require_account_principal] = (
        lambda: holder["ctx"])
    app.dependency_overrides[require_write_account_principal] = (
        lambda: holder["ctx"])
    yield {"holder": holder, "client": TestClient(app),
           "space_id": company["space_id"], "store": store, "wb": wb,
           "group_chat_id": chat["id"]}
    conv_module._conversation_store = None
    _reset_company_space_store()
    _reset_workbench_store()


def _bot_ids(client):
    body = client.get("/v1/workbench/bots").json()
    return [b["id"] for b in body["bots"]], body["count"]


def test_workbench_bot_ancestor_and_removed_member_denied(env):
    c, holder = env["client"], env["holder"]
    # 祖先非成员：列表/计数/单查/改/删/归档全拒，legacy 员工沿
    # 账号子树口径仍可见（无 Space 不收窄）。
    holder["ctx"] = MANAGER
    ids, _count = _bot_ids(c)
    assert "bot-a" not in ids and "bot-legacy" in ids, ids
    assert "甲公司机密员工" not in c.get("/v1/workbench/bots").text
    assert c.get("/v1/workbench/bots/bot-a").status_code == 404
    assert c.patch("/v1/workbench/bots/bot-a",
                   json={"name": "篡改名"}).status_code == 404
    assert c.post("/v1/workbench/bots/bot-a/archive",
                  json={"confirm": True}).status_code == 404
    assert c.delete("/v1/workbench/bots/bot-a").status_code == 404
    bot = env["wb"].get_bot(["alice"], "bot-a")
    assert bot["name"] == "甲公司机密员工" and not bot.get("archived")
    # 群聊：列表/单查/改/删全拒；自报成员 bot_id 建群同形 404。
    assert "甲公司机密群聊" not in c.get(
        "/v1/workbench/group-chats").text
    gid = env["group_chat_id"]
    assert c.get(f"/v1/workbench/group-chats/{gid}").status_code == 404
    assert c.patch(f"/v1/workbench/group-chats/{gid}",
                   json={"name": "篡改群"}).status_code == 404
    assert c.delete(f"/v1/workbench/group-chats/{gid}").status_code == 404
    assert c.post("/v1/workbench/group-chats",
                  json={"name": "盗群", "member_bot_ids": ["bot-a"]}
                  ).status_code == 404
    assert env["wb"].get_group_chat(["alice"], gid)["name"] == "甲公司机密群聊"
    # 正对照：alice 成员、boss root 照常可见。
    holder["ctx"] = ALICE
    ids, _ = _bot_ids(c)
    assert "bot-a" in ids
    assert c.get("/v1/workbench/bots/bot-a").status_code == 200
    assert "甲公司机密群聊" in c.get("/v1/workbench/group-chats").text
    holder["ctx"] = BOSS
    ids, _ = _bot_ids(c)
    assert "bot-a" in ids and "bot-d" in ids
    # 被移出成员 owner 本人：员工与群聊自报成员均不绕门。
    holder["ctx"] = DAVE
    ids, _ = _bot_ids(c)
    assert "bot-d" in ids
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    ids, _ = _bot_ids(c)
    assert "bot-d" not in ids, ids
    assert c.get("/v1/workbench/bots/bot-d").status_code == 404
    assert c.patch("/v1/workbench/bots/bot-d",
                   json={"name": "篡改名"}).status_code == 404
    assert c.delete("/v1/workbench/bots/bot-d").status_code == 404
    assert c.post("/v1/workbench/group-chats",
                  json={"name": "盗群二", "member_bot_ids": ["bot-d"]}
                  ).status_code == 404
    assert env["wb"].get_bot(["dave"], "bot-d")["name"] == "乙成员机密员工"


def test_chat_read_removed_member_owner_denied(env):
    c, holder = env["client"], env["holder"]
    holder["ctx"] = DAVE
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-d"})
    assert "甲公司机密回答乙" in r.text, r.text
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    # 省略 space_id、自报正确 space_id、分页空历史口径全不泄漏。
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-d"})
    assert r.status_code == 404 and "甲公司机密" not in r.text, r.text
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-d",
                      "space_id": env["space_id"]})
    assert r.status_code == 404 and "甲公司机密" not in r.text, r.text
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-d", "limit": 10})
    assert "甲公司机密" not in r.text and r.json()["count"] == 0, r.text
    body = c.get("/v1/chat/sessions").json()
    assert "workbench-bot-d" not in body["sessions"], body
    assert body["total"] == len(body["sessions"])
    body = c.get("/v1/sessions/search",
                 params={"q": "甲公司机密"}).json()
    assert body["total"] == 0 and body["results"] == [], body
    assert c.get("/v1/chat/stats",
                 params={"session_id": "workbench-bot-d"}
                 ).status_code == 404
    # 个人无 Space 会话沿既有口径仍可读。
    r = c.get("/v1/chat/history", params={"session_id": "default"})
    assert "个人普通回答" in r.text, r.text
    # 正对照：alice 成员、boss root 读甲会话照常。
    holder["ctx"] = ALICE
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-a"})
    assert "甲公司机密回答甲" in r.text, r.text
    holder["ctx"] = BOSS
    r = c.get("/v1/chat/history",
              params={"session_id": "workbench-bot-a"})
    assert "甲公司机密回答甲" in r.text, r.text


def test_cross_device_snapshot_space_collections_gated(env):
    c, holder = env["client"], env["holder"]

    def snap():
        r = c.get("/v1/cross-device/snapshot")
        assert r.status_code == 200, r.text
        return r.json()["collections"]

    # 祖先非成员：员工/会话集合与计数不含甲 Space，legacy 员工在。
    holder["ctx"] = MANAGER
    cols = snap()
    emp_ids = [e["id"] for e in cols["employees"]["items"]]
    assert "bot-a" not in emp_ids and "bot-legacy" in emp_ids, emp_ids
    assert cols["employees"]["count"] == len(emp_ids)
    sess_ids = [s["session_id"]
                for s in cols["chat_sessions"]["items"]]
    assert not any("bot-a" in s for s in sess_ids), sess_ids
    assert "甲公司机密" not in str(cols)
    # 正对照：alice 成员、boss root 集合含甲员工/会话。
    holder["ctx"] = ALICE
    cols = snap()
    assert "bot-a" in [e["id"] for e in cols["employees"]["items"]]
    holder["ctx"] = BOSS
    cols = snap()
    assert "bot-a" in [e["id"] for e in cols["employees"]["items"]]
    # 被移出成员：本人甲员工/会话从快照消失，计数同步。
    holder["ctx"] = DAVE
    cols = snap()
    assert "bot-d" in [e["id"] for e in cols["employees"]["items"]]
    assert env["store"].remove_member(env["space_id"], "dave",
                                       actor="alice")
    cols = snap()
    emp_ids = [e["id"] for e in cols["employees"]["items"]]
    assert "bot-d" not in emp_ids, emp_ids
    assert cols["employees"]["count"] == len(emp_ids)
    sess_ids = [s["session_id"]
                for s in cols["chat_sessions"]["items"]]
    assert not any("bot-d" in s for s in sess_ids), sess_ids
    assert "甲公司机密" not in str(cols)
