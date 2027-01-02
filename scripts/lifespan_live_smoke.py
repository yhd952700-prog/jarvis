#!/usr/bin/env python3
"""lifespan 启动挂载真网关 live 冒烟（n 批第 1 线）。

在真网关进程上验证 m 批两件启动挂载（此前只有单测/py_compile）：
(a) claim sweeper gateway lifespan 装配：零 HTTP 流量下启动即扫一轮
    （过期 claimed 回收、老终态行保留清理、finalized 绝不动），
    且短间隔 env 下定期回收真触发；
(b) 草稿 shingle 回填启动挂载：启动真执行（旧草稿补 shingle+备份），
    挂载失败（技能库损坏）不阻断启动且日志诚实留痕；
(c) SIGKILL 硬杀重启后不双删/不双 finalize、批准不复活、回填幂等；
(d) 桌面 1440 + 手机 390 headless 打开工作台零 pageerror（live 模式，
    与单文件原型分开标注）。

隔离端口 + 临时数据目录，绝不动现网真实库；冒烟临时数据事后清理。
用法（cwd=仓库根，python=项目 venv）：
    python scripts/lifespan_live_smoke.py [--port 18761] [--evidence out.json]
退出码 0 = 全部检查通过；证据 JSON 打到 stdout（--evidence 另存文件）。
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from src.common.sqlite_connection import (  # noqa: E402
    connect_sqlite,
    connect_sqlite_readonly,
)
CHECKS: dict = {}
EVIDENCE: dict = {"checks": CHECKS}


def check(name: str, ok: bool, detail: str = "") -> bool:
    CHECKS[name] = {"ok": bool(ok), "detail": detail}
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)
    return bool(ok)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def db_rows(db_path: str, sql: str, args=()):
    conn = connect_sqlite_readonly(db_path, timeout=5)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def claim_state(db_path: str, claim_id: str):
    rows = db_rows(db_path,
                   "SELECT state FROM approval_claims WHERE claim_id=?",
                   (claim_id,))
    return rows[0][0] if rows else None


def audit_count(db_path: str, kind: str) -> int:
    return db_rows(db_path,
                   "SELECT COUNT(*) FROM audit_events WHERE kind=?",
                   (kind,))[0][0]


def wait_until(fn, timeout: float, interval: float = 0.25):
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = fn()
        if value:
            return value
        time.sleep(interval)
    return fn()


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def seed(root: str) -> dict:
    """种子：过期 claimed / finalized / 老终态 / 新终态 claim + 旧草稿。"""
    data = os.path.join(root, "data")
    ws = os.path.join(root, "ws")
    os.makedirs(data, exist_ok=True)
    os.makedirs(ws, exist_ok=True)
    os.environ["JARVIS_DATA_DIR"] = data
    os.environ["JARVIS_WORKSPACE_ROOT"] = ws
    db_path = os.path.join(data, "permission_center.db")
    os.environ["JARVIS_PERMISSION_CENTER_DB"] = db_path
    sys.path.insert(0, REPO)

    from src.permission_center.store import PermissionCenterStore

    PermissionCenterStore(db_path)  # 建表
    now = datetime.now(timezone.utc)
    past = iso(now - timedelta(hours=2))
    old = iso(now - timedelta(days=40))
    conn = connect_sqlite(db_path)
    requests = [
        # (request_id, consumed_at)
        ("req-expired-claim", past),
        ("req-finalized", past),
        ("req-old-terminal", old),
        ("req-fresh-terminal", iso(now)),
        ("req-periodic", None),  # 定期扫阶段再插 claim
    ]
    for rid, consumed in requests:
        conn.execute(
            "INSERT INTO approval_requests (request_id, agent_id, title,"
            " status, created_at, decided_at, consumed_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (rid, "jarvis", f"smoke {rid}", "approved", past, past, consumed))
    claims = [
        # claim_id, request_id, state, claimed, expires, consumed,
        # finalized, released, completed
        ("claim-expired", "req-expired-claim", "claimed",
         past, past, past, None, None, None),
        ("claim-finalized", "req-finalized", "finalized",
         past, past, past, past, None, None),
        ("claim-old-terminal", "req-old-terminal", "completed",
         old, old, old, old, None, old),
        ("claim-fresh-terminal", "req-fresh-terminal", "completed",
         iso(now), iso(now), iso(now), iso(now), None, iso(now)),
    ]
    conn.executemany(
        "INSERT INTO approval_claims (claim_id, request_id, agent_id, kind,"
        " state, claimed_at, expires_at, consumed_at, finalized_at,"
        " released_at, completed_at) VALUES (?,?,?,'tool',?,?,?,?,?,?,?)",
        [(c[0], c[1], "jarvis") + c[2:] for c in claims])
    conn.commit()
    conn.close()

    # 旧草稿：有指纹、无 shingle（shingle 上线前口径，同回填单测造法）
    from src.ai.skill_learn import build_skill_draft
    from src.gateway.skill_draft_auto import evidence_fingerprints
    from src.gateway.skill_draft_review import build_goal_retrospective
    from src.gateway.skill_store import SkillStore

    summary = "先按日汇总全月流水，再逐笔核对差异，月度对账报表已产出"
    review = build_goal_retrospective({
        "goal_id": "goal-smoke-old", "state": "completed",
        "natural_language": "月度对账", "assigned_agent": "employee-1",
        "completed_at": 1765900000.0,
        "evaluation": {"outcome": "success", "summary": summary},
        "tasks": [{"id": "t1", "name": "汇总流水", "status": "completed",
                   "result": summary, "verification": "verified",
                   "score": 0.9}],
    })
    draft = build_skill_draft(task_title=review["title"],
                              result_text=review["text"],
                              task_id="goal-smoke-old")
    store = SkillStore()
    record = store.create(
        name=draft["name"], description=draft["description"],
        source="learned", content=draft["content"], enabled=False,
        fmt="agentskills",
        metadata={
            "origin": "skill_learn", "status": "draft",
            "slug": draft["slug"], "grade": draft["grade"],
            "auto_trigger": True, "auto_event": "retrospective_completed",
            "auto_source_id": "goal-smoke-old",
            "review_source_kind": "goal",
            "review_source_id": "goal-smoke-old",
            "review_outcome": "succeeded",
            "review_evidence_fingerprints": evidence_fingerprints(
                review["evidence_texts"]),
        })
    return {"data": data, "ws": ws, "db": db_path,
            "skills_path": store.path, "draft_id": record["id"]}


def start_gateway(root: str, port: int, log_name: str) -> subprocess.Popen:
    env = dict(os.environ)
    env.update({
        "JARVIS_DATA_DIR": os.path.join(root, "data"),
        "JARVIS_WORKSPACE_ROOT": os.path.join(root, "ws"),
        "JARVIS_PERMISSION_CENTER_DB": os.path.join(
            root, "data", "permission_center.db"),
        "HOST": "127.0.0.1",
        "PORT": str(port),
        "JARVIS_PORT_AUTO_SWITCH": "0",
        "JARVIS_CLAIM_SWEEP_INTERVAL_SECONDS": "2",
        "TMPDIR": "/tmp",
    })
    log = open(os.path.join(root, log_name), "ab")
    proc = subprocess.Popen(
        [sys.executable, "-m", "src.gateway"],
        cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT,
        start_new_session=True)
    proc._smoke_log = log  # type: ignore[attr-defined]
    return proc


def kill_gateway(proc: subprocess.Popen, port: int, hard: bool = True):
    try:
        os.killpg(proc.pid, signal.SIGKILL if hard else signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass
    wait_until(lambda: not port_open(port), timeout=15)


def read_log(root: str, name: str) -> str:
    try:
        with open(os.path.join(root, name), "r", encoding="utf-8",
                  errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def headless_check(port: int, root: str) -> None:
    """桌面 1440 + 手机 390 同源抽查（live 模式，非单文件原型）。"""
    # Actions face (database-f93d236e8785): the workflow installs
    # playwright+chromium into the project venv and points
    # JARVIS_SMOKE_HEADLESS_PYTHON at it; local default stays the
    # tools venv. Missing interpreter still fails the check --
    # headless is never silently skipped.
    tools_python = os.environ.get("JARVIS_SMOKE_HEADLESS_PYTHON") or \
        os.path.expanduser("~/workspace/tools-venv/bin/python")
    if not os.path.exists(tools_python):
        check("headless_available", False,
              f"playwright python 缺失: {tools_python}")
        return
    script = (
        "import json,sys\n"
        "from playwright.sync_api import sync_playwright\n"
        "port=sys.argv[1]; out={}\n"
        "with sync_playwright() as p:\n"
        "    b=p.chromium.launch()\n"
        "    for name,w,h in [('desktop1440',1440,900),('mobile390',390,844)]:\n"
        "        page=b.new_page(viewport={'width':w,'height':h})\n"
        "        errs=[]\n"
        "        page.on('pageerror', lambda e: errs.append(str(e)))\n"
        "        page.goto(f'http://127.0.0.1:{port}/?live=1',"
        " wait_until='domcontentloaded', timeout=30000)\n"
        "        page.wait_for_timeout(4000)\n"
        "        out[name]={'pageerrors':errs,'title':page.title(),"
        "'body_len':len(page.inner_text('body'))}\n"
        "        page.close()\n"
        "    b.close()\n"
        "print(json.dumps(out))\n"
    )
    proc = subprocess.run([tools_python, "-c", script, str(port)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        check("headless_desktop1440_zero_pageerror", False,
              proc.stderr.strip()[-300:])
        check("headless_mobile390_zero_pageerror", False, "同上")
        return
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    EVIDENCE["headless_live_mode"] = result
    for name in ("desktop1440", "mobile390"):
        info = result.get(name, {})
        check(f"headless_{name}_zero_pageerror",
              not info.get("pageerrors") and info.get("body_len", 0) > 0,
              f"pageerrors={info.get('pageerrors')} "
              f"body_len={info.get('body_len')}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18761)
    parser.add_argument("--evidence", default="")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    port = args.port
    root = tempfile.mkdtemp(prefix="jarvis-lifespan-smoke-", dir="/tmp")
    EVIDENCE["tmp_root"] = root
    proc = None
    try:
        seeded = seed(root)
        db = seeded["db"]
        check("seed_expired_claimed",
              claim_state(db, "claim-expired") == "claimed")

        # ---- (a)+(b) 启动：零 HTTP 流量，靠 DB/文件变化证明挂载 ----
        proc = start_gateway(root, port, "gateway1.log")
        up = wait_until(lambda: port_open(port), timeout=90)
        check("gateway_starts", bool(up), f"port={port}")
        released = wait_until(
            lambda: claim_state(db, "claim-expired") == "released",
            timeout=60)
        check("startup_sweep_releases_expired_claimed_zero_traffic",
              bool(released))
        purged = wait_until(
            lambda: claim_state(db, "claim-old-terminal") is None,
            timeout=30)
        check("startup_sweep_purges_old_terminal", bool(purged))
        check("finalized_untouched_by_sweep",
              claim_state(db, "claim-finalized") == "finalized")
        check("fresh_terminal_kept",
              claim_state(db, "claim-fresh-terminal") == "completed")
        consumed = db_rows(
            db, "SELECT consumed_at FROM approval_requests"
                " WHERE request_id='req-finalized'")[0][0]
        check("finalized_approval_not_revived", consumed is not None,
              f"consumed_at={consumed}")
        check("audit_reconciled_recorded",
              audit_count(db, "approval_claim_reconciled") >= 1,
              f"count={audit_count(db, 'approval_claim_reconciled')}")
        check("audit_retention_purged_recorded",
              audit_count(db, "approval_claim_retention_purged") == 1,
              f"count={audit_count(db, 'approval_claim_retention_purged')}")

        def draft_meta():
            with open(seeded["skills_path"], encoding="utf-8") as fh:
                doc = json.load(fh)
            for rec in doc["skills"].values():
                if rec.get("id") == seeded["draft_id"]:
                    return rec.get("metadata") or {}
            return {}

        meta = wait_until(
            lambda: (draft_meta().get("review_evidence_shingles")
                     and draft_meta()) or None, timeout=30) or {}
        check("startup_shingle_backfill_executed",
              bool(meta.get("review_evidence_shingles")),
              f"shingles={len(meta.get('review_evidence_shingles') or [])} "
              f"marker={meta.get('review_shingle_backfill')}")
        check("backfill_status_unchanged",
              meta.get("status") == "draft")
        backups = glob.glob(seeded["skills_path"] + ".bak-shingle-backfill-*")
        check("backfill_backup_written", len(backups) == 1,
              f"backups={len(backups)}")
        # 成功痕迹以 marker+备份为准：lifespan 成功行是 logger.info，
        # 默认日志级别（WARNING）不落盘——失败行是 warning，已在
        # 损坏库阶段验证留痕。此处如实记录 info 行是否可见。
        log1 = read_log(root, "gateway1.log")
        EVIDENCE["backfill_info_log_visible_at_default_level"] = (
            "草稿 shingle 存量回填完成" in log1)
        check("backfill_trace_marker_and_backup",
              bool(meta.get("review_shingle_backfill")) and len(backups) == 1,
              "info_log_visible="
              f"{EVIDENCE['backfill_info_log_visible_at_default_level']}")

        # ---- (a) 定期回收：运行中插入过期 claimed，零 HTTP 等回收 ----
        now = datetime.now(timezone.utc)
        past = iso(now - timedelta(hours=1))
        conn = connect_sqlite(db, timeout=10)
        conn.execute(
            "UPDATE approval_requests SET consumed_at=? WHERE request_id=?",
            (past, "req-periodic"))
        conn.execute(
            "INSERT INTO approval_claims (claim_id, request_id, agent_id,"
            " kind, state, claimed_at, expires_at, consumed_at)"
            " VALUES ('claim-periodic','req-periodic','jarvis','tool',"
            "'claimed',?,?,?)", (past, past, past))
        conn.commit()
        conn.close()
        periodic = wait_until(
            lambda: claim_state(db, "claim-periodic") == "released",
            timeout=30)
        check("periodic_sweep_releases_without_traffic", bool(periodic),
              "interval env=2s")

        # ---- (d) headless 同源抽查（live 模式） ----
        headless_check(port, root)

        # ---- (c) SIGKILL 硬杀重启：不双删/不双 finalize/不复活 ----
        audit_before = {
            kind: audit_count(db, kind) for kind in (
                "approval_claim_reconciled",
                "approval_claim_retention_purged")}
        kill_gateway(proc, port, hard=True)
        proc = start_gateway(root, port, "gateway2.log")
        up2 = wait_until(lambda: port_open(port), timeout=90)
        check("gateway_restarts_after_sigkill", bool(up2))
        time.sleep(6)  # ≥2 个 sweep 周期（2s），给双删/双 finalize 机会
        check("no_double_purge_after_sigkill",
              claim_state(db, "claim-old-terminal") is None
              and audit_count(db, "approval_claim_retention_purged")
              == audit_before["approval_claim_retention_purged"],
              f"purge_audit={audit_count(db, 'approval_claim_retention_purged')}"
              f" before={audit_before['approval_claim_retention_purged']}")
        check("no_double_finalize_or_release_after_sigkill",
              claim_state(db, "claim-finalized") == "finalized"
              and claim_state(db, "claim-expired") == "released"
              and claim_state(db, "claim-periodic") == "released"
              and audit_count(db, "approval_claim_reconciled")
              == audit_before["approval_claim_reconciled"],
              f"reconcile_audit={audit_count(db, 'approval_claim_reconciled')}"
              f" before={audit_before['approval_claim_reconciled']}")
        consumed2 = db_rows(
            db, "SELECT consumed_at FROM approval_requests"
                " WHERE request_id='req-finalized'")[0][0]
        check("approval_not_revived_after_sigkill", consumed2 is not None)
        backups2 = glob.glob(seeded["skills_path"] + ".bak-shingle-backfill-*")
        check("backfill_idempotent_after_sigkill",
              len(backups2) == len(backups)
              and bool(draft_meta().get("review_evidence_shingles")),
              f"backups={len(backups2)}")
        kill_gateway(proc, port, hard=True)
        proc = None

        # ---- (b) 挂载失败不阻断启动：技能库损坏 ----
        root2 = os.path.join(root, "broken")
        os.makedirs(os.path.join(root2, "data"), exist_ok=True)
        os.makedirs(os.path.join(root2, "ws"), exist_ok=True)
        with open(os.path.join(root2, "ws", "jarvis_skills.json"), "w",
                  encoding="utf-8") as fh:
            fh.write("{broken json")
        proc = start_gateway(root2, port + 1, "gateway-broken.log")
        up3 = wait_until(lambda: port_open(port + 1), timeout=90)
        status = None
        if up3:
            try:
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port + 1}/v1/health",
                        timeout=10) as resp:
                    status = resp.status
            except urllib.error.HTTPError as exc:
                status = exc.code
            except Exception as exc:  # noqa: BLE001
                status = type(exc).__name__
        check("backfill_failure_does_not_block_startup", bool(up3),
              f"health_status={status}")
        log3 = read_log(root2, "gateway-broken.log")
        check("backfill_failure_honestly_logged",
              "shingle backfill startup failed" in log3
              or "回填失败" in log3)
        kill_gateway(proc, port + 1, hard=True)
        proc = None
    finally:
        if proc is not None:
            kill_gateway(proc, port, hard=True)
        EVIDENCE["passed"] = sum(1 for c in CHECKS.values() if c["ok"])
        EVIDENCE["total"] = len(CHECKS)
        if args.evidence:
            with open(args.evidence, "w", encoding="utf-8") as fh:
                json.dump(EVIDENCE, fh, ensure_ascii=False, indent=2)
        if EVIDENCE["passed"] == EVIDENCE["total"]:
            print(f"LIFESPAN_SMOKE_EVIDENCE passed={EVIDENCE['passed']} "
                  f"total={EVIDENCE['total']}")
        print(json.dumps({"passed": EVIDENCE["passed"],
                          "total": EVIDENCE["total"],
                          "failed": [k for k, v in CHECKS.items()
                                     if not v["ok"]]}, ensure_ascii=False))
        if not args.keep:
            shutil.rmtree(root, ignore_errors=True)
    return 0 if EVIDENCE["passed"] == EVIDENCE["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
