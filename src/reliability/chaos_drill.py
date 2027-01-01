"""故障自愈演练（后端建议 D-20）：杀进程 / 断网 / 磁盘满 / 数据库锁。

唯一权威实现。安全边界（硬性）：

* 全部场景只在 ``tempfile.TemporaryDirectory`` 隔离目录内的替身
  （子进程、回环端口、临时文件、临时 SQLite 库）上执行；
  绝不杀真实进程、绝不断真实网络、绝不填真实磁盘、
  绝不锁真实数据库，真数据零触碰。
* 磁盘满用既有 ``src.common.disk_pressure.probe_write`` 的
  ``min_free_bytes`` 阈值注入 ENOSPC（成熟分类器
  ``is_disk_full_error`` 裁定），报告中如实标注为阈值模拟，
  不冒充真实填盘。
* 恢复判定用既有成熟面：``atomic_write_text``（原子写）、
  ``is_database_busy``（锁分类）、回环 HTTP 真请求、子进程
  重启后读回持久计数。没有第二套账本：报告由调用方写入
  ops 单账本（``OpsStateStore``），本模块不落盘。
* 演练判定（就绪/计数递增/断网队列/恢复/磁盘分类/
  锁 busy 与行数完整性/场景成败与 detail 来源/错误
  300 截断/duration 取整/报告 counts 与分档）唯一
  权威是 TS 核心 ``sidecar/src/chaos-drill-
  judgement.ts``（IPC ``chaos.drill``，dual161 A）；
  本模块只做替身 IO 与 typed facts 提取，错误/detail
  原文不进 IPC 本地回填，核心不可用 fail-closed
  不产报告，契约错误绝不吞成 failed 场景。
"""
from __future__ import annotations

import json
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List

from src.common.atomic_write import atomic_write_text, is_database_busy, load_json_file
from src.common.disk_pressure import is_disk_full_error, probe_write
from src.common.redaction import contains_secret, redact_text
from src.common.sqlite_connection import connect_sqlite
from src.common.simulation_value import (
    CHAOS_SCENARIOS, chaos_error_text,
    chaos_passed_evidence_or_none, chaos_text_or_none,
    chaos_verdict_or_none)
from src.dual_engine import chaos_drill_judgement as _contract
from src.dual_engine.chaos_drill_judgement import judge as _judge

SCENARIO_IDS = tuple(sid for sid, _label in CHAOS_SCENARIOS)
# drill-check-b 20261227: child readiness is bounded; a child that
# never signals ready must not hang the drill (gateway request).
_SPAWN_READY_TIMEOUT_S = 10.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _num_fact(value: Any) -> Dict[str, Any]:
    """Typed numeric fact for IPC; the value itself stays local."""
    if isinstance(value, bool):
        return {"kind": "bool", "num": "1" if value else "0"}
    if isinstance(value, int):
        return {"kind": "int", "num": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "num": repr(value)}
    if isinstance(value, str):
        return {"kind": "str", "num": ""}
    if isinstance(value, list):
        return {"kind": "list", "num": ""}
    if isinstance(value, dict):
        return {"kind": "dict", "num": ""}
    if value is None:
        return {"kind": "none", "num": ""}
    return {"kind": type(value).__name__, "num": ""}


def _check(method: str, params: Dict[str, Any],
           messages: Dict[str, str]) -> None:
    """One TS verdict; failure raises the original local message."""
    outcome = chaos_verdict_or_none(_judge(method, params),
                                    method, params)
    if outcome is None:
        raise _contract.ChaosDrillContractError(
            "chaos drill verdict shape is invalid (fail-closed)")
    if outcome.get("error_kind") == "TypeError":
        kind = str(outcome.get("error_before_kind") or "")
        if kind in ("str", "list"):
            raise TypeError(
                f'can only concatenate {kind} (not "int") to {kind}')
        py_kind = {"none": "NoneType", "dict": "dict"}.get(kind, kind)
        raise TypeError(
            "unsupported operand type(s) for +: "
            f"'{py_kind}' and 'int'")
    if outcome.get("ok") is not True:
        raise RuntimeError(messages[str(outcome.get("failure"))])


def _scenario(sid: str, label: str, fn: Callable[[Path], Dict[str, Any]],
              root: Path) -> Dict[str, Any]:
    started = time.monotonic()
    failed = False
    error_text = ""
    detail_present = False
    detail_value: Any = None
    try:
        raw = fn(root / sid)
        # drill-check-b 20261227: evidence/detail are judged by the
        # sole simulation authority before they can read passed;
        # container secret repr / unbounded blobs never ride into
        # the report (the ledger judge would reject the whole
        # report and crash recording instead of failing one scene).
        if type(raw) is not dict:
            raise ValueError("chaos drill evidence shape is invalid")
        raw = dict(raw)
        _missing = object()
        raw_detail = raw.pop("detail", _missing)
        # simulation-check-b: passed evidence is non-empty with
        # no error key, else this scene fails -- never the whole
        # report at recording time.
        judged_evidence = chaos_passed_evidence_or_none(raw)
        if judged_evidence is None:
            raise ValueError("chaos drill evidence shape is invalid")
        evidence = judged_evidence
        if raw_detail is not _missing and raw_detail != "":
            detail_value = chaos_text_or_none(raw_detail, 512)
            if detail_value is None:
                raise ValueError(
                    "chaos drill evidence shape is invalid")
            detail_present = True
    except _contract.ChaosDrillContractError:
        raise  # 核心不可用 fail-closed，绝不吞成 failed 场景
    except Exception as exc:  # noqa: BLE001 - 演练失败如实入报告，不抛
        failed = True
        # simulation-check-b: single-line only; a newline in the
        # message lost the whole report at the report judge.
        error_text = chaos_error_text(
            redact_text(f"{type(exc).__name__}: {exc}"))
        # chaos-check-b: if redaction still leaves secret-shaped
        # text, keep only the exception type; the report judge
        # rejects secret text and must not lose the whole report.
        if contains_secret(error_text):
            error_text = f"{type(exc).__name__}: [redacted]"
        evidence = {}
        detail_present = False
        detail_value = None
    scenario_params = {
        "failed": failed,
        "detail_present": detail_present,
        "error_len": len(error_text),
        "elapsed_ms": repr((time.monotonic() - started) * 1000),
    }
    outcome = chaos_verdict_or_none(
        _judge("scenario", scenario_params),
        "scenario", scenario_params)
    if outcome is None:
        raise _contract.ChaosDrillContractError(
            "chaos drill verdict shape is invalid (fail-closed)")
    if failed:
        evidence = {"error": error_text[:outcome["error_keep"]]}
    detail = {
        "evidence": lambda: detail_value,
        "default": lambda: "恢复验证通过",
        "failed": lambda: "演练未通过，见 evidence.error",
    }[outcome["detail_source"]]()
    return {
        "id": sid,
        "label": label,
        "status": outcome["status"],
        "detail": detail,
        "evidence": evidence,
        "duration_ms": outcome["duration_ms"],
    }


def _drill_process_kill(work: Path) -> Dict[str, Any]:
    """杀替身子进程 -> 重启 -> 持久计数不丢且继续递增。"""
    work.mkdir(parents=True)
    state = work / "counter.json"
    child = (
        "import json,sys,time,pathlib;"
        "p=pathlib.Path(sys.argv[1]);"
        "n=json.loads(p.read_text())['count'] if p.exists() else 0;"
        "p.write_text(json.dumps({'count':n+1}));"
        "print('ready',flush=True);time.sleep(60)"
    )

    def spawn(min_count: int = -1) -> subprocess.Popen:
        proc = subprocess.Popen(
            [sys.executable, "-c", child, str(state)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Bounded readiness: the child writes the counter before
        # printing ready; poll for that write with a deadline
        # instead of an unbounded pipe readline.
        deadline = time.monotonic() + _SPAWN_READY_TIMEOUT_S
        ready = False
        while time.monotonic() < deadline:
            if proc.poll() is None and state.is_file():
                try:
                    count = load_json_file(state)["count"]
                except Exception:  # noqa: BLE001 - mid-write, retry
                    count = None
                if type(count) is int and count > min_count:
                    ready = True
                    break
            if proc.poll() is not None:
                break
            time.sleep(0.02)
        try:
            _check("spawn_ready", {"ready_present": ready},
                   {"not_ready": "替身子进程未就绪"})
        except BaseException:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:  # noqa: BLE001 - cleanup best effort
                pass
            raise
        return proc

    first = spawn()
    try:
        before = load_json_file(state)["count"]
    finally:
        first.kill()  # 只杀本演练刚拉起的替身子进程
        try:
            first.wait(timeout=10)
        except Exception:  # noqa: BLE001 - cleanup best effort
            pass
    second = spawn(min_count=before if type(before) is int else -1)
    try:
        after = load_json_file(state)["count"]
    finally:
        second.kill()
        try:
            second.wait(timeout=10)
        except Exception:  # noqa: BLE001 - cleanup best effort
            pass
    _check("process_count",
           {"before": _num_fact(before), "after": _num_fact(after)},
           {"count": f"重启后计数异常 before={before} after={after}"})
    return {"detail": "替身进程被杀后重启，持久计数不丢并继续递增",
            "count_before_kill": before, "count_after_restart": after,
            "killed_pid_was_drill_child": True}


def _drill_network_outage(work: Path) -> Dict[str, Any]:
    """回环端口无服务（断网替身）-> 待发队列保留 -> 服务恢复后送达。"""
    work.mkdir(parents=True)
    queue = work / "pending.json"
    atomic_write_text(queue, json.dumps({"pending": ["drill-message"]}))
    # 取一个已释放的回环端口作为“断网”替身：连接必然被拒。
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        dead_port = probe.getsockname()[1]
    outage_error = ""
    # ci38: loopback drill must bypass env proxy -- a proxy
    # answering for the dead port (or refusing the live one)
    # made the drill fail on proxied CI runners.
    _opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}))
    try:
        _opener.open(
            f"http://127.0.0.1:{dead_port}/", timeout=2).read(65536)
    except Exception as exc:  # noqa: BLE001 - 断网期失败即预期
        outage_error = type(exc).__name__
    _check("network_outage", {
        "error_present": bool(outage_error),
        "queue_preserved": bool(outage_error) and load_json_file(queue)["pending"]
        == ["drill-message"],
    }, {"reachable": "断网替身端口竟然可达，演练前提不成立",
        "queue_lost": "断网期间待发队列丢失"})

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - http.server 约定名
            body = b'{"ok":true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):  # 静默
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with _opener.open(
                f"http://127.0.0.1:{server.server_address[1]}/",
                timeout=5) as resp:
            payload = json.loads(resp.read(65536).decode("utf-8"))
            if type(payload) is not dict:
                payload = {}
    finally:
        server.shutdown()
        server.server_close()
    _check("network_recovered",
           {"ok_is_true": payload.get("ok") is True},
           {"not_recovered": "恢复后回环请求未成功"})
    atomic_write_text(queue, json.dumps({"pending": []}))
    return {"detail": "断网期请求失败且待发队列保留，恢复后请求成功并清空队列",
            "outage_error": outage_error, "recovered": True,
            "pending_after_recovery": 0}


def _drill_disk_full(work: Path) -> Dict[str, Any]:
    """阈值注入 ENOSPC -> 分类器识别 -> 原文件不损坏 -> 恢复后原子写成功。"""
    work.mkdir(parents=True)
    target = work / "state.txt"
    atomic_write_text(target, "before")
    classified = False
    try:
        # 阈值模拟磁盘满：不写满任何真实磁盘，只触发既有探针的 ENOSPC。
        probe_write(work, min_free_bytes=10**18)
    except OSError as exc:
        classified = is_disk_full_error(exc)
    _check("disk", {
        "classified": classified,
        "intact": classified
        and target.read_text(encoding="utf-8") == "before",
    }, {"not_classified": "磁盘满模拟未被 is_disk_full_error 识别",
        "damaged": "磁盘满期间原文件被损坏"})
    atomic_write_text(target, "after")
    if target.read_text(encoding="utf-8") != "after":
        raise RuntimeError("恢复后原子写未生效")
    return {"detail": "磁盘满（阈值模拟）被正确分类，原文件完好，恢复后原子写成功",
            "simulation": "probe_write min_free_bytes threshold (ENOSPC)",
            "classified_disk_full": True, "prior_content_intact": True}


def _drill_db_lock(work: Path) -> Dict[str, Any]:
    """临时库独占锁 -> 写被拒且分类为 busy -> 释放后写成功、完整性 ok。"""
    work.mkdir(parents=True)
    db = work / "drill.db"
    # Terminal disposition (census batch 9 audit, database-0840cb322792):
    # the holder has no short-timeout need, so it rides the sole
    # connection entry; only the writer stays deliberately bare --
    # 路线H登记不迁: 短 timeout=0.2 制造锁竞争, 单入口
    # busy_timeout=10000 会掩盖 busy 分类, 迁入即毁演练目的。
    holder = connect_sqlite(str(db), timeout=5)
    writer = sqlite3.connect(str(db), timeout=0.2)
    try:
        holder.execute("CREATE TABLE t (v TEXT)")
        holder.commit()
        holder.execute("BEGIN EXCLUSIVE")
        holder.execute("INSERT INTO t VALUES ('held')")
        busy = False
        try:
            writer.execute("INSERT INTO t VALUES ('blocked')")
            writer.commit()
        except sqlite3.OperationalError as exc:
            busy = is_database_busy(exc)
            writer.rollback()
        _check("db_busy", {"busy": busy},
               {"not_busy": "数据库锁未被 is_database_busy 识别"})
        holder.commit()  # 释放独占锁
        writer.execute("INSERT INTO t VALUES ('after')")
        writer.commit()
        rows = writer.execute("SELECT COUNT(*) FROM t").fetchone()[0]
        integrity = writer.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        holder.close()
        writer.close()
    _check("db_recovered", {
        "rows": _num_fact(rows),
        "integrity_ok": integrity == "ok",
    }, {"rows_integrity":
        f"锁释放后数据异常 rows={rows} integrity={integrity}"})
    return {"detail": "临时库锁定期写被拒并分类为 busy，释放后写成功且完整性 ok",
            "classified_busy": True, "rows_after_recovery": rows,
            "integrity_check": integrity}


_DRILL_FNS = {
    "process_kill": _drill_process_kill,
    "network_outage": _drill_network_outage,
    "disk_full": _drill_disk_full,
    "db_lock": _drill_db_lock,
}
_DRILLS: List[tuple] = [
    (sid, label, _DRILL_FNS[sid]) for sid, label in CHAOS_SCENARIOS]


def run_chaos_drill() -> Dict[str, Any]:
    """跑四项隔离演练并返回报告（不落盘；落盘走 ops 单账本）。"""
    started_at = _now()
    with tempfile.TemporaryDirectory(prefix="jarvis-chaos-drill-") as tmp:
        root = Path(tmp)
        scenarios = [_scenario(sid, label, fn, root)
                     for sid, label, fn in _DRILLS]
    report_params = {"statuses": [s["status"] for s in scenarios]}
    outcome = chaos_verdict_or_none(
        _judge("report", report_params), "report", report_params)
    if outcome is None:
        raise _contract.ChaosDrillContractError(
            "chaos drill verdict shape is invalid (fail-closed)")
    return {
        "schema": "jarvis.chaos-drill/v1",
        "drill_id": uuid.uuid4().hex[:16],
        "started_at": started_at,
        "finished_at": _now(),
        "isolated": True,
        "real_data_touched": False,
        "isolation": "temporary directory stand-ins only",
        "scenarios": scenarios,
        "counts": outcome["counts"],
        "tier": outcome["tier"],
    }


__all__ = ["SCENARIO_IDS", "run_chaos_drill"]
