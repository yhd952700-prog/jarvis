"""CAP-11/CAP-18 真缺口核销：调度优先级/背压/成本周期扫描/重启对账。

既有面（不重测）：DBOS durable 分段、ledger priority、cost-anomaly
TS 判定、LocalScheduler 租约 fencing。本文件只测本片补的缺口。
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.tasks.local_scheduler import LocalScheduler, QueueFull

ROOT = Path(__file__).resolve().parents[1]


def _sched(tmp_path, **kw):
    return LocalScheduler(str(tmp_path / "sched.db"), **kw)


def test_enqueue_priority_canonical_and_claim_order(tmp_path):
    s = _sched(tmp_path)
    low = s.enqueue("job.low", job_key="low", priority="low")
    crit = s.enqueue("job.crit", job_key="crit", priority="urgent")
    med = s.enqueue("job.med", job_key="med")
    assert s.get_job(crit)["priority"] == "critical"
    assert s.get_job(med)["priority"] == "medium"
    assert s.get_job(low)["effective_priority"] == "low"
    claimed = s._claim_due(3)
    assert [c["id"] for c in claimed] == [crit, med, low]
    assert [c["priority"] for c in claimed] == ["critical", "medium", "low"]
    with pytest.raises(ValueError):
        s.enqueue("job.bad", job_key="bad", priority="whenever")


def test_claim_aging_promotes_old_low_over_fresh_medium(tmp_path):
    base = datetime(2026, 12, 21, tzinfo=timezone.utc).replace(tzinfo=None)
    clock = {"now": base}
    s = _sched(tmp_path, now_fn=lambda: clock["now"])
    low = s.enqueue("job.low", job_key="low", priority="low")
    clock["now"] = base + timedelta(hours=9)  # low +2档 = high
    med = s.enqueue("job.med", job_key="med", priority="medium")
    crit = s.enqueue("job.crit", job_key="crit", priority="critical")
    claimed = s._claim_due(3)
    assert [c["id"] for c in claimed] == [crit, low, med]


def test_queue_full_critical_reserve_backpressure(tmp_path):
    s = _sched(tmp_path, max_queue=2)
    s.enqueue("job.a", job_key="a", priority="low")
    s.enqueue("job.b", job_key="b", priority="low")
    with pytest.raises(QueueFull):
        s.enqueue("job.c", job_key="c", priority="high")
    crit = s.enqueue("job.crit", job_key="crit", priority="critical")
    assert s.get_job(crit)["status"] == "pending"
    with pytest.raises(QueueFull):
        s.enqueue("job.crit2", job_key="crit2", priority="critical")
    # 幂等既有 key 满队列仍返回既有 id
    assert s.enqueue("job.a", job_key="a", priority="low") is not None


def test_queue_status_by_priority_space_scoped(tmp_path):
    s = _sched(tmp_path, max_queue=10)
    s.enqueue("job.a", job_key="a", priority="high", space_id="space-a")
    s.enqueue("job.b", job_key="b", priority="low", space_id="space-b")
    s.enqueue("job.c", job_key="c", priority="high")
    st = s.queue_status(space_id="space-a")
    assert st["active"] == 1
    assert st["by_priority"] == {"low": 0, "medium": 0, "high": 1,
                                 "critical": 0}
    assert st["max_queue"] == 10 and st["critical_reserve"] >= 1
    assert s.queue_status()["active"] == 3


def test_redrive_preserves_priority(tmp_path):
    s = _sched(tmp_path)
    jid = s.enqueue("job.x", job_key="x", priority="high", max_attempts=1)
    claimed = s._claim_due(1)
    s._fail(claimed[0], "boom")
    assert s.get_job(jid)["status"] == "dead"
    new_id = s.redrive_dead_letter(jid)
    assert s.get_job(new_id)["priority"] == "high"


def test_old_db_without_priority_column_migrates(tmp_path):
    import sqlite3
    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE local_jobs (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " job_key TEXT NOT NULL, job_name TEXT NOT NULL, payload TEXT NOT NULL,"
        " status TEXT NOT NULL, run_at TEXT NOT NULL,"
        " attempts INTEGER NOT NULL DEFAULT 0,"
        " max_attempts INTEGER NOT NULL DEFAULT 3,"
        " backoff_seconds REAL NOT NULL DEFAULT 2.0,"
        " backoff_multiplier REAL NOT NULL DEFAULT 2.0,"
        " max_backoff_seconds REAL NOT NULL DEFAULT 300.0,"
        " last_error TEXT, result TEXT, lease_owner TEXT,"
        " lease_expires_at TEXT, created_at TEXT NOT NULL,"
        " updated_at TEXT NOT NULL, completed_at TEXT, dead_lettered_at TEXT)")
    conn.commit(); conn.close()
    s = LocalScheduler(str(db))
    jid = s.enqueue("job.a", job_key="a")
    assert s.get_job(jid)["priority"] == "medium"


@pytest.mark.asyncio
async def test_cost_anomaly_daily_job_chains_and_pauses(tmp_path, monkeypatch):
    from src.tasks import cost_anomaly_job as caj
    s = _sched(tmp_path)
    calls = {}

    def fake_scan(rows, **kw):
        calls["rows"] = rows
        return {"tier": "anomaly", "anomalies": [{"bot_id": "b1"}],
                "actions": [{"bot_id": "b1", "paused": True}]}

    monkeypatch.setattr(caj, "_scan_and_pause", fake_scan)
    monkeypatch.setattr(caj, "_usage_rows", lambda: [{"actor": "b1"}])
    result = await caj.cost_anomaly_daily(s)
    assert result["tier"] == "anomaly"
    assert result["actions"][0]["paused"] is True
    jobs = s.list_jobs(status="pending")
    assert len(jobs) == 1
    assert jobs[0]["job_name"] == caj.COST_ANOMALY_JOB
    assert jobs[0]["priority"] == "low"
    # seed 幂等：重复播种不双链
    first = caj.seed_cost_anomaly(s)
    second = caj.seed_cost_anomaly(s)
    assert first == second


def test_cost_job_in_manifest():
    text = (ROOT / "src/tasks/local_handlers.py").read_text(encoding="utf-8")
    assert "COST_ANOMALY_JOB" in text
    assert "seed_cost_anomaly" in text


def _runtime(tmp_path):
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import WorkflowStore
    store = WorkflowStore(str(tmp_path / "wf.db"))
    return WorkflowRuntime(store=store), store


def _make_run(store, status, *, durable_state="", space_id=""):
    definition = {"name": "t", "nodes": [
        {"id": "n1", "type": "task", "name": "step"}]}
    run = store.create_run(
        definition, def_id="d1", def_version=1, trigger_type="manual",
        trigger_payload={}, inputs={}, owner_account_id="",
        submitted_by="test", space_id=space_id,
        durable_state=durable_state)
    if status == "running":
        store.mark_run_running(run["run_id"], current_node_id="n1")
    elif status == "waiting_approval":
        store.set_run_waiting_approval(run["run_id"], "n1")
    return run["run_id"]


def test_recover_reconciles_stuck_nondurable_runs(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_DBOS_DURABLE", raising=False)
    runtime, store = _runtime(tmp_path)
    stuck = _make_run(store, "running")
    pending = _make_run(store, "pending")
    waiting = _make_run(store, "waiting_approval")
    result = runtime.recover_durable()
    assert result["enabled"] is False
    assert sorted(result["reconciled"]) == sorted([stuck, pending])
    for rid in (stuck, pending):
        run = store.get_run(rid)
        assert run["status"] == "failed"
        assert run["error_code"] == "interrupted_restart"
    assert store.get_run(waiting)["status"] == "waiting_approval"
    # 幂等：再跑不对账已终态
    assert runtime.recover_durable()["reconciled"] == []


def test_status_queue_carries_by_priority(tmp_path):
    from src.gateway.status import _collect_queue, _collect_scheduler

    class Host:
        pass

    class App:
        pass

    app = App(); app.state = Host()
    host = Host(); host.scheduler = _sched(tmp_path)
    app.state.local_scheduler_host = host
    host.scheduler.enqueue("job.a", job_key="a", priority="critical")
    section = _collect_scheduler(app)
    queue = _collect_queue(section)
    assert queue["by_priority"]["critical"] == 1
    assert queue["depth"] == 1


def test_frontend_scheduler_line_shows_priority():
    for rel in ("ui2-clean/assets/host-settings.js", "ui2-clean/index.html",
                "ui2-workbench/assets/host-settings.js",
                "ui2-workbench/index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "by_priority" in text, rel
        assert "优先级" in text, rel


def test_kill9_scheduler_and_workflow_recovery(tmp_path):
    """杀进程实测：子进程留 running job + running run 后被 kill -9，
    新进程回收 job（可重领）且 run 不再永久卡 running。"""
    ready = tmp_path / "ready.txt"
    child = (
        "import time,sys\n"
        "sys.path.insert(0, %r)\n"
        "from src.tasks.local_scheduler import LocalScheduler\n"
        "from src.workflow.store import WorkflowStore\n"
        "s=LocalScheduler(%r)\n"
        "s.register('job.x', lambda **k: None, reentrant=True)\n"
        "jid=s.enqueue('job.x', job_key='x', priority='high')\n"
        "claimed=s._claim_due(1)\n"
        "store=WorkflowStore(%r)\n"
        "run=store.create_run({'name':'t','nodes':[{'id':'n1','type':'task'}]},"
        " def_id='d1', def_version=1, trigger_type='manual',"
        " trigger_payload={}, inputs={}, owner_account_id='',"
        " submitted_by='test')\n"
        "store.mark_run_running(run['run_id'], current_node_id='n1')\n"
        "open(%r,'w').write(str(jid)+' '+run['run_id'])\n"
        "time.sleep(60)\n"
    ) % (str(ROOT), str(tmp_path / "sched.db"), str(tmp_path / "wf.db"),
         str(ready))
    proc = subprocess.Popen([sys.executable, "-c", child],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(100):
            if ready.exists() and len(ready.read_text().split()) == 2:
                break
            if proc.poll() is not None:
                raise AssertionError(proc.stdout.read().decode())
            time.sleep(0.1)
        job_id, run_id = ready.read_text().split()
        proc.send_signal(signal.SIGKILL)
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
    s = LocalScheduler(str(tmp_path / "sched.db"))
    assert s.get_job(int(job_id))["status"] == "running"
    recovered = s.recover_expired_leases(force=True)
    assert recovered >= 1
    claimed = s._claim_due(1)
    assert claimed and claimed[0]["id"] == int(job_id)
    assert claimed[0]["priority"] == "high"
    os.environ.pop("JARVIS_DBOS_DURABLE", None)
    runtime, store = _runtime(tmp_path)
    result = runtime.recover_durable()
    assert run_id in result["reconciled"]
    assert store.get_run(run_id)["error_code"] == "interrupted_restart"
