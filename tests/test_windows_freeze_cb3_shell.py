"""CB3 Windows 冻结修复片3 回归：根壳预压缩缓存、ensure 等待上限、
restart/self-heal 移出探针池单飞、快照刷新不饿死 ready。

先红证据（改前）：根壳无 ETag/304 且每请求现压；ensure 等待者无界
全员睡满 wait_s；4 个并发 restart 占满 4 个探针 worker，ready 类
探针超时。改后三者均有界且语义不变（旧 ETag 必 200、判定不假成功、
BY 快照 degraded/unknown/stale 口径不动）。
"""
from __future__ import annotations

import asyncio
import gzip
import os
import threading
import time
from types import SimpleNamespace


def _make_shell_app(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.console_static import mount_console, mount_ui2_workbench

    ui2 = tmp_path / "ui2"
    ui2.mkdir()
    body = "<html><head><title>t</title></head><body>" + (
        "shell-content-" * 400) + "</body></html>"
    (ui2 / "index.html").write_text(body, encoding="utf-8")
    app = FastAPI()
    # ci-cj: mount_console 现行签名只有 ui2_dir（旧 dist 已删）。
    mount_console(app, ui2_dir=ui2)
    os.environ["JARVIS_UI2_DIR"] = str(ui2)
    try:
        mount_ui2_workbench(app)
    finally:
        del os.environ["JARVIS_UI2_DIR"]
    return TestClient(app, raise_server_exceptions=False), ui2, body


def test_root_shell_precompressed_cache_etag_304(tmp_path):
    client, ui2, body = _make_shell_app(tmp_path)
    expected_root = body.replace(
        "<head>", '<head><base href="/">', 1).encode("utf-8")

    with client.stream(
            "GET", "/", headers={"accept-encoding": "gzip"}) as resp:
        raw = b"".join(resp.iter_raw())
        assert resp.status_code == 200
        assert resp.headers.get("content-encoding") == "gzip"
        assert resp.headers.get("cache-control") == "no-store"
        etag = resp.headers.get("etag")
        assert etag, "根壳必须带 ETag 供 L06 旧 ETag 门核对"
    assert gzip.decompress(raw) == expected_root

    # 二次请求走缓存：同 ETag 字节一致；If-None-Match 命中 304 空体。
    again = client.get("/", headers={"accept-encoding": "gzip"})
    assert again.headers.get("etag") == etag
    assert again.content == expected_root
    not_modified = client.get(
        "/", headers={"accept-encoding": "gzip",
                      "if-none-match": etag})
    assert not_modified.status_code == 304
    assert not_modified.content == b""
    assert not_modified.headers.get("etag") == etag

    # L06 旧 ETag：过期标签绝不 304，必须 200 全量。
    stale = client.get(
        "/", headers={"accept-encoding": "gzip",
                      "if-none-match": '"stale-old-etag"'})
    assert stale.status_code == 200
    assert stale.content == expected_root

    # 非 gzip 客户端拿 identity，字节与解压后逐字一致。
    identity = client.get("/", headers={"accept-encoding": "identity"})
    assert identity.status_code == 200
    assert identity.headers.get("content-encoding") in (None, "identity")
    assert identity.content == expected_root
    assert identity.headers.get("etag") == etag

    # /ui2/ 别名同口径：预压缩 + ETag/304 + 旧 ETag 200，内容为原壳
    # （不注入 base）。
    ui2_resp = client.get("/ui2/", headers={"accept-encoding": "gzip"})
    assert ui2_resp.status_code == 200
    assert ui2_resp.headers.get("content-encoding") == "gzip"
    assert ui2_resp.content == body.encode("utf-8")
    ui2_etag = ui2_resp.headers.get("etag")
    assert ui2_etag
    assert client.get(
        "/ui2/", headers={"if-none-match": ui2_etag}
    ).status_code == 304
    stale_ui2 = client.get(
        "/ui2/", headers={"accept-encoding": "gzip",
                          "if-none-match": '"stale-old-etag"'})
    assert stale_ui2.status_code == 200
    assert stale_ui2.content == body.encode("utf-8")

    # 文件变更（同大小、mtime 变）必须失效：新内容 + 新 ETag。
    changed = body.replace("shell-content-", "shell-changed-")
    assert len(changed) == len(body)
    shell = ui2 / "index.html"
    shell.write_text(changed, encoding="utf-8")
    stat = shell.stat()
    os.utime(shell, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
    fresh = client.get("/", headers={"accept-encoding": "gzip"})
    assert fresh.status_code == 200
    assert b"shell-changed-" in fresh.content
    assert fresh.headers.get("etag") != etag


def test_ensure_waiters_bounded_fast_fail():
    from src.dual_engine.supervisor import (
        SidecarSupervisor, SupervisorState)

    supervisor = SidecarSupervisor()
    supervisor._state = SupervisorState.STARTING
    results = []
    lock = threading.Lock()

    def waiter():
        started = time.monotonic()
        try:
            supervisor.ensure_running(wait_s=1.2)
            outcome = "ok"
        except Exception as exc:  # noqa: BLE001 - 记录真实失败面
            outcome = str(getattr(exc, "message", exc))
        with lock:
            results.append((time.monotonic() - started, outcome))

    threads = [threading.Thread(target=waiter) for _ in range(24)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert len(results) == 24
    assert all(outcome != "ok" for _elapsed, outcome in results), \
        "STARTING 未恢复时绝不假报成功"
    fast = [(elapsed, outcome) for elapsed, outcome in results
            if elapsed < 0.6]
    assert len(fast) >= 8, (
        f"等待者必须有界、超限快速失败，实得 fast={len(fast)} "
        f"results={results}")
    assert all("wait queue full" in outcome for _e, outcome in fast)
    assert supervisor.ensure_waiters == 0

    # sidecar 正常时零影响：RUNNING 直返，不占等待名额。
    supervisor._state = SupervisorState.RUNNING
    supervisor._child = SimpleNamespace(
        proc=SimpleNamespace(poll=lambda: None))
    started = time.monotonic()
    supervisor.ensure_running(wait_s=1.2)
    assert time.monotonic() - started < 0.6
    assert supervisor.ensure_waiters == 0


def test_restart_selfheal_singleflight_off_probe_pool(monkeypatch):
    from src.gateway import health, system_health

    async def scenario():
        # --- restart：4 并发只真跑 1 次，且不占探针池 ---
        release = threading.Event()
        calls = []

        def blocking_restart():
            calls.append(1)
            release.wait(timeout=5)
            return {"state": "running"}

        monkeypatch.setattr(
            "src.dual_engine.computer.restart_default_sidecar",
            blocking_restart)
        monkeypatch.setattr(
            "src.dual_engine.computer.default_restart_probe_timeout_s",
            lambda: 5.0)
        tasks = [asyncio.create_task(system_health.sidecar_restart())
                 for _ in range(4)]
        await asyncio.sleep(0.3)
        probe = await health._run_probe(lambda: "ready-ok", timeout=1.0)
        assert probe == "ready-ok", "restart 长占不得堵探针池/ready"
        release.set()
        outcomes = await asyncio.gather(*tasks)
        assert all(item["ok"] for item in outcomes)
        assert len(calls) == 1, f"restart 必须单飞，实跑 {len(calls)} 次"

        # --- self-heal：同口径 ---
        release2 = threading.Event()
        heal_calls = []

        def blocking_check():
            heal_calls.append(1)
            release2.wait(timeout=5)
            return {"status": "ok"}

        monkeypatch.setattr(
            "src.reliability.self_heal.get_watchdog",
            lambda: SimpleNamespace(check_once=blocking_check))
        tasks = [asyncio.create_task(system_health.self_heal_status())
                 for _ in range(4)]
        await asyncio.sleep(0.3)
        probe = await health._run_probe(lambda: "ready-ok", timeout=1.0)
        assert probe == "ready-ok", "self-heal 长占不得堵探针池/ready"
        release2.set()
        outcomes = await asyncio.gather(*tasks)
        assert all(item["status"] == "ok" for item in outcomes)
        assert len(heal_calls) == 1

        # --- 快照刷新走专用池，长占不饿死 ready 探针 ---
        assert health._REFRESH_POOL is not health._PROBE_POOL
        release3 = threading.Event()

        def blocking_refresh():
            release3.wait(timeout=5)
            return "snapshot"

        refresh_task = asyncio.create_task(
            health._run_refresh(blocking_refresh, timeout=5.0))
        await asyncio.sleep(0.2)
        probe = await health._run_probe(lambda: "ready-ok", timeout=1.0)
        assert probe == "ready-ok"
        release3.set()
        assert await refresh_task == "snapshot"

    asyncio.run(scenario())
