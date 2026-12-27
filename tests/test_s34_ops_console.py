"""S3-4 OPS line tests: layer-0, fleet/inbox/cost/routing, control,
A2 alerts, A3 drilldown/export, A4 takeover, A5 lock, replay,
daily summary, token efficiency, owner-cleanliness, gateway auth."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import ops_console as ops
from src.ai.ops_console import OpsStateStore


@pytest.fixture()
def store(tmp_path):
    return OpsStateStore(tmp_path / "ops.json")


ROWS = [
    {"actor": "bot-a", "model": "m1", "key_id": "k1", "session_id": "task-1",
     "correlation_id": "task-1", "route_grade": "light", "created_at": "2026-11-22T09:00:00+00:00",
     "tokens_in": 100, "tokens_out": 50, "total_tokens": 150, "cost": 0.30, "estimated": 0,
     "pricing_status": "priced"},
    {"actor": "bot-a", "model": "m1", "key_id": "k1", "session_id": "task-2",
     "correlation_id": "task-2", "route_grade": "light", "created_at": "2026-11-22T10:00:00+00:00",
     "tokens_in": 200, "tokens_out": 100, "total_tokens": 300, "cost": 0.60, "estimated": 0,
     "pricing_status": "priced"},
    {"actor": "bot-b", "model": "m2", "key_id": "k2", "session_id": "task-3",
     "correlation_id": "task-3", "route_grade": "hard", "created_at": "2026-11-21T10:00:00+00:00",
     "tokens_in": 5000, "tokens_out": 5000, "total_tokens": 10000, "cost": None, "estimated": 1,
     "pricing_status": "unknown"},
]

PENDING = {
    "workflow": [{"id": "w1", "title": "Approve post", "bot_id": "bot-a"}],
    "gate": [{"id": "g1", "title": "Gate item", "bot_id": "bot-b"}],
    "probation": [{"id": "g1", "title": "Gate item", "bot_id": "bot-b"}],
}


def _events():
    ts = datetime(2026, 11, 22, 12, 0, tzinfo=timezone.utc).timestamp()
    return [
        {"event_type": "task.done", "outcome": "success", "timestamp": ts,
         "correlation_id": "task-1", "principal_id": "bot-a"},
        {"event_type": "task.done2", "outcome": "success", "timestamp": ts + 1,
         "correlation_id": "task-1", "principal_id": "bot-a"},
        {"event_type": "state_change", "outcome": "success", "timestamp": ts,
         "correlation_id": "task-1", "principal_id": "bot-a"},
    ]


# 1 layer-0 -----------------------------------------------------------------

def test_layer0_exactly_four_keys():
    payload = ops.layer0(
        pump_status={"counts": {"running": 3}},
        usage_rows=ROWS, pending=PENDING, audit_events=_events(),
        day=date(2026, 11, 22))
    assert set(payload.keys()) == {"running_bots", "today_outputs", "today_tokens", "pending_approvals"}
    assert payload["running_bots"] == 3
    assert payload["today_tokens"] == 450
    assert payload["pending_approvals"] == 2
    assert payload["today_outputs"] == 2


def test_owner_cleanliness_forbidden_keys_absent():
    payload = ops.layer0(pump_status={"counts": {"running": 0}}, usage_rows=[],
                         pending={"workflow": [], "gate": []}, audit_events=[])
    for key in ops.FORBIDDEN_OWNER_KEYS:
        assert key not in payload
    ops.assert_owner_clean(payload)
    with pytest.raises(ValueError):
        ops.assert_owner_clean({"nested": [{"latency_ms": 12}]})


# 2 fleet / inbox / unit cost / routing --------------------------------------

def test_fleet_includes_probation(store):
    bots = [{"bot_id": "bot-a", "name": "A",
             "probation": {"state": "probation", "level": 0, "pending": {}}}]
    view = ops.fleet_view(bots=bots, pump_status={"pumps": {"bot-a": {"state": "running"}}}, store=store)
    assert view["bots"][0]["probation_state"] == "probation"
    assert view["bots"][0]["state"] == "running"


def test_inbox_aggregates_and_dedupes():
    view = ops.inbox_view(pending=PENDING)
    kinds = {item["kind"] for item in view["items"]}
    assert "workflow" in kinds and ("gate" in kinds or "probation" in kinds)
    ids = [item["id"] for item in view["items"]]
    assert ids.count("g1") == 1
    assert view["read_only"] is True


def test_unit_cost_unknown_cost_not_zero():
    view = ops.unit_cost_view(usage_rows=ROWS)
    by_bot = {item["bot_id"]: item for item in view["items"]}
    assert by_bot["bot-a"]["cost_per_output"] == pytest.approx(0.45)
    assert by_bot["bot-b"]["cost"] is None  # unknown pricing, never 0


def test_routing_view_strips_key_material():
    statuses = [{"id": "c1", "name": "Main", "provider": "openai", "model": "gpt",
                 "enabled": True, "key_present": True, "validity": "valid",
                 "limit_status": "active", "spend_cap": 10.0, "last_used_at": None,
                 "api_key": "sk-should-never-appear", "api_key_masked": "sk-...1234"}]
    view = ops.routing_view(key_statuses=statuses, router_enabled=True)
    blob = json.dumps(view)
    assert "sk-should-never-appear" not in blob and "1234" not in blob
    assert "api_key" not in blob
    assert view["keys"][0]["validity"] == "valid"


# control --------------------------------------------------------------------

def test_control_pause_blocks_dispatch_and_audits(store, monkeypatch):
    calls = []
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: calls.append((a, k)))
    result = ops.control_bot("bot-a", "pause", store=store, pumps={})
    assert result["paused"] is True
    assert store.is_dispatch_blocked("bot-a")
    assert calls and calls[0][0][0] == "ops.control.pause"
    ops.control_bot("bot-a", "resume", store=store, pumps={})
    assert not store.is_dispatch_blocked("bot-a")


def test_control_unknown_action_rejected(store):
    with pytest.raises(ValueError):
        ops.control_bot("bot-a", "explode", store=store, pumps={})


# A2 -------------------------------------------------------------------------

def test_balance_alert_threshold_and_no_recharge(store):
    store.set_balance_config("openai", alert_ratio=0.8, spend_cap=100.0)
    view = ops.balance_alerts(store=store, spends={"openai": {"cost": 90.0, "cost_complete": True}})
    item = view["items"][0]
    assert item["alert"] is True and view["alerting"] == 1
    assert item["auto_recharge"] is False and item["auto_recharge_executed"] is False
    store.set_balance_config("openai", auto_recharge=True)
    assert store.balance_config("openai")["auto_recharge"] is True


# A3 -------------------------------------------------------------------------

def test_drilldown_filters_and_export():
    view = ops.drilldown(usage_rows=ROWS, bot="bot-a", model="m1", key_id="k1")
    assert view["count"] == 2 and view["total_tokens"] == 450
    assert ops.drilldown(usage_rows=ROWS, task="task-3")["count"] == 1
    assert ops.drilldown(usage_rows=ROWS, since="2026-11-22")["count"] == 2
    csv_out = ops.export_drilldown("csv", usage_rows=ROWS, bot="bot-a")
    assert csv_out["format"] == "csv" and "bot-a" in csv_out["content"]
    json_out = ops.export_drilldown("json", usage_rows=ROWS)
    assert json.loads(json_out["content"])["count"] == 3


# A4 + replay -----------------------------------------------------------------

def test_takeover_blocks_dispatch_release_restores(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    ops.takeover_bot("bot-a", store=store)
    assert store.is_dispatch_blocked("bot-a")
    observed = ops.observe_bot("bot-a", pump_status={"pumps": {}}, audit_events=[], store=store)
    assert observed["dispatch_blocked"] is True and observed["mode"] == "live"
    ops.release_bot("bot-a", store=store)
    assert not store.is_dispatch_blocked("bot-a")


def test_replay_is_readonly_and_ordered():
    view = ops.replay_task("task-1", audit_events=list(reversed(_events())))
    assert view["read_only"] is True and view["mode"] == "replay"
    assert [s["step"] for s in view["steps"]] == [1, 2, 3]


# A5 -------------------------------------------------------------------------

def test_lock_password_hash_unlock_flow(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    # 批3：种子旧独立锁密码哈希，解锁走迁移路径并清除
    import hashlib, secrets as _secrets
    _salt = _secrets.token_hex(16)
    _digest = hashlib.pbkdf2_hmac("sha256", b"hunter2x", bytes.fromhex(_salt), 120_000).hex()
    store._mutate(lambda d: d.update({"lock": {"salt": _salt, "hash": _digest, "locked": False}}))
    raw = (store.path).read_text(encoding="utf-8")
    assert "hunter2x" not in raw  # only the hash is stored
    status = ops.lock_status(store=store)
    assert status["password_set"] is True
    assert status["fingerprint_enrolled"] is False
    assert status["fingerprint_hook"] == "platform_hook_only_not_connected"
    ops.lock_console(store=store)
    assert ops.lock_status(store=store)["locked"] is True
    with pytest.raises(PermissionError):
        ops.unlock_console("wrong", store=store)
    ops.unlock_console("hunter2x", store=store)
    assert ops.lock_status(store=store)["locked"] is False
    assert ops.lock_status(store=store)["password_set"] is False  # 旧哈希已清


# token efficiency -------------------------------------------------------------

def test_weekly_report_and_ranking_suggestions():
    report = ops.weekly_token_report(usage_rows=ROWS, week_end=date(2026, 11, 22))
    assert report["total_tokens"] == 10450
    assert report["by_bot"][0]["name"] == "bot-b"
    ranking = ops.bot_ranking(usage_rows=ROWS)
    assert ranking["automatic_action_taken"] is False
    assert ranking["suggestions"] and ranking["suggestions"][0]["bot_id"] == "bot-b"
    assert ranking["suggestions"][0]["automatic_action_taken"] is False


def test_batch_merger_single_call_for_many():
    calls = []

    def caller(prompts):
        calls.append(list(prompts))
        return [p.upper() for p in prompts]

    merger = ops.BatchMerger(caller, max_batch=3)
    assert merger.add("a") is None and merger.add("b") is None
    out = merger.add("c")
    assert out == ["A", "B", "C"] and len(calls) == 1 and merger.calls_made == 1
    merger.add("d")
    assert merger.flush() == ["D"] and merger.calls_made == 2


# daily summary ----------------------------------------------------------------

def test_daily_summary_payload_clean_and_text(tmp_path):
    from src.tasks.daily_summary import DailySummaryArchive, build_daily_summary, run_daily_summary

    payload = build_daily_summary("owner", day="2026-11-22", usage_rows=ROWS,
                                  audit_events=_events(), pending=PENDING)
    ops.assert_owner_clean(payload)
    assert payload["tokens_used"] == 450 and payload["pending_count"] == 2
    assert "用量：450 个令牌" in payload["text"]
    # R1 G3: owner-facing text carries no raw audit event codes.
    assert "access_allowed" not in payload["text"]
    assert "Daily activity summary" not in payload["text"]
    archive = DailySummaryArchive(tmp_path)
    record = run_daily_summary("owner", archive=archive, day="2026-11-22",
                               usage_rows=ROWS, audit_events=_events(), pending=PENDING)
    assert record["status"] == "success"
    assert archive.load("2026-11-22") is not None
    assert archive.list_dates() == ["2026-11-22"]


def test_daily_summary_scheduler_registration(tmp_path, monkeypatch):
    from src.tasks.local_scheduler import LocalScheduler
    from src.tasks import daily_summary as ds

    monkeypatch.setenv("JARVIS_DAILY_SUMMARY_DIR", str(tmp_path))
    scheduler = LocalScheduler(db_path=str(tmp_path / "sched.db")) if False else None
    # LocalScheduler signature varies; use the registered-jobs surface via a stub.
    class Stub:
        owner = "owner"
        def __init__(self):
            self.jobs = {}
            self.enqueued = []
        def register(self, name, handler):
            self.jobs[name] = handler
        def registered_jobs(self):
            return sorted(self.jobs)
        def enqueue(self, name, run_at=None, job_key=None, payload=None):
            self.enqueued.append((name, job_key))
            return 1
        def now(self):
            return datetime.now(timezone.utc)
        def audit_event(self, *a):
            pass

    stub = Stub()
    assert ds.DAILY_SUMMARY_JOB in ds.register_daily_summary_jobs(stub)
    assert ds.seed_daily_summary_jobs(stub) == 1


# gateway ----------------------------------------------------------------------

def _client(store, root=True):
    from src.gateway.ai_management import GoalViewer
    from src.gateway.ops_console import build_router

    viewer = (GoalViewer(principal="root", subtree=("root",), is_root=True) if root
              else GoalViewer(principal="bob", subtree=("bob",)))
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer, store=store))
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_owner_only_and_layer0_keys(store, monkeypatch):
    monkeypatch.setattr(ops, "layer0", lambda **k: {
        "running_bots": 1, "today_outputs": 2, "today_tokens": 3, "pending_approvals": 4})
    assert _client(store, root=False).get("/v1/ops/layer0").status_code == 403
    body = _client(store, root=True).get("/v1/ops/layer0").json()
    assert set(body.keys()) == {"running_bots", "today_outputs", "today_tokens", "pending_approvals"}


def test_gateway_lock_blocks_endpoints(store, monkeypatch):
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    client = _client(store, root=True)
    # 批3：独立锁密码退役，种子旧哈希走迁移解锁路径
    import hashlib, secrets as _secrets
    _salt = _secrets.token_hex(16)
    _digest = hashlib.pbkdf2_hmac("sha256", b"hunter2x", bytes.fromhex(_salt), 120_000).hex()
    store._mutate(lambda d: d.update({"lock": {"salt": _salt, "hash": _digest, "locked": False}}))
    # b85: set-password now connects owner credential (see fe15); legacy seed still locks/unlocks once
    assert client.post("/v1/ops/lock").status_code == 200
    assert client.get("/v1/ops/fleet").status_code == 423
    assert client.get("/v1/ops/lock/status").status_code == 200
    assert client.post("/v1/ops/unlock", json={"password": "bad"}).status_code == 403
    assert client.post("/v1/ops/unlock", json={"password": "hunter2x"}).status_code == 200
    assert client.get("/v1/ops/lock/status").json()["locked"] is False


def test_gateway_export_csv(store, monkeypatch):
    monkeypatch.setattr(ops, "_default_usage_rows", lambda: ROWS)
    client = _client(store, root=True)
    resp = client.get("/v1/ops/ledger/export", params={"format": "csv", "bot": "bot-a"})
    assert resp.status_code == 200 and "text/csv" in resp.headers["content-type"]
    assert "bot-a" in resp.text
    resp = client.get("/v1/ops/ledger/drilldown", params={"model": "m2"})
    assert resp.json()["count"] == 1
