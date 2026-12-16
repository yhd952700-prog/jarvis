import pytest
from src.company_space import CompanySpaceStore, IsolationError

@pytest.fixture()
def store(tmp_path):
    s = CompanySpaceStore(tmp_path/"cs.db"); yield s; s.close()

def test_company_auto_space_unique(store):
    a = store.create_company("公司A","hughes")
    assert a["space_id"] and store.space_of_company(a["company_id"]) == a["space_id"]
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute("INSERT INTO company_spaces VALUES('sp-x',?,?,0)",(a["company_id"],"dup"))

def test_two_companies_isolated(store):
    a = store.create_company("公司A","hughes"); b = store.create_company("公司B","hughes")
    assert a["space_id"] != b["space_id"]
    store.bind_bot("bot-a", a["company_id"], "市场部")
    store.bind_bot("bot-b", b["company_id"], "财务部")
    store.add_record(a["space_id"],"chat","A的秘密","bot-a")
    store.add_record(b["space_id"],"task","B的任务","bot-b")
    assert [r["payload"] for r in store.records(a["space_id"])] == ["A的秘密"]
    assert [r["payload"] for r in store.records(b["space_id"])] == ["B的任务"]
    assert [x["bot_id"] for x in store.bots_in_space(a["space_id"])] == ["bot-a"]

def test_cross_space_tamper_rejected(store):
    a = store.create_company("公司A","hughes"); b = store.create_company("公司B","hughes")
    store.bind_bot("bot-a", a["company_id"])
    with pytest.raises(IsolationError):
        store.assert_bot_in_space("bot-a", b["space_id"])
    with pytest.raises(IsolationError):
        store.add_record(b["space_id"],"chat","越权写入","bot-a")
    with pytest.raises(IsolationError):
        store.bind_bot("bot-x","co-nonexistent")

def test_restart_persistence(tmp_path):
    p = tmp_path/"cs.db"
    s = CompanySpaceStore(p); a = s.create_company("公司A","hughes")
    s.bind_bot("bot-a", a["company_id"]); s.add_record(a["space_id"],"chat","保留","bot-a"); s.close()
    s2 = CompanySpaceStore(p)
    assert s2.list_companies("hughes")[0]["name"] == "公司A"
    assert s2.records(a["space_id"])[0]["payload"] == "保留"
    assert s2.audit(a["space_id"])
    s2.close()
