"""Owner approval gate: negative controls prove unapproved blocked."""
import importlib.util
import pathlib
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


oa = load("owner_approval")


@pytest.fixture()
def conn(tmp_path):
    c = oa.connect(str(tmp_path / "approvals.db"))
    oa.init(c)
    return c


def test_twelve_items_fixed_statuses(conn):
    items = oa.list_items(conn)
    assert [i["id"] for i in items] == list(range(1, 13))
    assert [i["status"] for i in items] == [
        "等待证据", "等待证据"] + ["尚未到审批阶段"] * 6 + [
        "已拒绝", "等待主人决定", "已拒绝", "尚未到审批阶段"]
    assert all(i["status"] in oa.STATUSES for i in items)


def test_unapproved_restricted_blocked(conn):
    for text in ("merge recovery branch to main", "正式后端切换",
                 "正式发布 Release", "切换质量门 ty gate switch",
                 "switch ty to gate", "批量安装技能 SDK"):
        result = oa.check(conn, text)
        assert result["allowed"] is False, text


def test_ordinary_work_allowed(conn):
    for text in ("fix CI shard failure", "SBOM batch28 winner faces",
                 "push recovery branch", "database PG verification"):
        assert oa.check(conn, text)["allowed"] is True, text


def test_approved_then_allowed_and_audited(conn):
    assert oa.check(conn, "merge to main")["allowed"] is False
    oa.transition(conn, 1, "已批准", basis="Hughes said 1 approved",
                  evidence="CI run 123 + QG report", actor="controller",
                  decision="1批准")
    assert oa.check(conn, "merge to main")["allowed"] is True
    kinds = [r[0] for r in conn.execute(
        "SELECT kind FROM approval_events WHERE item_id=1 ORDER BY seq")]
    assert kinds == ["init", "blocked", "transition"]


def test_events_append_only(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE approval_events SET kind='x'")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM approval_events")


def test_invalid_status_and_missing_basis_rejected(conn):
    with pytest.raises(ValueError):
        oa.transition(conn, 1, "大概批准", "b", "e", "a")
    with pytest.raises(ValueError):
        oa.transition(conn, 1, "已批准", "", "e", "a")


def test_scheduler_claim_blocks_restricted_task(tmp_path):
    sched = load("autonomous_scheduler")
    conn = sched.connect(str(tmp_path / "tasks.db"))
    sched.seed(conn)
    # Inject a restricted task at top priority for ci route.
    conn.execute(
        "INSERT INTO tasks(id,title,route,priority,goal,acceptance,"
        "resource,pool,created_at,updated_at) VALUES "
        "('ci-restricted','merge recovery to main','ci',0,'merge to main',"
        "'done','light','route',0,0)")
    task = sched.claim(conn, "ci", "worker-x")
    assert task is None or task["id"] != "ci-restricted"
    kinds = [r[0] for r in conn.execute(
        "SELECT kind FROM events WHERE task_id='ci-restricted'")]
    assert "approval_blocked" in kinds
    row = conn.execute("SELECT status FROM tasks WHERE id='ci-restricted'"
                       ).fetchone()
    assert row[0] == "pending"
