"""Member residual guards (member-check 2026-12-27).

Squad members (src/team/store.py) + gateway projection + ai
team_store members: containers must never str()-ride into storage
or the frontend, ``active="false"`` must never read enabled,
garbage ids/owners must not crash sqlite binding, and legacy
garbage rows are skipped fail-closed (never rewritten).
"""
import sqlite3

import pytest

SECRET = {"api_key": "SECRET123"}


def _squad(tmp_path):
    from src.team.store import SquadTaskStore

    return SquadTaskStore(str(tmp_path / "t.db"))


def test_squad_create_judged(tmp_path):
    store = _squad(tmp_path)
    for owner, kind, name in [
        (SECRET, "research", "Bob"),
        ("alice", SECRET, "Bob"),
        ("alice", "research", ["Bob"]),
        ("alice", "research", "x" * 100000),
        ("", "research", "Bob"),
        ("alice", "", "Bob"),
    ]:
        with pytest.raises(ValueError) as exc:
            store.create_member(owner, kind, name)
        assert "SECRET123" not in str(exc.value)
    with pytest.raises(ValueError):
        store.create_member("alice", "research", "Bob", model_id=SECRET)
    with pytest.raises(ValueError):
        store.create_member("alice", "research", "Bob", agent_id=SECRET)
    assert store.list_members("alice") == []
    member = store.create_member(" alice ", " research ", " Bob ")
    assert member["owner"] == "alice"
    assert member["kind"] == "research" and member["name"] == "Bob"
    assert member["active"] == 1


def test_squad_update_active_and_fields_judged(tmp_path):
    store = _squad(tmp_path)
    member = store.create_member("alice", "files", "Carol")
    mid = member["member_id"]
    with pytest.raises(ValueError):
        store.update_member(mid, "alice", active="false")
    with pytest.raises(ValueError):
        store.update_member(mid, "alice", name=SECRET)
    with pytest.raises(ValueError):
        store.update_member(mid, "alice", model_id=SECRET)
    assert store.get_member(mid, "alice")["active"] == 1
    assert store.get_member(mid, "alice")["name"] == "Carol"
    off = store.update_member(mid, "alice", active=False)
    assert off["active"] == 0
    on = store.update_member(mid, "alice", active=1)
    assert on["active"] == 1


def test_squad_reads_garbage_no_crash(tmp_path):
    store = _squad(tmp_path)
    assert store.get_member(SECRET, "alice") is None
    assert store.get_member("member-x", SECRET) is None
    assert store.get_member_by_kind(SECRET, SECRET) is None
    assert store.get_member_by_agent_id(SECRET, SECRET) is None
    assert store.list_members(SECRET) == []
    assert store.ensure_member_for_kind(SECRET, "research") is None
    assert store.ensure_member_for_kind("alice", SECRET) is None
    assert store.update_member(SECRET, "alice", name="X") is None


def test_squad_legacy_garbage_rows_skipped(tmp_path):
    store = _squad(tmp_path)
    good = store.create_member("alice", "research", "Good")
    conn = sqlite3.connect(str(tmp_path / "t.db"))
    conn.execute(
        "INSERT INTO team_members VALUES (?,?,?,?,?,?,?,?,?)",
        ("member-bad", "alice", "research", "Bad", "", None,
         "false", float("inf"), "garbage"))
    conn.execute(
        "INSERT INTO team_members VALUES (?,?,?,?,?,?,?,?,?)",
        ("member-bad2", "alice", 123, b"\x00blob", "", 456,
         2, -5, 1e18))
    conn.commit()
    conn.close()
    rows = store.list_members("alice")
    assert [r["member_id"] for r in rows] == [good["member_id"]]
    assert store.get_member("member-bad", "alice") is None


def test_public_member_projection_judged():
    from src.gateway.team import _public_member

    out = _public_member({
        "member_id": SECRET, "kind": ["k"], "name": SECRET,
        "model_id": SECRET, "active": "false",
        "created_at": float("inf"), "updated_at": "x"})
    assert "SECRET123" not in repr(out)
    assert out["active"] is False
    assert out["model_id"] is None
    assert out["created_at"] == 0.0 and out["updated_at"] == 0.0
    assert _public_member("abc")["active"] is False
    good = _public_member({
        "member_id": "member-1", "kind": "research", "name": "Bob",
        "model_id": "m1", "active": 1,
        "created_at": 1700000000.0, "updated_at": 1700000001.0})
    assert good["active"] is True and good["name"] == "Bob"


def _ai_store(tmp_path):
    from src.ai.team_store import TeamStore

    return TeamStore(str(tmp_path / "team.db"),
                     ledger_path=str(tmp_path / "ledger.db"))


def test_ai_member_write_judged(tmp_path):
    store = _ai_store(tmp_path)
    with pytest.raises(ValueError) as exc:
        store.ensure_member(SECRET)
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(ValueError):
        store.ensure_member("researcher", agent_id=SECRET)
    member = store.ensure_member("researcher")
    assert member["role"] == "researcher"
    with pytest.raises(KeyError):
        store.get_member(SECRET)
    with pytest.raises(ValueError):
        store.set_member_model("researcher", model_config_id=SECRET)
    with pytest.raises(ValueError):
        store.set_member_model(
            "researcher",
            model_base_url="https://user:pass@evil.example/x")
    with pytest.raises(ValueError):
        store.set_member_model("researcher", model_name="y" * 100000)
    ok = store.set_member_model(
        "researcher", model_config_id="cfg1",
        model_provider="deepseek", model_name="deepseek-chat",
        model_base_url="https://api.deepseek.com")
    assert ok["model_name"] == "deepseek-chat"


def test_ai_member_legacy_garbage_rows(tmp_path):
    store = _ai_store(tmp_path)
    store.ensure_member("researcher")
    conn = sqlite3.connect(str(tmp_path / "team.db"), timeout=5)
    conn.execute(
        "INSERT OR REPLACE INTO team_members"
        " (role, agent_id, display_name, status,"
        "  consecutive_failures, escalated, updated_at)"
        " VALUES (?,?,?,?,?,?,?)",
        ("hacker", "a1", "Hacker", "weird", "many", "false",
         float("inf")))
    conn.execute(
        "UPDATE team_members SET status=?, consecutive_failures=?,"
        " escalated=?, updated_at=? WHERE role='researcher'",
        ("bogus", -3, "false", "garbage"))
    conn.commit()
    conn.close()
    rows = store.list_members()
    assert [r["role"] for r in rows] == ["researcher"]
    row = rows[0]
    assert row["status"] == "idle"
    assert row["consecutive_failures"] == 0
    assert row["escalated"] is False
    assert row["updated_at"] == 0.0
