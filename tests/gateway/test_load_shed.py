"""FULLMARKS Phase 2：负载 shedding——非关键工作降载，保关键路径。

钉住五点：
1. 分类：探针与审批决定类 POST 关键（永不 shed）；后台导出、审计查询/
   导出、统计、聊天为非关键；未列入表的路径默认放行。
2. 三信号任一超阈即 shed：并发 / 导出池队列深度 / RSS；恢复带 0.8 滞后。
3. 中间件两态：人为压满导出池 → 非关键请求显性 503 + Retry-After +
   X-Jarvis-Load-Shed，关键请求（审批 POST、/v1/ready）仍 200；池排空后
   自动恢复，无需重启。
4. 导出池有界：pending 可读；max_queue 满时 submit 显性抛 ExportPoolFull。
5. 排程器：shedding 时非关键例行作业延期留队（不丢），提醒类照常执行；
   回落后自动续跑。
"""

from __future__ import annotations

import asyncio
import json
import threading

import pytest

from src.gateway.export_pool import ExportPool, ExportPoolFull
from src.gateway.load_shed import (
    LoadShedder,
    LoadShedMiddleware,
    classify,
    reset_load_shedder,
)
from src.gateway.main import OverloadGuardMiddleware


# --------------------------------------------------------------------------
# ASGI 小 harness（无网络、无 TestClient 依赖）
# --------------------------------------------------------------------------

async def _ok_app(scope, receive, send):
    body = json.dumps({"ok": True, "path": scope.get("path")}).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": body})


def _call(app, path: str, method: str = "GET"):
    """同步跑一次 ASGI 调用；返回 (status, headers dict, body bytes)。"""
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    asyncio.run(app(scope, receive, send))
    assert messages and messages[0]["type"] == "http.response.start"
    status = messages[0]["status"]
    headers = {
        k.decode("latin-1").lower(): v.decode("latin-1")
        for k, v in messages[0].get("headers", [])
    }
    body = b"".join(
        m.get("body", b"") for m in messages[1:] if m["type"] == "http.response.body"
    )
    return status, headers, body


def _shedder(**overrides):
    defaults = {
        "max_in_flight": 150,
        "max_queue_depth": 4,
        "max_rss_bytes": 10**9,
        "queue_depth_fn": lambda: 0,
        "rss_fn": lambda: 0,
    }
    defaults.update(overrides)
    return LoadShedder(**defaults)


@pytest.fixture(autouse=True)
def _reset_singleton():
    reset_load_shedder()
    yield
    reset_load_shedder()


# --------------------------------------------------------------------------
# 1. 分类
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "path,method,expected",
    [
        ("/v1/health", "GET", "critical"),
        ("/v1/ready", "GET", "critical"),
        ("/v1/metrics", "GET", "critical"),
        ("/v1/metrics/prometheus", "GET", "critical"),
        ("/v1/ready/subsystems", "GET", "critical"),
        ("/v1/production/preflight", "GET", "critical"),
        ("/v1/approvals/abc/approve", "POST", "critical"),
        ("/v1/approvals/abc/reject", "POST", "critical"),
        ("/v1/gate-approvals/abc/approve", "POST", "critical"),
        ("/v1/approvals-center/abc/deny", "POST", "critical"),
        ("/v1/approvals-center/apply-rules", "POST", "critical"),
        ("/v1/approvals/abc", "GET", "passthrough"),
        ("/v1/accounts/backup/export", "POST", "sheddable"),
        ("/v1/accounts/backup/import", "POST", "sheddable"),
        # owner 新面同一 handler：降载分类与旧面等价（api196 B片）。
        ("/v1/owner/backup/export", "POST", "sheddable"),
        ("/v1/owner/backup/import", "POST", "sheddable"),
        ("/v1/audit/export", "GET", "sheddable"),
        ("/v1/audit/verify", "POST", "sheddable"),
        ("/v1/audit/events", "GET", "sheddable"),
        ("/v1/usage", "GET", "sheddable"),
        ("/v1/scheduler/stats", "GET", "sheddable"),
        ("/v1/diagnostics/bundle", "GET", "sheddable"),
        ("/v1/observability/metrics", "GET", "sheddable"),
        ("/v1/chat", "POST", "sheddable"),
        ("/v1/chat/stream", "POST", "sheddable"),
        ("/tasks/ledger/status", "GET", "sheddable"),
        ("/v1/never-listed", "GET", "passthrough"),
        ("/v1/approvals", "POST", "critical"),
    ],
)
def test_classify(path, method, expected):
    assert classify(path, method) == expected


# --------------------------------------------------------------------------
# 2. 三信号阈值 + 滞后恢复
# --------------------------------------------------------------------------

def test_shed_on_in_flight_and_recovers_with_hysteresis():
    shedder = _shedder(max_in_flight=2)
    assert shedder.should_shed("/v1/accounts/backup/export", "POST") == (False, None)
    shedder.set_in_flight(2)
    assert shedder.should_shed("/v1/accounts/backup/export", "POST") == (True, "in_flight")
    assert shedder.shedding is True
    assert shedder.shed_total == 1
    assert shedder.shed_by_reason == {"in_flight": 1}
    # 关键路径永不 shed，即使正在 shedding。
    assert shedder.should_shed("/v1/approvals/x/approve", "POST") == (False, None)
    # 滞后恢复：阈值 2 * 0.8 = 1.6，在途须 < 1.6 才退出——在途 2 不恢复，
    # 在途 1 恢复。
    shedder.set_in_flight(2)
    assert shedder.should_shed("/v1/accounts/backup/export", "POST") == (True, "in_flight")
    shedder.set_in_flight(1)
    assert shedder.should_shed("/v1/accounts/backup/export", "POST") == (False, None)
    assert shedder.shedding is False


def test_shed_on_queue_depth():
    depth = {"n": 0}
    shedder = _shedder(max_queue_depth=3, queue_depth_fn=lambda: depth["n"])
    assert shedder.should_shed("/v1/audit/export", "GET") == (False, None)
    depth["n"] = 3
    assert shedder.should_shed("/v1/audit/export", "GET") == (True, "queue_depth")
    depth["n"] = 0
    assert shedder.should_shed("/v1/audit/export", "GET") == (False, None)
    assert shedder.shedding is False


def test_shed_on_rss():
    rss = {"n": 0}
    shedder = _shedder(max_rss_bytes=100 * 1024 * 1024, rss_fn=lambda: rss["n"])
    rss["n"] = 100 * 1024 * 1024
    assert shedder.should_shed("/v1/chat", "POST") == (True, "rss")
    rss["n"] = 10 * 1024 * 1024
    assert shedder.should_shed("/v1/chat", "POST") == (False, None)


def test_shed_counters_and_status_visible():
    shedder = _shedder(max_in_flight=1)
    shedder.set_in_flight(1)
    shedder.should_shed("/v1/usage", "GET")
    shedder.should_shed("/v1/usage", "GET")
    status = shedder.status()
    assert status["shedding"] is True
    assert status["shed_total"] == 2
    assert status["last_reason"] == "in_flight"
    assert status["shed_transitions"] == 1
    assert status["max_in_flight"] == 1


def test_shedder_disabled_never_sheds():
    shedder = _shedder(enabled=False, max_in_flight=1)
    shedder.set_in_flight(99)
    assert shedder.should_shed("/v1/accounts/backup/export", "POST") == (False, None)
    assert shedder.shedding is False


# --------------------------------------------------------------------------
# 3. 中间件两态：压满导出池 → 非关键 503 + Retry-After，关键仍 200；回落恢复
# --------------------------------------------------------------------------

def test_overload_guard_sheds_on_full_export_pool_then_recovers():
    pool = ExportPool(max_workers=1, max_tasks_per_thread=100)
    started = threading.Event()
    release = threading.Event()

    def _blocker():
        started.set()
        release.wait(timeout=30)
        return "done"

    try:
        first = pool.submit(_blocker)
        assert started.wait(timeout=10)
        # 压满：再提交 4 个排队任务（队列深 4 = 默认阈值）。
        queued = [pool.submit(lambda: "q") for _ in range(4)]
        assert pool.pending == 4

        shedder = LoadShedder(
            max_in_flight=150,
            max_queue_depth=4,
            max_rss_bytes=10**9,
            queue_depth_fn=lambda: pool.pending,
            rss_fn=lambda: 0,
        )
        guard = OverloadGuardMiddleware(_ok_app, max_in_flight=150, shedder=shedder)

        # 非关键导出请求：显性 503 + Retry-After + shed 头 + load_shed 体。
        status, headers, body = _call(guard, "/v1/accounts/backup/export", "POST")
        assert status == 503
        assert headers.get("retry-after") == "5"
        assert headers.get("x-jarvis-load-shed") == "1"
        payload = json.loads(body)
        assert payload["error"] == "load_shed"
        assert payload["reason"] == "load_shed:queue_depth"
        assert payload["retry_after"] == 5
        assert shedder.shed_total == 1

        # 关键路径：审批决定与 ready 探针仍 200（探针本就豁免；审批 bypass）。
        status, _, _ = _call(guard, "/v1/approvals/abc123/approve", "POST")
        assert status == 200
        status, _, _ = _call(guard, "/v1/ready", "GET")
        assert status == 200

        # 回落：放行 blocker、排空队列 → 自动恢复，无需重启。
        release.set()
        assert first.result(timeout=10) == "done"
        for fut in queued:
            assert fut.result(timeout=10) == "q"
        pool.shutdown(wait=True)
        assert pool.pending == 0
        status, _, _ = _call(guard, "/v1/accounts/backup/export", "POST")
        assert status == 200
        assert shedder.shedding is False
    finally:
        release.set()
        pool.shutdown(wait=False)


def test_overload_guard_critical_bypasses_in_flight_cap():
    # 在途 cap 已满时，审批决定仍 200（旧行为会 503）。
    # 直接把 guard 的计数器顶满模拟满载（同步单次调用占不住跨调用的槽）。
    guard2 = OverloadGuardMiddleware(_ok_app, max_in_flight=1, shedder=_shedder())
    guard2._in_flight = 1  # noqa: SLF001 - 测试直接置数模拟满载
    status, _, _ = _call(guard2, "/v1/approvals/x/reject", "POST")
    assert status == 200
    status, _, body = _call(guard2, "/v1/chat", "POST")
    assert status == 503
    assert json.loads(body)["reason"] == "too_many_in_flight"


def test_load_shed_middleware_standalone_two_states():
    shedder = _shedder(max_in_flight=1)
    mw = LoadShedMiddleware(_ok_app, shedder=shedder)
    status, _, _ = _call(mw, "/v1/usage", "GET")
    assert status == 200
    shedder.set_in_flight(1)
    status, headers, body = _call(mw, "/v1/usage", "GET")
    assert status == 503
    assert headers["retry-after"] == "5"
    assert headers["x-jarvis-load-shed"] == "1"
    assert json.loads(body)["error"] == "load_shed"
    status, _, _ = _call(mw, "/v1/approvals/x/approve", "POST")
    assert status == 200


# --------------------------------------------------------------------------
# 4. 导出池有界
# --------------------------------------------------------------------------

def test_export_pool_bounded_queue_rejects_explicitly():
    pool = ExportPool(max_workers=1, max_tasks_per_thread=100, max_queue=1)
    started = threading.Event()
    release = threading.Event()

    def _blocker():
        started.set()
        release.wait(timeout=30)
        return "done"

    try:
        first = pool.submit(_blocker)
        assert started.wait(timeout=10)
        pool.submit(lambda: "queued")
        assert pool.pending == 1
        with pytest.raises(ExportPoolFull):
            pool.submit(lambda: "rejected")
        release.set()
        assert first.result(timeout=10) == "done"
    finally:
        release.set()
        pool.shutdown(wait=False)


def test_export_pool_unbounded_by_default():
    pool = ExportPool(max_workers=1, max_tasks_per_thread=100)
    assert pool.max_queue is None
    assert pool.pending == 0
    pool.shutdown(wait=False)


# --------------------------------------------------------------------------
# 5. 排程器：shedding 延期非关键、提醒照常、回落续跑
# --------------------------------------------------------------------------

def test_scheduler_defers_non_critical_but_runs_reminders(tmp_path):
    from src.tasks.local_scheduler import CRITICAL_SCHEDULER_JOBS, LocalScheduler

    ran = []

    async def _reminder(**payload):
        ran.append("reminder")

    async def _backup(**payload):
        ran.append("backup")

    shedding = {"on": True}
    sched = LocalScheduler(
        db_path=str(tmp_path / "sched.db"),
        max_concurrency=4,
        load_shed_fn=lambda: shedding["on"],
    )
    try:
        sched.register("jarvis.reminder.fire", _reminder, reentrant=True)
        sched.register("jarvis.backup.daily", _backup, reentrant=True)
        assert CRITICAL_SCHEDULER_JOBS == {
            "jarvis.reminder.fire",
            "jarvis.reminder.digest",
        }
        sched.enqueue("jarvis.reminder.fire", delay_seconds=0.0, job_key="r1", payload={})
        sched.enqueue("jarvis.backup.daily", delay_seconds=0.0, job_key="b1", payload={})

        async def _tick_and_drain():
            # _tick 只认领并 spawn _execute 任务；必须在同一 loop 内等它们
            # 跑完（asyncio.run 结束时会取消未完成的任务）。
            await sched._tick()
            if sched._active:
                await asyncio.gather(*list(sched._active), return_exceptions=True)

        sched._acquire_host_lease()  # _tick 须持宿主租约（B-10）
        asyncio.run(_tick_and_drain())
        assert ran == ["reminder"]
        assert sched.shed_status()["shed_deferred"] >= 1
        pending = sched.list_jobs(status="pending")
        assert any(j["job_name"] == "jarvis.backup.daily" for j in pending)
        # 回落：下一 tick 备份自动续跑，无需重启、不丢任务。
        shedding["on"] = False
        asyncio.run(_tick_and_drain())
        assert ran == ["reminder", "backup"]
        assert sched.shed_status()["shedding"] == 0
    finally:
        sched.close()
