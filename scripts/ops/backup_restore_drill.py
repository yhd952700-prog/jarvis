#!/usr/bin/env python3
"""备份恢复真实演练：隔离播种 -> 口令加密备份 -> 删隔离副本 -> 恢复到新目录
-> 启动网关核计数/哈希/跨 Space 隔离/审批历史。

只用隔离目录与非禁用端口，绝不动正式库/正式数据。证据 JSON 打到 stdout，
--evidence 另存。退出码 0 = 全部检查通过。

用法（cwd=仓库根）：
    TMPDIR=/tmp python scripts/ops/backup_restore_drill.py --port 18773
口令经环境变量 JARVIS_BACKUP_PASSWORD 传入（默认演练口令，仅隔离数据）。
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, signal, sqlite3
import subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
# Sole connection entry (H census batch 6): readonly counts/approval
# probes never open a (restored) store writer-capable; seed writers
# go through the writer entry (FK on, journal DELETE discipline).
from src.common.sqlite_connection import (  # noqa: E402
    connect_sqlite, connect_sqlite_readonly)
BANNED_PORTS = {9051, 9123, 8991, 8992, 8993, 9041, 9042}
CHECKS: dict = {}
EVIDENCE: dict = {"checks": CHECKS, "timings": {}}

def check(name, ok, detail=""):
    CHECKS[name] = {"ok": bool(ok), "detail": str(detail)[:300]}
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)
    return bool(ok)

def http(port, method, path, body=None, token=None, headers=None):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {}),
                 **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try: return e.code, json.loads(raw or b"{}")
        except Exception: return e.code, {"raw": raw[:200].decode("utf-8", "ignore")}

def env_for(data: Path, port: int) -> dict:
    env = dict(os.environ)
    env.update({
        "JARVIS_DATA_DIR": str(data),
        "JARVIS_WORKSPACE_ROOT": str(data / "workspace"),
        "JARVIS_WORKBENCH_DB": str(data / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(data / "company_space.db"),
        "JARVIS_PERMISSION_CENTER_DB": str(data / "permission_center.db"),
        "JARVIS_TASK_LEDGER_DB": str(data / "workspace" / "task_ledger.db"),
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data / "human_identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "drill-integrity-key",
        "JARVIS_AUTH_SECRETS_FILE": str(data / "auth_secrets.json"),
        "HOST": "127.0.0.1", "PORT": str(port),
        "JARVIS_PORT_AUTO_SWITCH": "0", "TMPDIR": "/tmp",
    })
    return env

def start_gateway(data: Path, port: int, log: Path):
    fh = open(log, "ab")
    proc = subprocess.Popen([sys.executable, "-m", "src.gateway"], cwd=REPO,
                            env=env_for(data, port), stdout=fh,
                            stderr=subprocess.STDOUT, start_new_session=True)
    proc._log_fh = fh
    deadline = time.time() + 180
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"gateway exited rc={proc.returncode}; log={log}")
        try:
            code, _ = http(port, "GET", "/v1/health")
            if code == 200: return proc
        except Exception: pass
        time.sleep(1)
    raise RuntimeError("gateway not ready in 180s")

def stop_gateway(proc):
    try: os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError): pass
    try: proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        try: os.killpg(proc.pid, signal.SIGKILL)
        except Exception: pass
        proc.wait(timeout=20)

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def db_count(db: Path, sql: str, args=()) -> int:
    if not db.exists(): return -1
    try:
        conn = connect_sqlite_readonly(db, timeout=10)
    except sqlite3.Error: return -1
    try: return conn.execute(sql, args).fetchone()[0]
    except sqlite3.Error: return -1
    finally: conn.close()

def snapshot_counts(data: Path) -> dict:
    return {
        "companies": db_count(data / "company_space.db", "SELECT COUNT(*) FROM companies"),
        "spaces": db_count(data / "company_space.db", "SELECT COUNT(*) FROM company_spaces"),
        "space_records": db_count(data / "company_space.db", "SELECT COUNT(*) FROM space_records"),
        "bots": db_count(data / "workbench.db", "SELECT COUNT(*) FROM bots"),
        "chat_sessions": db_count(data / "conversation_store.db", "SELECT COUNT(*) FROM chat_sessions"),
        "tasks": db_count(data / "workspace" / "task_ledger.db", "SELECT COUNT(*) FROM tasks"),
        "approvals": db_count(data / "permission_center.db", "SELECT COUNT(*) FROM approval_requests"),
        "approvals_approved": db_count(data / "permission_center.db",
            "SELECT COUNT(*) FROM approval_requests WHERE status='approved'"),
    }

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18773)
    ap.add_argument("--root", default="")
    ap.add_argument("--evidence", default="")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    assert args.port not in BANNED_PORTS, f"port {args.port} is banned"
    password = os.environ.get("JARVIS_BACKUP_PASSWORD") or "drill-passphrase-20261217"
    root = Path(args.root) if args.root else Path(tempfile.mkdtemp(prefix="jarvis-drill-", dir="/tmp"))
    root.mkdir(parents=True, exist_ok=True)
    data, restored = root / "data", root / "restored"
    bk = root / "backups"
    EVIDENCE["root"] = str(root); EVIDENCE["port"] = args.port
    t_all = time.perf_counter()
    proc = None
    try:
        # ---- 1. 隔离播种（真网关 HTTP） ----
        t = time.perf_counter()
        data.mkdir(parents=True, exist_ok=True)
        proc = start_gateway(data, args.port, root / "gateway-seed.log")
        # Current contract (legacy12): no register/password-login
        # routes; loopback local-session is the only entry and
        # provisions the owner. Actions run 53182121994 proved the
        # old register/login seeding 404s against today's gateway.
        code, body = http(args.port, "POST", "/v1/auth/local-session",
                          {"client": "web"},
                          headers={"Origin": f"http://127.0.0.1:{args.port}"})
        token = body.get("access_token", "")
        check("local_session_owner", code == 200 and bool(token)
              and body.get("principal") == "owner", (code, body.get("principal")))
        companies = []
        for name in ("演练公司A", "演练公司B"):
            code, body = http(args.port, "POST", "/v1/companies", {"name": name}, token)
            assert code == 201, (code, body)
            companies.append(body["company"])
        check("two_companies_two_spaces",
              len(companies) == 2 and companies[0]["space_id"] != companies[1]["space_id"],
              [c["space_id"] for c in companies])
        bots = []
        for comp, name in zip(companies, ("员工甲", "员工乙")):
            code, body = http(args.port, "POST", "/v1/workbench/bots",
                              {"name": name, "company_id": comp["company_id"]}, token)
            assert code == 201, (code, body)
            bots.append(body["bot"])
        for comp, bot, kind in ((companies[0], bots[0], "task"),
                                (companies[0], bots[0], "chat"),
                                (companies[1], bots[1], "task")):
            code, body = http(args.port, "POST",
                f"/v1/company-spaces/{comp['space_id']}/records",
                {"kind": kind, "payload": f"{kind}-drill", "bot_id": bot["id"]}, token)
            assert code == 201, (code, body)
        EVIDENCE["companies"] = companies; EVIDENCE["bots"] = [b["id"] for b in bots]
        stop_gateway(proc); proc = None

        # ---- 2. 直播种聊天/任务/审批 + 文件/配置/凭证密文哨兵 ----
        now = time.time()
        conv = data / "conversation_store.db"
        conn = connect_sqlite(str(conv))
        conn.execute("CREATE TABLE IF NOT EXISTS chat_sessions (session_id TEXT PRIMARY KEY,"
                     " agent_id TEXT NOT NULL DEFAULT 'jarvis', owner_principal TEXT NOT NULL DEFAULT '',"
                     " title TEXT NOT NULL DEFAULT '', archived INTEGER NOT NULL DEFAULT 0,"
                     " space_id TEXT, created_at REAL NOT NULL DEFAULT 0, updated_at REAL NOT NULL DEFAULT 0)")
        for comp, bot in zip(companies, bots):
            conn.execute("INSERT OR REPLACE INTO chat_sessions VALUES (?,?,?,?,0,?,?,?)",
                         (f"drill-{comp['space_id']}", bot["id"], "boss", "演练会话",
                          comp["space_id"], now, now))
        conn.commit(); conn.close()
        ledger = data / "workspace" / "task_ledger.db"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        sys.path.insert(0, str(REPO))
        os.environ["JARVIS_DATA_DIR"] = str(data)
        from src.gateway.task_ledger import TaskLedger
        TaskLedger(str(ledger))  # 建表
        conn = connect_sqlite(str(ledger))
        for i, (comp, bot) in enumerate(zip(companies, bots)):
            cols = {r[1] for r in conn.execute("PRAGMA table_info(tasks)")}
            extra = ", last_seen_at" if "last_seen_at" in cols else ""
            marks = ",?" if extra else ""
            vals = (f"drill-task-{i}", "drill-goal", f"演练任务{i}", "completed",
                    bot["id"], comp["space_id"], now) + ((now,) if extra else ())
            conn.execute("INSERT OR REPLACE INTO tasks (task_id, goal_id, title, status,"
                         f" assignee_id, space_id, updated_at{extra}) VALUES (?,?,?,?,?,?,?{marks})",
                         vals)
        conn.commit(); conn.close()
        from src.permission_center.store import PermissionCenterStore
        PermissionCenterStore(str(data / "permission_center.db"))
        conn = connect_sqlite(str(data / "permission_center.db"))
        for i, bot in enumerate(bots):
            conn.execute("INSERT OR REPLACE INTO approval_requests (request_id, agent_id, title,"
                         " status, created_at, decided_at, decided_by, decision_note)"
                         " VALUES (?,?,?,?,?,?,?,?)",
                         (f"drill-appr-{i}", bot["id"], f"演练审批{i}",
                          "approved" if i == 0 else "rejected",
                          "2026-12-17T00:00:00Z", "2026-12-17T01:00:00Z", "boss", "drill"))
        conn.commit(); conn.close()
        (data / "config").mkdir(exist_ok=True)
        (data / "config" / "drill.json").write_text('{"drill": true}')
        (data / "workspace" / "attachment.bin").write_bytes(bytes(range(256)) * 8)
        vault = data / "vault"; vault.mkdir(exist_ok=True)
        (vault / "ZHJpbGw.bin").write_bytes(b'{"nonce":"x","ct":"DRILL-CIPHER"}')
        (vault / "master.kek").write_text("DRILL-KEK-SENTINEL")
        (data / "model_config.key").write_text("DRILL-MODEL-KEY-SENTINEL")
        (data / "backup.key").write_text("DRILL-BACKUP-KEY-SENTINEL")
        before = snapshot_counts(data)
        EVIDENCE["counts_before"] = before
        EVIDENCE["attachment_sha256"] = sha256_file(data / "workspace" / "attachment.bin")
        check("seed_counts", before["companies"] == 2 and before["spaces"] == 2
              and before["bots"] >= 2 and before["chat_sessions"] >= 2
              and before["tasks"] >= 2 and before["approvals"] >= 2, before)
        EVIDENCE["timings"]["seed_seconds"] = round(time.perf_counter() - t, 3)

        # ---- 3. 口令加密备份 ----
        from src.cli.backup_commands import BackupCommandManager as CliBackupManager
        t = time.perf_counter()
        cli = CliBackupManager(backup_dir=str(bk), data_dir=str(data))
        result = cli.create_backup(encrypted=True, password=password,
                                   description="backup-restore drill")
        archive = Path(result["file_path"])
        EVIDENCE["backup"] = {k: result[k] for k in
            ("backup_id", "size_bytes", "checksum", "encrypted", "excluded_protected_files")}
        blob = archive.read_bytes()
        check("archive_encrypted_no_sentinels",
              result["encrypted"] and all(s not in blob for s in
              (b"DRILL-MODEL-KEY", b"DRILL-KEK", b"DRILL-BACKUP-KEY", b"DRILL-CIPHER")),
              f"size={result['size_bytes']}")
        EVIDENCE["timings"]["backup_seconds"] = round(time.perf_counter() - t, 3)

        # ---- 4. 删隔离副本 ----
        shutil.rmtree(data)
        check("isolated_copy_deleted", not data.exists(), data)

        # ---- 5. 失败案例：错口令 + 损坏备份，各拒一次且目标不动 ----
        t = time.perf_counter()
        cli2 = CliBackupManager(backup_dir=str(bk), data_dir=str(data))
        try:
            cli2.restore_backup(result["backup_id"], target=str(restored),
                                password="wrong-passphrase")
            check("wrong_password_refused", False, "restore unexpectedly succeeded")
        except ValueError as exc:
            check("wrong_password_refused",
                  not restored.exists() or list(restored.iterdir()) == [], exc)
        corrupt_dir = root / "corrupt-backups"; corrupt_dir.mkdir()
        corrupt = corrupt_dir / archive.name
        raw = archive.read_bytes(); corrupt.write_bytes(raw[: len(raw) // 2])
        cli3 = CliBackupManager(backup_dir=str(corrupt_dir), data_dir=str(data))
        try:
            cli3.restore_backup(result["backup_id"], target=str(restored),
                                password=password)
            check("corrupt_backup_refused", False, "restore unexpectedly succeeded")
        except ValueError as exc:
            check("corrupt_backup_refused",
                  not restored.exists() or list(restored.iterdir()) == [], exc)
        EVIDENCE["timings"]["failure_cases_seconds"] = round(time.perf_counter() - t, 3)

        # ---- 6. 恢复到新隔离目录 ----
        t = time.perf_counter()
        cli4 = CliBackupManager(backup_dir=str(bk), data_dir=str(data))
        rr = cli4.restore_backup(result["backup_id"], target=str(restored),
                                 password=password)
        EVIDENCE["restore"] = {k: rr[k] for k in
            ("files_restored", "bytes_restored", "restore_seconds")}
        after = snapshot_counts(restored)
        EVIDENCE["counts_after"] = after
        check("counts_match", after == before, f"before={before} after={after}")
        check("attachment_hash_match",
              sha256_file(restored / "workspace" / "attachment.bin")
              == EVIDENCE["attachment_sha256"])
        check("config_and_vault_cipher_restored",
              (restored / "config" / "drill.json").exists()
              and (restored / "vault" / "ZHJpbGw.bin").exists())
        check("keys_not_restored",
              not (restored / "model_config.key").exists()
              and not (restored / "backup.key").exists()
              and not (restored / "vault" / "master.kek").exists())
        EVIDENCE["timings"]["restore_seconds"] = round(time.perf_counter() - t, 3)

        # ---- 7. 恢复后启动网关核隔离/审批历史 ----
        t = time.perf_counter()
        proc = start_gateway(restored, args.port, root / "gateway-restored.log")
        code, body = http(args.port, "POST", "/v1/auth/local-session",
                          {"client": "web"},
                          headers={"Origin": f"http://127.0.0.1:{args.port}"})
        token2 = body.get("access_token", "")
        check("restored_local_session", code == 200 and bool(token2)
              and body.get("principal") == "owner", code)
        code, body = http(args.port, "GET", "/v1/companies", token=token2)
        names = sorted(c["name"] for c in body.get("companies", []))
        check("restored_companies", names == ["演练公司A", "演练公司B"], names)
        a, b = companies
        code, body = http(args.port, "GET",
                          f"/v1/workbench/bots?space_id={a['space_id']}", token=token2)
        ids_a = [x["id"] for x in body.get("bots", [])]
        code2, body2 = http(args.port, "GET",
                            f"/v1/company-spaces/{b['space_id']}/records", token=token2)
        check("cross_space_isolation",
              bots[0]["id"] in ids_a and bots[1]["id"] not in ids_a
              and body2.get("count") == 1,
              f"bots_in_a={ids_a} records_in_b={body2.get('count')}")
        code, _ = http(args.port, "GET",
                       f"/v1/workbench/bots/{bots[0]['id']}?space_id={b['space_id']}",
                       token=token2)
        check("cross_space_single_404", code == 404, code)
        conn = connect_sqlite_readonly(restored / 'permission_center.db')
        rows = conn.execute("SELECT request_id, status, decided_by FROM approval_requests"
                            " WHERE request_id LIKE 'drill-appr-%' ORDER BY request_id").fetchall()
        conn.close()
        check("approval_history_restored",
              rows == [("drill-appr-0", "approved", "boss"),
                       ("drill-appr-1", "rejected", "boss")], rows)
        stop_gateway(proc); proc = None
        EVIDENCE["timings"]["restored_gateway_seconds"] = round(time.perf_counter() - t, 3)
    except Exception as exc:
        EVIDENCE["error"] = f"{type(exc).__name__}: {exc}"
        check("drill_completed_without_exception", False, EVIDENCE["error"])
        raise
    finally:
        if proc is not None: stop_gateway(proc)
        EVIDENCE["timings"]["total_seconds"] = round(time.perf_counter() - t_all, 3)
        ok = bool(CHECKS) and all(c["ok"] for c in CHECKS.values())
        EVIDENCE["ok"] = ok
        print(json.dumps(EVIDENCE, ensure_ascii=False, indent=2))
        if args.evidence:
            Path(args.evidence).write_text(json.dumps(EVIDENCE, ensure_ascii=False, indent=2))
        if not args.keep and not args.root:
            shutil.rmtree(root, ignore_errors=True)
    return 0 if EVIDENCE["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
