"""网关内托管本地排程器的契约。

历史缺陷：桌面版与 ``scripts/start_liuhao.py`` 只拉起网关，没有任何进程
``LocalScheduler.run()``；提醒照常入队却永远不触发，而且没有报错。这里钉死
三条契约：

1. 本地/命令行默认在网关内托管；生产环境默认不托管（由独立 scheduler 进程负责）；
2. 托管期间真的会出队并执行 handler；
3. 同一个实例根只允许一个运行者，第二个必须安静让位而不是双跑。
"""

from __future__ import annotations

import asyncio
import threading
import time

import pytest

from src.tasks.local_scheduler import LocalScheduler
from src.tasks.scheduler_host import (
    SCHEDULER_HOST_ENV,
    HostedLocalScheduler,
    claim_local_scheduler_owner,
    hosting_enabled,
)


@pytest.fixture(autouse=True)
def _isolate_env(monkeypatch, tmp_path):
    """每个用例都在自己的实例根/队列库里，不碰真实数据。"""
    monkeypatch.delenv(SCHEDULER_HOST_ENV, raising=False)
    monkeypatch.delenv("LIUHAO_INSTANCE_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_LOCAL_SCHEDULER", raising=False)
    monkeypatch.delenv("LIUHAO_ENV", raising=False)
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    # pytest 每个 phase 都会重设 PYTEST_CURRENT_TEST；本文件的用例验证"托管行为"
    # 本身，显式打开开关，避免默认值在测试进程里被降级为关闭。
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "1")
    monkeypatch.setenv("LIUHAO_WORKSPACE_ROOT", str(tmp_path / "workspace"))
    return tmp_path


def _scheduler(tmp_path, name: str) -> LocalScheduler:
    return LocalScheduler(
        str(tmp_path / "queue" / f"{name}.db"), tick_seconds=0.05
    )


def test_hosting_enabled_defaults_local_on_production_off(monkeypatch):
    monkeypatch.delenv(SCHEDULER_HOST_ENV, raising=False)
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    assert hosting_enabled() is True
    monkeypatch.setenv("LIUHAO_ENV", "production")
    assert hosting_enabled() is False
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "1")
    assert hosting_enabled() is True
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "0")
    assert hosting_enabled() is False
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "maybe")
    with pytest.raises(ValueError):
        hosting_enabled()


async def test_started_host_really_executes_due_jobs(_isolate_env):
    tmp_path = _isolate_env
    scheduler = _scheduler(tmp_path, "main")
    seen: list[int] = []

    async def handler(value: int = 0, **_):
        seen.append(value)
        return {"ok": True}

    scheduler.register("test.echo", handler)
    scheduler.enqueue("test.echo", delay_seconds=0.0, payload={"value": 7})

    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    try:
        assert host.start() is True
        assert host.running is True
        deadline = asyncio.get_running_loop().time() + 5
        while not seen and asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(0.02)
        assert seen == [7]
    finally:
        await host.stop()
    assert host.running is False


async def test_second_host_yields_instead_of_double_running(_isolate_env, tmp_path):
    scheduler_a = _scheduler(tmp_path, "a")
    scheduler_b = _scheduler(tmp_path, "b")
    host_a = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler_a)
    host_b = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler_b)
    assert host_a.start() is True
    try:
        assert host_b.start() is False
        assert "另一个进程" in host_b.reason
        assert host_b.running is False
    finally:
        await host_a.stop()

    # 锁随停止释放：同一实例根可以再次托管（例如网关重启）。
    scheduler_c = _scheduler(tmp_path, "c")
    host_c = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler_c)
    assert host_c.start() is True
    await host_c.stop()


async def test_hosting_disabled_does_not_touch_queue(_isolate_env, tmp_path, monkeypatch):
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "0")
    scheduler = _scheduler(tmp_path, "off")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    assert host.start() is False
    assert "不在网关内托管" in host.reason
    await host.stop()


async def test_owner_claim_serializes_runners(_isolate_env, tmp_path):
    """worker/scheduler/gateway 三种角色共用一把锁：第二个只能让位。"""
    first = claim_local_scheduler_owner(tmp_path / "root")
    assert first is not None
    second = claim_local_scheduler_owner(tmp_path / "root")
    assert second is None
    first.release()
    third = claim_local_scheduler_owner(tmp_path / "root")
    assert third is not None
    third.release()


# -- R4 F-SCHED：高负载下事件循环阻塞时的握手重试/等待 -----------------


def test_blocked_loop_recovers_within_budget(_isolate_env, tmp_path, monkeypatch):
    """R4 F-SCHED：事件循环被阻塞约 3s（超过旧 2s 窗）后恢复，启动必须成功。

    旧实现 2s 一到就取消提交并报失败（9081/9084/B3-F3 三次静默失败）；
    新实现单次提交等满 15s 预算，循环恢复后协程照常进入 run()。
    """
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()
    # 阻塞事件循环 3s：排队的 run() 协程要等阻塞结束才能进入主循环。
    # R4 门禁 F1 竞态修正：t0 必须在回调内部打点——call_soon_threadsafe
    # 提交后，循环线程可能在主线程执行 t0 = monotonic() 之前就已开始
    # sleep(3)，导致从主线程 t0 起算不足 3.0s（门禁实测 2.680s）。
    block_started: dict = {}

    def _block_loop() -> None:
        block_started["t0"] = time.monotonic()
        time.sleep(3)

    loop.call_soon_threadsafe(_block_loop)

    scheduler = _scheduler(tmp_path, "blocked-recovers")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    started: dict = {}

    def _start_from_foreign_thread() -> None:
        started["ok"] = host.start(loop=loop)

    starter = threading.Thread(target=_start_from_foreign_thread, name="host-starter")
    starter.start()
    starter.join(20)
    try:
        assert not starter.is_alive()
        assert started["ok"] is True, host.start_error
        assert host.running is True
        # 3s 阻塞 + 握手等待：旧 2s 窗必败，新实现在阻塞结束后才成功。
        # 阈值不变（3.0s）；t0 取自回调内部打点，量测从阻塞真正开始算。
        assert "t0" in block_started, "阻塞回调未执行（事件循环未启动）"
        assert time.monotonic() - block_started["t0"] >= 3.0
    finally:
        stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
        try:
            stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)
        loop.close()


def test_blocked_loop_beyond_budget_fails_loud(_isolate_env, tmp_path, monkeypatch):
    """R4 F-SCHED：事件循环阻塞超过全部预算时，启动失败但必须大声。

    小预算（env 覆盖 1s × 3 次）下循环阻塞 5s：start() 返回 False，
    start_error 写明次数与预算、reason 不为空；绝不静默返回"成功"。
    """
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_TOTAL_S", "1")
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_ATTEMPTS", "3")
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()
    loop.call_soon_threadsafe(lambda: time.sleep(5))

    scheduler = _scheduler(tmp_path, "blocked-too-long")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    started: dict = {}

    def _start_from_foreign_thread() -> None:
        started["ok"] = host.start(loop=loop)

    starter = threading.Thread(target=_start_from_foreign_thread, name="host-starter")
    t0 = time.monotonic()
    starter.start()
    starter.join(20)
    try:
        assert not starter.is_alive()
        assert started["ok"] is False
        assert host.running is False
        assert host.start_error, "失败必须写进 start_error（ready 明细的来源）"
        assert "3 次提交" in host.start_error
        assert "不会触发" in host.start_error
        # bounded：3 次 × 1s 预算，耗时应在 3s 量级，不会无限等下去。
        assert 3.0 <= time.monotonic() - t0 < 15.0
    finally:
        try:
            stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
            stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)
        loop.close()


def test_start_without_running_loop_reports_clear_reason(_isolate_env, tmp_path):
    """在没有事件循环的线程里启动：必须返回 False + 中文原因，而不是静默吞掉。

    修复前这里抛 ``RuntimeError: no running event loop`` 并被 ``start()`` 内部的
    except 捕获，调用方只拿到 ``False``；网关因此把"排程器永远起不来"显示成
    "后台组件正常"。
    """
    scheduler = _scheduler(tmp_path, "no-loop")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    outcome: dict = {}

    def _start_in_plain_thread() -> None:
        outcome["ok"] = host.start()
        outcome["reason"] = host.reason
        outcome["error"] = host.start_error

    thread = threading.Thread(target=_start_in_plain_thread, name="no-loop-host")
    thread.start()
    thread.join(5)
    assert not thread.is_alive()
    assert outcome["ok"] is False
    assert host.running is False
    # 中文原因必须具体到"为什么"（线程里没有运行中的事件循环），可直接给用户看。
    assert "事件循环" in outcome["error"]
    assert "no running event loop" in outcome["error"]


def test_cross_thread_start_really_fires_job(_isolate_env, tmp_path):
    """网关的真实形态：循环在 A 线程，排程器从 B 线程启动，任务必须真的跑一次。"""
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()

    scheduler = _scheduler(tmp_path, "cross")
    fired: dict = {}
    fired_event = threading.Event()

    async def handler(value: int = 0, **_):
        fired["value"] = value
        fired_event.set()
        return {"ok": True}

    scheduler.register("test.cross", handler)
    job_id = scheduler.enqueue(
        "test.cross", delay_seconds=0.5, payload={"value": 11}
    )
    assert scheduler.get_job(job_id)["status"] == "pending"

    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    started: dict = {}

    def _start_from_foreign_thread() -> None:
        started["ok"] = host.start(loop=loop)

    starter = threading.Thread(target=_start_from_foreign_thread, name="host-starter")
    starter.start()
    starter.join(10)
    try:
        assert not starter.is_alive()
        assert started["ok"] is True, host.start_error
        assert fired_event.wait(5) is True, "任务在 5s 内没有被真正触发"
        assert fired == {"value": 11}

        # handler 在任务体**内部**置位 fired_event；completed 终态要等 handler
        # 返回、宿主落库之后才出现（真实生命周期）。满载 runner 上主线程此刻
        # 立刻读会拿到 'running'（run 43117487158 实测）——按真实生命周期等
        # 终态出现再断言，契约不变：任务真的跑完且恰好一次。
        deadline = time.monotonic() + 10.0
        job = scheduler.get_job(job_id)
        while (
            job is not None and job["status"] == "running" and time.monotonic() < deadline
        ):
            time.sleep(0.05)
            job = scheduler.get_job(job_id)

        job = scheduler.get_job(job_id)
        assert job is not None
        assert job["status"] == "completed"
        assert job["attempts"] == 1
        assert job["completed_at"]
        assert job["result"] == {"ok": True}
    finally:
        stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
        try:
            stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)
        loop.close()


# -- R6 Fix-S：握手耗尽后换新实例重试，不必重拉网关 -----------------


def test_handshake_exhausted_flag_set_on_blocked_loop(_isolate_env, tmp_path, monkeypatch):
    """R6 Fix-S：握手耗尽时 start() 除返回 False、写 start_error 外，
    还必须置位 handshake_exhausted -- 网关启动器凭它决定重试。

    与 test_blocked_loop_beyond_budget_fails_loud 同场景（1s × 3 次、循环堵 5s），
    断言 start() 自身语义不变（False + "3 次提交"），只多一个标志位。
    """
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_TOTAL_S", "1")
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_ATTEMPTS", "3")
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()
    loop.call_soon_threadsafe(lambda: time.sleep(5))

    scheduler = _scheduler(tmp_path, "blocked-flag")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    started: dict = {}

    def _start_from_foreign_thread() -> None:
        started["ok"] = host.start(loop=loop)

    starter = threading.Thread(target=_start_from_foreign_thread, name="host-starter")
    starter.start()
    starter.join(20)
    try:
        assert not starter.is_alive()
        assert started["ok"] is False
        assert host.running is False
        assert host.start_error, "失败必须写进 start_error"
        assert "3 次提交" in host.start_error
        assert host.handshake_exhausted is True
    finally:
        try:
            stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
            stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass


def test_handshake_flag_not_set_for_config_yield(_isolate_env, tmp_path, monkeypatch):
    """R6 Fix-S：非握手失败（按配置不托管）绝不置位 handshake_exhausted，
    否则启动器会对一个\"不是故障\"的让位空重试。"""
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "0")
    scheduler = _scheduler(tmp_path, "yield-flag")
    host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
    assert host.start() is False
    assert host.handshake_exhausted is False
    assert host.start_error == ""


def _blocked_loop(seconds: float):
    """返回一条跑着的事件循环（线程里 run_forever），先排一个堵住它
    ``seconds`` 秒的回调；调用方负责在用例结束时停循环。"""
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()
    loop.call_soon_threadsafe(lambda: time.sleep(seconds))
    return loop, loop_thread


def test_retry_recovers_after_loop_unblocks(_isolate_env, tmp_path, monkeypatch):
    """R6 Fix-S 核心：循环堵 4s，单次握手预算 1s × 2 次 -- 第一次启动
    必然握手耗尽；重试后循环已空出来，第二次尝试必须成功，全程不重拉网关。"""
    from src.gateway.main import _start_scheduler_with_retry

    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_TOTAL_S", "1")
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_ATTEMPTS", "2")
    loop, loop_thread = _blocked_loop(4.0)
    created: list = []

    def factory():
        n = len(created) + 1
        scheduler = _scheduler(tmp_path, f"retry-{n}")
        host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
        created.append(host)
        return host

    stop_event = threading.Event()
    t0 = time.monotonic()
    host, outcome = _start_scheduler_with_retry(
        loop=loop,
        stop_event=stop_event,
        retry_budget_s=30.0,
        retry_pause_s=0.5,
        host_factory=factory,
    )
    elapsed = time.monotonic() - t0
    try:
        assert outcome == "running", getattr(host, "start_error", "")
        assert host is not None and host.running is True
        # 至少重试了一次：第一次握手耗尽，第二次才成功。
        assert len(created) >= 2, "一次就成功说明循环根本没堵住，本用例无效"
        assert elapsed < 30.0
        assert elapsed >= 4.0, "成功早于阻塞解除，说明没等到循环空出来"
    finally:
        try:
            if host is not None:
                stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
                stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)


def test_retry_gives_up_after_budget(_isolate_env, tmp_path, monkeypatch):
    """R6 Fix-S：循环一直堵着、重试预算耗尽时必须停下来报 failed，
    不能无限重试；耗时有界。"""
    from src.gateway.main import _start_scheduler_with_retry

    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_TOTAL_S", "1")
    monkeypatch.setenv("LIUHAO_SCHEDULER_HANDSHAKE_ATTEMPTS", "1")
    loop, loop_thread = _blocked_loop(10.0)
    created: list = []

    def factory():
        n = len(created) + 1
        scheduler = _scheduler(tmp_path, f"giveup-{n}")
        host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
        created.append(host)
        return host

    stop_event = threading.Event()
    t0 = time.monotonic()
    host, outcome = _start_scheduler_with_retry(
        loop=loop,
        stop_event=stop_event,
        retry_budget_s=3.0,
        retry_pause_s=0.5,
        host_factory=factory,
    )
    elapsed = time.monotonic() - t0
    try:
        assert outcome == "failed"
        assert host is not None
        assert host.handshake_exhausted is True
        assert host.start_error, "预算耗尽的失败必须写进 start_error"
        assert elapsed < 8.0, "重试必须有界，不能拖过预算太多"
        assert len(created) >= 2, "预算 3s 内至少应有一次重试"
    finally:
        try:
            if host is not None:
                stop_future = asyncio.run_coroutine_threadsafe(host.stop(), loop)
                stop_future.result(10)
        except Exception:  # noqa: BLE001 - 收尾阶段不再掩盖原始断言
            pass
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)


def test_retry_does_not_retry_config_yield(_isolate_env, tmp_path, monkeypatch):
    """R6 Fix-S：按配置不托管时一次即返 outcome=yield，只建一个实例，
    不烧重试预算。"""
    from src.gateway.main import _start_scheduler_with_retry

    monkeypatch.setenv(SCHEDULER_HOST_ENV, "0")
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(
        target=loop.run_forever, name="fake-gateway-loop", daemon=True
    )
    loop_thread.start()
    created: list = []

    def factory():
        scheduler = _scheduler(tmp_path, "yield-retry")
        host = HostedLocalScheduler(root=tmp_path / "root", scheduler=scheduler)
        created.append(host)
        return host

    try:
        host, outcome = _start_scheduler_with_retry(
            loop=loop,
            stop_event=threading.Event(),
            retry_budget_s=30.0,
            retry_pause_s=0.5,
            host_factory=factory,
        )
        assert outcome == "yield"
        assert len(created) == 1
        assert host.start_error == ""
    finally:
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(5)
