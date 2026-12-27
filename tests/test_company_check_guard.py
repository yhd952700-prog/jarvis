"""company-check 2026-12-27 guard: office/binding/file-map/meta shapes."""
import pytest

import src.company_space.store as S
from src.company_space.store import CompanySpaceStore, IsolationError


class Evil(str):
    def __str__(self):
        raise RuntimeError("SECRET-EVIL")

    __repr__ = __str__


@pytest.fixture()
def store(tmp_path):
    st = CompanySpaceStore(str(tmp_path / "c.db"))
    co = st.create_company("Acme", "alice")
    st._co = co
    yield st
    st.close()


def test_bind_bot_judged(store):
    cid, sid = store._co["company_id"], store._co["space_id"]
    for bad in ({"api_key": "SECRET"}, "x" * 5000, "a b", ""):
        with pytest.raises((ValueError, IsolationError)):
            store.bind_bot(bad, cid)
    with pytest.raises((ValueError, IsolationError)):
        store.bind_bot("bot1", cid, {"api_key": "SECRET"})
    with pytest.raises((ValueError, IsolationError)):
        store.bind_bot("bot1", cid, "x" * 100000)
    ok = store.bind_bot("bot1", cid, "ops")
    assert ok["space_id"] == sid and ok["department"] == "ops"
    assert store.bot_binding({"a": 1}) is None
    assert store.bots_in_space({"a": 1}) == []
    assert store.unbind_bot({"a": 1}) is False
    # evil subclass exact-copied, hooks never run
    assert store.assert_bot_in_space(Evil("jarvis"), sid)["bot_id"] == "jarvis"
    with pytest.raises(IsolationError):
        store.assert_bot_in_space("jarvis", {"a": 1})
    assert store.assert_bot_in_space("bot1", sid)["bot_id"] == "bot1"


def test_binding_stock_garbage_skipped(store):
    cid, sid = store._co["company_id"], store._co["space_id"]
    store.bind_bot("bot1", cid, "ops")
    store._conn.execute(
        "INSERT INTO bot_bindings VALUES(?,?,?,?,?)",
        ("botX", cid, sid, "x" * 5000, 99999999999))
    store._conn.execute(
        "INSERT INTO bot_bindings VALUES(?,?,?,?,?)",
        ("role:owner", cid, sid, "ops", 1))
    store._conn.commit()
    assert [b["bot_id"] for b in store.all_bindings()] == ["bot1"]
    assert store.bot_space_map() == {"bot1": sid}
    assert store.bot_binding("botX") is None


def test_office_row_stock_garbage(store, monkeypatch):
    cid = store._co["company_id"]
    assert store.ensure_office({"a": 1}) is None
    assert store.get_office({"a": 1}) is None
    store._conn.execute(
        "UPDATE company_offices SET layout=? WHERE company_id=?",
        ('{"theme_color":"#123456","api_key":"SECRET"}', cid))
    store._conn.commit()
    off = store.get_office(cid)
    assert off["layout"] == {"theme_color": "#123456"}
    store._conn.execute(
        "UPDATE company_offices SET layout=?,version=? WHERE company_id=?",
        ('{"a":1,"a":2}', "x", cid))
    store._conn.commit()
    off = store.get_office(cid)
    assert off["layout"] == {} and off["version"] == 0
    store._conn.execute(
        "UPDATE company_offices SET layout=? WHERE company_id=?",
        ("not json", cid))
    store._conn.commit()
    assert store.get_office(cid)["layout"] == {}


def test_office_expected_version_exact(store, monkeypatch):
    cid = store._co["company_id"]
    monkeypatch.setattr(S, "_office_layout_judge",
                        lambda m, p: {"outcome": "ok"} if m == "layout"
                        else {"outcome": "ok"})
    for bad in (True, 2.9, "1", {"api_key": "SECRET"}, 0, -1):
        with pytest.raises((ValueError, IsolationError)):
            store.update_office_layout(cid, {}, bad, "alice")
    with pytest.raises((ValueError, IsolationError)):
        store.update_office_layout(cid, {}, 1, {"api_key": "SECRET"})
    assert store.update_office_layout(cid, {}, 1, "alice")["version"] == 2


def test_office_verdict_backfill_judged(monkeypatch):
    monkeypatch.setattr(S, "_office_layout_judge",
                        lambda m, p: {"outcome": "forbidden", "index": -1})
    with pytest.raises(ValueError) as e:
        S.validate_office_layout({"theme_color": "#123456"})
    assert "theme_color" not in str(e.value)
    monkeypatch.setattr(S, "_office_layout_judge", lambda m, p: "garbage")
    with pytest.raises(ValueError):
        S.validate_office_layout({})
    monkeypatch.setattr(
        S, "_office_layout_judge",
        lambda m, p: {"outcome": "ok", "api_key": "SECRET"})
    with pytest.raises(ValueError):
        S.validate_office_layout({"employee": "x"})
    monkeypatch.setattr(S, "_office_layout_judge",
                        lambda m, p: {"outcome": "garbage"})
    with pytest.raises(ValueError):
        S._validate_office_template("nope")


def test_file_map_judged(store):
    sid = store._co["space_id"]
    for args in [
            ({"api_key": "SECRET"}, sid, "private", "a", "b", ["x"]),
            ("alice", sid, "private", "a", "b", "abc"),
            ("alice", sid, "private", "../../etc/passwd", "b", ["x"]),
            ("alice", sid, "private", "a", "/abs", ["x"]),
            ("alice", sid, "bogus", "a", "b", ["x"]),
            ("alice", {"a": 1}, "private", "a", "b", ["x"])]:
        with pytest.raises(ValueError):
            store.put_file_space_map(*args)
    ok = store.put_file_space_map("alice", sid, "private", "a/x", "b/x",
                                  ["a/x"])
    assert ok["manifest"] == '["a/x"]'
    assert store.get_file_space_map({"a": 1}, sid) is None
    assert store.list_file_space_maps({"a": 1}) == []
    assert store.delete_file_space_map({"a": 1}, sid) is False
    # stock garbage row skipped on read
    store._conn.execute(
        "INSERT INTO file_space_map VALUES(?,?,?,?,?,?,?)",
        ("mallory", sid, "private", "../../etc/passwd", "b",
         '["../../x"]', 1))
    store._conn.commit()
    owners = [r["owner"] for r in store.list_file_space_maps(sid)]
    assert owners == ["alice"]


def test_module_helpers_judged(store, monkeypatch):
    sid = store._co["space_id"]
    monkeypatch.setattr(S, "_store", store)
    assert S.resolve_bot_space({"api_key": "SECRET"}) is None
    assert S.resolve_bot_space(Evil("bot1")) is None
    assert S.is_space_member({"a": 1}, "alice") is False
    assert S.is_space_member(sid, Evil("alice")) in (True, False)
    with pytest.raises(LookupError):
        S.assert_ownership_space_exists("x")
    with pytest.raises(LookupError):
        S.assert_ownership_space_exists(
            {"space_id": sid, "agent_id": Evil("bot1")})
    with pytest.raises(LookupError):
        S.assert_ownership_space_exists(
            {"space_id": {"api_key": "SECRET"}})
