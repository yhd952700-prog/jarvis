"""Cold-start + audit fsync re-measurement (batch t4).

Usage (from repo root, TMPDIR=/tmp):
    python scripts/measure_coldstart_fsync.py --work <dir> [--port 18761]
        [--fresh-runs 3] [--existing-runs 3] [--audit-n 100] [--skip-coldstart]

The work dir MUST be on the same filesystem as the real data dir
(/home, btrfs + user quota) or the fsync numbers are meaningless;
putting the audit DB on tmpfs would fake the result. Gateway runs use
isolated data dirs under --work; nothing touches real user data.
Ready = first HTTP 200 from /v1/ready (also records /v1/health, /ui2/).

Batch 3 (database-ce278eaeecfd): the work-dir filesystem is read
from /proc/mounts and recorded; tmpfs/overlay/ramfs work dirs are
refused (exit 2) unless --allow-non-target-filesystem is passed
explicitly, in which case the evidence line says
target_filesystem=False and the numbers must not be quoted as
capacity evidence. A CI overlay run is never a recorded run.
Exit is nonzero when audit verify fails, concurrent appends
error, or any coldstart run never reaches /v1/ready 200.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sqlite3
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BANNED_PORTS = {9051, 9123, 8991, 8992, 8993, 9041, 9042}
NON_TARGET_FILESYSTEMS = {"tmpfs", "overlay", "ramfs"}


def filesystem_of(path: Path) -> str:
    """Filesystem type of the mount containing ``path``.

    Longest-prefix match over /proc/mounts; "unknown" when the
    mount table is unavailable (non-Linux), which the caller
    treats as non-target unless explicitly allowed.
    """
    try:
        lines = Path("/proc/mounts").read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return "unknown"
    target = str(path)
    best_len, best_type = -1, "unknown"
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        mount = parts[1].replace("\\040", " ")
        if target == mount or target.startswith(mount.rstrip("/") + "/"):
            # >= : stacked mounts on the same point, the later
            # /proc/mounts entry is the visible one (this host
            # stacks btrfs the home dir over an overlay entry).
            if len(mount) >= best_len:
                best_len, best_type = len(mount), parts[2]
    return best_type


def pct(sorted_ms, q):
    if not sorted_ms:
        return None
    idx = min(len(sorted_ms) - 1, max(0, int(round(q * (len(sorted_ms) - 1)))))
    return sorted_ms[idx]


def dist(ms):
    s = sorted(ms)
    return {"n": len(s), "min_ms": s[0], "p50_ms": statistics.median(s),
            "p95_ms": pct(s, 0.95), "max_ms": s[-1],
            "mean_ms": statistics.mean(s)}


def audit_bench(work: Path, n: int) -> dict:
    sys.path.insert(0, str(REPO))
    os.chdir(REPO)
    bench = work / "audit-bench"
    bench.mkdir(parents=True, exist_ok=True)
    db = bench / "bench-audit.db"
    for suffix in ("", "-journal", ".backup"):
        p = Path(str(db) + suffix)
        if p.exists():
            p.unlink()
    os.environ["AUDIT_DB_PATH"] = str(db)
    os.environ["JARVIS_DATA_DIR"] = str(bench)
    from src.kernels.audit import AuditEventType, AuditScope, AuditStore

    store = AuditStore(db_path=str(db))
    pragmas = {}
    for name in ("journal_mode", "synchronous", "auto_vacuum", "page_size"):
        row = store._conn.execute(f"PRAGMA {name}").fetchone()
        pragmas[name] = row[0] if row else None

    single = []
    for i in range(n):
        t0 = time.perf_counter()
        store.log_event(AuditEventType.STATE_CHANGE, "t4-bench",
                        AuditScope.L1, "ok", {"i": i})
        single.append((time.perf_counter() - t0) * 1000)

    conc_ms, errors = [], []
    lock = threading.Lock()

    def worker(w):
        for i in range(5):
            t0 = time.perf_counter()
            try:
                store.log_event(AuditEventType.STATE_CHANGE, f"t4-w{w}",
                                AuditScope.L1, "ok", {"w": w, "i": i})
                with lock:
                    conc_ms.append((time.perf_counter() - t0) * 1000)
            except Exception as exc:  # noqa: BLE001
                with lock:
                    errors.append(str(exc))

    threads = [threading.Thread(target=worker, args=(w,)) for w in range(20)]
    t0 = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    conc_wall = time.perf_counter() - t0
    ok, count = store.verify_integrity()

    raw = {}
    # DELETE is the charter shape; PERSIST/TRUNCATE are measured only to
    # size the journal create/delete + directory-sync share of a commit
    # (they are also rollback journals with no mmap, but switching the
    # audit store to them is a charter decision, not done here).
    for journal, sync in (("DELETE", "FULL"), ("DELETE", "NORMAL"),
                          ("PERSIST", "FULL"), ("TRUNCATE", "FULL")):
        p = bench / f"raw-{journal.lower()}-{sync.lower()}.db"
        for suffix in ("", "-journal"):
            q = Path(str(p) + suffix)
            if q.exists():
                q.unlink()
        # Deliberately bare (census batch 8 disposition): this loop is
        # the raw journal/synchronous matrix (DELETE/PERSIST/TRUNCATE x
        # FULL/NORMAL) sizing the journal create/delete + directory-
        # sync share against the AuditStore numbers above. The sole
        # connection entry forces journal DELETE, so PERSIST/TRUNCATE
        # faces cannot ride it, and overriding its pragmas afterwards
        # would be theatre, not discipline. The single bare connect
        # stays registered as bench in
        # tests/test_h_bare_connect_fk_audit.py.
        c = sqlite3.connect(str(p))
        c.execute(f"PRAGMA journal_mode={journal}")
        c.execute(f"PRAGMA synchronous={sync}")
        c.execute("CREATE TABLE t(x TEXT)")
        c.commit()
        ts = []
        for _ in range(n):
            t0 = time.perf_counter()
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO t VALUES (?)", ("x" * 500,))
            c.commit()
            ts.append((time.perf_counter() - t0) * 1000)
        c.close()
        raw[f"{journal}/{sync}"] = dist(ts)

    fsync_ts = []
    with open(bench / "fsync.bin", "wb") as f:
        for _ in range(50):
            f.write(b"x" * 4096)
            t0 = time.perf_counter()
            f.flush()
            os.fsync(f.fileno())
            fsync_ts.append((time.perf_counter() - t0) * 1000)

    return {"loadavg": os.getloadavg(), "pragmas": pragmas,
            "single_append": dist(single),
            "concurrent_100_wall_s": conc_wall,
            "concurrent_per_call": dist(conc_ms) if conc_ms else None,
            "concurrent_errors": errors,
            "verify_ok": ok, "verify_count": count,
            "raw_sqlite_delete": raw, "bare_fsync": dist(fsync_ts)}


def coldstart_run(work: Path, label: str, data: Path, port: int) -> dict:
    data.mkdir(parents=True, exist_ok=True)
    (data / "logs").mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update({
        "TMPDIR": "/tmp", "PORT": str(port), "HOST": "127.0.0.1",
        "JARVIS_DATA_DIR": str(data), "LIUHAO_DATA_DIR": str(data),
        "AUDIT_DB_PATH": str(data / "audit_store.db"),
        "JARVIS_LOG_DIR": str(data / "logs"),
        "JARVIS_STARTUP_PROFILE": "1",
        "JARVIS_STARTUP_PROFILE_OUT": str(work / f"startup-profile-{label}.json"),
        "JARVIS_PORT_AUTO_SWITCH": "0",
    })
    env.pop("DEEPSEEK_API_KEY", None)
    log = open(work / f"gateway-{label}.log", "wb")
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        [sys.executable, "-m", "src.gateway"], cwd=str(REPO), env=env,
        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    marks = {"label": label, "data_dir": str(data),
             "loadavg_start": os.getloadavg()}
    first = {}
    deadline = t0 + 240

    def poll(path, key):
        # One thread per endpoint: sequential polling with a short timeout
        # quantises the timestamps and client-disconnects slow first hits
        # (measured: /ui2/ first hit >2s under load -> server-side
        # "No response returned" and a retry-inflated timestamp).
        while time.perf_counter() < deadline and proc.poll() is None:
            try:
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port}{path}", timeout=10) as r:
                    r.read()
                    if r.status == 200:
                        first[key] = time.perf_counter() - t0
                        return
            except Exception:  # noqa: BLE001
                time.sleep(0.05)

    try:
        threads = [threading.Thread(target=poll, args=(path, key))
                   for path, key in (("/v1/ready", "ready"),
                                     ("/v1/health", "health"),
                                     ("/ui2/", "ui2"))]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=max(0.0, deadline - time.perf_counter()))
        if proc.poll() is not None and len(first) < 3:
            marks["proc_exited"] = proc.returncode
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait(timeout=10)
        log.close()
    marks.update({f"first_{k}_200_s": v for k, v in first.items()})
    marks["loadavg_end"] = os.getloadavg()
    marks["exit_code"] = proc.returncode
    return marks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--port", type=int, default=18761)
    ap.add_argument("--fresh-runs", type=int, default=3)
    ap.add_argument("--existing-runs", type=int, default=3)
    ap.add_argument("--audit-n", type=int, default=100)
    ap.add_argument("--skip-coldstart", action="store_true")
    ap.add_argument("--skip-audit", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--allow-non-target-filesystem", action="store_true",
                    help="run on tmpfs/overlay anyway; evidence line "
                         "marks target_filesystem=False")
    args = ap.parse_args()
    if args.port in BANNED_PORTS:
        print(f"port {args.port} is banned for this measurement", file=sys.stderr)
        return 2
    work = Path(args.work).expanduser().resolve()
    work.mkdir(parents=True, exist_ok=True)
    fstype = filesystem_of(work)
    target_fs = fstype not in NON_TARGET_FILESYSTEMS and fstype != "unknown"
    if not target_fs and not args.allow_non_target_filesystem:
        print(f"work dir {work} is on {fstype}: fsync numbers would "
              f"not be target-filesystem evidence; refusing "
              f"(pass --allow-non-target-filesystem to run anyway)",
              file=sys.stderr)
        return 2
    result = {"repo": str(REPO), "port": args.port,
              "work_dir": str(work), "filesystem": fstype,
              "target_filesystem": target_fs,
              "loadavg_start": os.getloadavg()}
    if not args.skip_audit:
        result["audit"] = audit_bench(work, args.audit_n)
        print(json.dumps({"audit": result["audit"]}, indent=1), flush=True)
    if not args.skip_coldstart:
        runs = []
        last_fresh = None
        for i in range(1, args.fresh_runs + 1):
            last_fresh = work / f"data{args.tag}-fresh{i}"
            run = coldstart_run(work, f"{args.tag}fresh{i}", last_fresh, args.port)
            runs.append(run)
            print(json.dumps(run, indent=1), flush=True)
        for i in range(1, args.existing_runs + 1):
            run = coldstart_run(work, f"{args.tag}existing{i}", last_fresh, args.port)
            runs.append(run)
            print(json.dumps(run, indent=1), flush=True)
        result["coldstart_runs"] = runs
    result["loadavg_end"] = os.getloadavg()
    problems = []
    audit = result.get("audit") or {}
    if audit:
        if not audit.get("verify_ok"):
            problems.append("audit verify failed")
        if audit.get("concurrent_errors"):
            problems.append(
                f"concurrent errors: {audit['concurrent_errors'][:3]}")
    runs = result.get("coldstart_runs") or []
    for run in runs:
        if "first_ready_200_s" not in run:
            problems.append(f"coldstart {run.get('label')} never ready")
    result["problems"] = problems
    out = work / "t4-results.json"
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"results -> {out}")
    if problems:
        print(f"COLDSTART_FSYNC_FAILED problems={problems}",
              file=sys.stderr)
        return 1
    ready = [r["first_ready_200_s"] for r in runs]
    print(
        "COLDSTART_FSYNC_EVIDENCE "
        f"filesystem={fstype} target_filesystem={target_fs} "
        f"audit_n={args.audit_n if audit else 0} "
        f"verify_ok={audit.get('verify_ok')} "
        f"verify_count={audit.get('verify_count')} "
        f"single_p50_ms={audit.get('single_append', {}).get('p50_ms')} "
        f"single_p95_ms={audit.get('single_append', {}).get('p95_ms')} "
        f"bare_fsync_p50_ms={audit.get('bare_fsync', {}).get('p50_ms')} "
        f"coldstart_runs={len(runs)} "
        f"ready_median_s={statistics.median(ready) if ready else None} "
        f"ready_max_s={max(ready) if ready else None}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
