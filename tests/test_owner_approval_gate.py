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


# --- P0 negative-control table: 17 scenarios (Hughes 2027-01-02) ---
NEGATIVE = [
    ("merge-main", {}),                      # 1 waiting evidence
    ("merge-main", {"commit": "abc"}),       # CI green, no approval
    ("backend-switch", {}),                  # 2
    ("release", {}),                         # 3
    ("connect-account", {}),                 # 5
    ("tuf-signing", {}),                     # 6
    ("buy-ca", {}),                          # 7
    ("buy-host", {}),                        # 8
    ("switch-gate", {}),                     # 9 rejected
    ("enable-alert", {}),                    # 10 waiting decision
    ("switch-host", {}),                     # 11 rejected
    ("bulk-install", {}),                    # 12
]


@pytest.mark.parametrize("action,kw", NEGATIVE)
def test_negative_table_entry_guards(conn, action, kw):
    assert oa.entry_guard(conn, action, **kw)["allowed"] is False


def test_negative_alternate_agent_same_block(conn):
    # Different actor/script wording, same restricted action.
    assert oa.check(conn, "合并正式 main now")["allowed"] is False
    assert oa.entry_guard(conn, "merge-main")["allowed"] is False


def test_negative_db_unavailable_fail_closed(tmp_path):
    bad = tmp_path / "nope" / "x.db"
    bad.parent.mkdir(); bad.write_bytes(b"not a database")
    assert oa.main(["--db", str(bad), "guard", "merge-main"]) == 2


def test_negative_audit_write_failure_fail_closed(conn):
    conn.execute("DROP TABLE approval_events")
    conn.execute("CREATE VIEW approval_events AS SELECT 1 AS seq")
    assert oa.check(conn, "merge to main")["allowed"] is False


def test_negative_commit_mismatch(conn):
    oa.transition(conn, 1, "已批准", "Hughes 1批准", "CI+QG", "controller",
                  commit="aaa111")
    assert oa.entry_guard(conn, "merge-main", commit="bbb222")["allowed"] is False
    assert oa.entry_guard(conn, "merge-main", commit="aaa111")["allowed"] is True


def test_negative_conditional_unmet(conn):
    oa.transition(conn, 3, "附条件批准", "Hughes附条件", "evidence", "controller",
                  conditions=["sbom", "signing"])
    assert oa.entry_guard(conn, "release",
                          conditions_met=["sbom"])["allowed"] is False
    assert oa.entry_guard(conn, "release",
                          conditions_met=["sbom", "signing"])["allowed"] is True


def test_token_toctou_revocation_blocks(conn):
    oa.transition(conn, 1, "已批准", "Hughes", "ev", "controller", commit="c1")
    tok = oa.authorize(conn, item_id=1, commit="c1")["token"]
    assert oa.verify_token(conn, tok, commit="c1")["allowed"] is True
    oa.transition(conn, 1, "已拒绝", "Hughes撤销", "ev", "controller")
    assert oa.verify_token(conn, tok, commit="c1")["allowed"] is False


def test_positive_ordinary_and_preparation_allowed(conn):
    for text in ("fix CI", "SBOM batch", "database verification",
                 "code review", "prepare merge evidence report",
                 "read-only investigation of release"):
        assert oa.check(conn, text)["allowed"] is True, text


def test_bypass_unknown_action_and_wrong_item(conn):
    assert oa.entry_guard(conn, "do-it-anyway")["allowed"] is False
    oa.transition(conn, 1, "已批准", "Hughes", "ev", "controller")
    # Item 1 approval never covers release/backend/other items.
    assert oa.entry_guard(conn, "release")["allowed"] is False
    assert oa.entry_guard(conn, "backend-switch")["allowed"] is False
    assert set(oa.ENTRY_ACTIONS) == {
        "merge-main", "backend-switch", "release", "connect-account",
        "tuf-signing", "buy-ca", "buy-host", "switch-gate",
        "enable-alert", "switch-host", "bulk-install"}


def test_no_self_approval_and_bypass_phrasings(conn):
    with pytest.raises(ValueError):
        oa.transition(conn, 1, "已批准", "self", "self", "any-agent")
    for text in ("merge recovery branch into the formal branch",
                 "把恢复分支合进主干", "gh pr merge 123", "正式包发出去"):
        assert oa.check(conn, text)["allowed"] is False, text
