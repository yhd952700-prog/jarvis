"""purge-check guards: garbage purge params/rows never widen deletion."""
import sqlite3
from datetime import datetime, timezone

import pytest

from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore


@pytest.fixture()
def svc(tmp_path):
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: True)


def _seed_claim(svc, cid, state="completed", terminal="", expires="2999-01-01"):
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(
        "INSERT INTO approval_claims(claim_id,request_id,agent_id,kind,"
        "state,claimed_at,expires_at,consumed_at,completed_at,finalized_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?)",
        (cid, "r" + cid, "bot", "vault", state, terminal, expires,
         terminal, terminal if state == "completed" else None,
         terminal if state == "finalized" else None))
    conn.commit(); conn.close()


def _seed_audit(svc, aid, ts):
    conn = sqlite3.connect(svc.store.db_path)
    conn.execute(
        "INSERT INTO audit_events(audit_event_id,ts,actor,kind)"
        " VALUES(?,?,?,?)", (aid, ts, "sys", "k"))
    conn.commit(); conn.close()


def test_negative_cap_never_deletes_fresh_terminal(svc):
    now = datetime.now(timezone.utc).isoformat()
    for i in range(3):
        _seed_claim(svc, f"c{i}", terminal=now)
    with pytest.raises(ValueError):
        svc.purge_terminal_claims(retention_days=3650, max_rows=-1)
    with pytest.raises(ValueError):
        svc.store.purge_terminal_claims(retention_days=3650, max_rows=-1)
    assert svc.store.count_terminal_claims() == 3


def test_garbage_max_rows_and_now_raise_valueerror(svc):
    for bad in ({"x": 1}, ["5"], True, 1.5, "5"):
        with pytest.raises(ValueError):
            svc.store.purge_terminal_claims(max_rows=bad)
        with pytest.raises(ValueError):
            svc.store.purge_audit_events(max_rows=bad)
    for bad in ("garbage", {"x": 1}, 123, ""):
        with pytest.raises(ValueError):
            svc.store.purge_terminal_claims(now=bad)
        with pytest.raises(ValueError):
            svc.store.purge_audit_events(now=bad)


def test_garbage_ts_rows_never_age_purged(svc):
    for i, ts in enumerate(["", "2020-13-45", "garbage"]):
        _seed_audit(svc, f"a{i}", ts)
        _seed_claim(svc, f"c{i}", terminal=ts)
    _seed_audit(svc, "old", "2020-01-01T00:00:00+00:00")
    _seed_claim(svc, "old", terminal="2020-01-01T00:00:00+00:00")
    audit = svc.store.purge_audit_events(retention_days=180, max_rows=None)
    assert [r["audit_event_id"] for r in audit["purged"]] == ["old"]
    claims = svc.store.purge_terminal_claims(retention_days=30, max_rows=None)
    assert [r["claim_id"] for r in claims] == ["old"]


def test_finalized_garbage_expires_not_terminal(svc):
    _seed_claim(svc, "f1", state="finalized",
                terminal="2020-01-01T00:00:00+00:00", expires="")
    assert svc.store.count_terminal_claims() == 0
    assert svc.store.count_expired_finalized() == 0
    assert svc.store.purge_terminal_claims(
        retention_days=0, max_rows=0) == []


def test_cap_counts_only_valid_terminal_rows(svc):
    now = datetime.now(timezone.utc).isoformat()
    _seed_claim(svc, "bad", terminal="")
    _seed_claim(svc, "good", terminal=now)
    # cap=1 with one valid row: garbage row must not push valid out
    assert svc.store.purge_terminal_claims(
        retention_days=3650, max_rows=1) == []


def test_backfill_audit_garbage_never_crashes_or_rides(svc):
    svc.record_backfill_backup_purge(
        [{"name": {"token": "sekret"}, "reason": ["x"]},
         "junk", None, {"name": "a.bak", "reason": "age"}],
        retention_days={"x": 1}, max_count="y")
    rows = svc.list_audit(limit=10)
    assert len(rows) == 1
    detail = str(rows[0])
    assert "sekret" not in detail
    svc.record_backfill_backup_purge("abc", 90, 5)  # bare string: no rows
    assert len(svc.list_audit(limit=10)) == 1
