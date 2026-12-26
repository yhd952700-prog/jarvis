"""Windows 冻结片2护栏：async handler 内不得直调同步判定 IPC。

CA 审计定版：排程器 interval handler 在网关事件循环上直接 await、
每 handler 串行 3 次同步判定 IPC（sidecar 未起/重启时单 handler
冻结约 25s、多 handler 叠分钟级）；voice enroll/verify/wake、
channels webhook 整链同类。本文件两层证据：

1. 行为：判定被模拟成阻塞（time.sleep）时，事件循环的 tick 仍
   推进（health/心跳不被占），handler 结果不变。
2. 源码护栏（仿 BY liveness 护栏）：下列文件 async 函数体内
   直调同步判定入口即红——判定必须经 asyncio.to_thread 的
   同步批处理 helper 执行。同步路由/线程池内的调用不在此列。
"""
from __future__ import annotations

import ast
import asyncio
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 文件 -> async 体内禁止直调的同步判定/重活入口名。
# 新增 async handler 若需判定：把判定收进同步 helper 再
# await asyncio.to_thread(helper, ...)，不要把名字加进豁免。
_BANNED: dict[str, set[str]] = {
    "src/tasks/local_handlers.py": {
        "_judge", "_check_min_interval", "_next_interval_slot",
        "interval_slot", "interval_job_key", "interval_slot_start",
        "heartbeat_slot", "heartbeat_job_key", "heartbeat_slot_start",
        "next_daily_backup_run", "next_daily_retention_run",
        "next_daily_memory_sleep_run", "_daily_backup_job_key",
        "_retention_job_key", "_memory_sleep_job_key",
        "issue_deletion_proof",
    },
    "src/tasks/system_jobs.py": {
        "_jobs_judge", "_derive_next_slot", "_derive_next_daily",
        "recovery_slot", "recovery_slot_start", "recovery_job_key",
        "audit_reconciliation_job_key", "redteam_selfcheck_job_key",
    },
    "src/tasks/cost_anomaly_job.py": {"_judge", "_next_slot", "_job_key"},
    "src/tasks/morning_brief.py": {
        "next_morning_brief_run", "morning_brief_job_key",
        "daily_job_key", "next_local_hour_run",
    },
    "src/tasks/content_patrol.py": {
        "next_content_patrol_run", "content_patrol_job_key",
        "daily_job_key", "next_local_hour_run",
    },
    "src/tasks/daily_summary.py": {
        "next_daily_summary_run", "daily_summary_job_key",
        "daily_job_key", "next_local_hour_run",
    },
    "src/ai/bot_patrol.py": {"assess_pump", "_restart_guard", "assess_goal"},
    "src/gateway/voice.py": {
        "decode_audio", "enroll", "verify", "check_recording",
        "assign_speakers", "diarize_audio",
    },
    "src/gateway/calendar_ledger.py": {"parse_invoice_text"},
    "src/gateway/channels.py": {
        "verify_telegram_webhook", "verify_twilio_signature",
        "is_enabled", "normalize_telegram_update",
        "normalize_twilio_whatsapp", "make_sender", "deliver_inbound",
    },
}


def _direct_calls_in_async(tree: ast.AST) -> list[tuple[str, int, str]]:
    """(async 函数名, 行号, 被直调名) 列表；to_thread(helper) 的
    helper 是引用不是 Call，不会被误报。"""
    hits: list[tuple[str, int, str]] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.stack: list[str] = []

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        def visit_Call(self, node: ast.Call) -> None:
            if self.stack:
                func = node.func
                name = None
                if isinstance(func, ast.Name):
                    name = func.id
                elif isinstance(func, ast.Attribute):
                    name = func.attr
                if name is not None:
                    hits.append((self.stack[-1], node.lineno, name))
            self.generic_visit(node)

    Visitor().visit(tree)
    return hits


def test_async_handlers_do_not_direct_call_sync_judgement() -> None:
    violations: list[str] = []
    for rel, banned in _BANNED.items():
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for func_name, lineno, called in _direct_calls_in_async(tree):
            if called in banned:
                violations.append(f"{rel}:{lineno} async {func_name} 直调 {called}")
    assert not violations, (
        "async handler 内直调同步判定 IPC 会冻结网关事件循环"
        "（CA 续命者）；收进同步 helper 后 asyncio.to_thread：\n"
        + "\n".join(violations)
    )


class _FakeScheduler:
    owner = "test"

    def __init__(self) -> None:
        self.audits: list[tuple] = []
        self.enqueued: list[tuple] = []

    def now(self) -> datetime:
        return datetime(2026, 12, 24, 0, 0, 0)

    def audit_event(self, action, outcome, details) -> None:
        self.audits.append((action, outcome, details))

    async def enqueue_async(self, job, *, run_at, job_key, payload, **kw):
        self.enqueued.append((job, run_at, job_key, payload))
        return 1


async def _ticks_during(coro) -> tuple[object, int]:
    ticks = 0
    stopped = False

    async def ticker() -> None:
        nonlocal ticks
        while not stopped:
            ticks += 1
            await asyncio.sleep(0.01)

    task = asyncio.create_task(ticker())
    try:
        result = await coro
    finally:
        stopped = True
        await task
    return result, ticks


def test_heartbeat_blocking_judgement_does_not_freeze_loop(monkeypatch) -> None:
    """判定 IPC 阻塞 0.3s/次 x3：tick 仍推进、结果/审计/入队不变。"""
    from src.tasks import local_handlers as lh

    calls: list[str] = []

    def blocking_judge(method, params):
        calls.append(method)
        time.sleep(0.3)
        if method == "min_gate":
            return {}
        if method == "next_slot":
            return {"slot": 7, "epoch": {"kind": "float", "value": 1798761600.0}}
        if method == "key":
            return {"suffix": "300:7"}
        raise AssertionError(method)

    monkeypatch.setattr(lh, "_judge", blocking_judge)
    scheduler = _FakeScheduler()
    result, ticks = asyncio.run(_ticks_during(
        lh.local_heartbeat(scheduler, interval_seconds=300.0)))
    assert calls == ["min_gate", "next_slot", "key"]
    assert result["slot"] == 7
    assert result["interval_seconds"] == 300.0
    assert [a[0] for a in scheduler.audits] == ["local_scheduler.heartbeat"]
    assert scheduler.enqueued[0][2] == "jarvis.local.heartbeat:300:7"
    # 0.9s 阻塞期间 10ms tick 应推进数十次；直调旧码 tick 约为 0-1。
    assert ticks >= 10, f"事件循环被判定阻塞占死，ticks={ticks}"


def test_bot_patrol_blocking_assess_does_not_freeze_loop(monkeypatch) -> None:
    """逐 Bot 判定阻塞：巡检轮内 tick 仍推进、报告不变。"""
    from src.ai import bot_patrol as bp

    def blocking_assess(status, queue_status, **kw):
        time.sleep(0.3)
        return {"verdict": "healthy", "reason": "ok"}

    monkeypatch.setattr(bp, "assess_pump", blocking_assess)

    class Pump:
        space_id = None

        def status(self):
            return {"state": "running"}

    async def run():
        return await bp.run_patrol_once(
            pumps={"bot-a": Pump(), "bot-b": Pump()},
            queue=object(),
            estop_fn=lambda: False,
            notifier=lambda *a, **k: {},
            anomaly_notifier=lambda *a, **k: {},
            probation_lookup=lambda bot_id: "promoted",
            goals=[],
            radar_scan=lambda **k: {},
            rss_poll=lambda **k: {},
            external_poll=lambda **k: {},
            contract_poll=lambda: {},
        )

    result, ticks = asyncio.run(_ticks_during(run()))
    assert [b["verdict"] for b in result["bots"]] == ["healthy", "healthy"]
    assert ticks >= 10, f"事件循环被逐 Bot 判定占死，ticks={ticks}"


def test_voice_wake_blocking_check_does_not_freeze_loop(monkeypatch) -> None:
    """wake/check 同步重活阻塞：tick 仍推进、结果不变。"""
    from src.gateway import voice as voice_gw
    from src.voice import wake as wake_mod

    def blocking_check(data, filename):
        time.sleep(0.8)
        return {"detected": True}

    monkeypatch.setattr(wake_mod, "check_recording", blocking_check)

    class Upload:
        filename = "recording.wav"

        async def read(self, size=-1):
            # UploadFile.read(size) capped-read contract
            assert size > len(b"fake-audio")
            return b"fake-audio"

    result, ticks = asyncio.run(_ticks_during(
        voice_gw.wake_check_endpoint(Upload())))
    assert result == {"detected": True}
    assert ticks >= 10, f"事件循环被 wake 同步重活占死，ticks={ticks}"
