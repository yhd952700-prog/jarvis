#!/usr/bin/env python3
"""Gateway load-soak probe (charter decision 2, item 5).

An empty ``ready == 200`` proves nothing: the R1 gateway deaths only
happened under real load (diagnosis closing/r1/GATEWAY-LOAD-DEATH-
DIAGNOSIS.md SS4 -- a gateway is "stable" only after real load: first
100 rows or 10 min, pass = alive + ready 200 + 0 burn rows + 0 quota
errors). This probe boots a REAL gateway subprocess on a temp port + temp
data dir, waits for ready, registers a root, logs in, then fires
concurrent mixed read/write load at it and asserts:

  * the process is still alive afterwards,
  * /v1/ready still returns 200,
  * every load request got the expected status (no 5xx, no timeout),
  * the gateway log has zero quota/disk-error lines (``Errno 122``,
    ``disk I/O error``, ``disk full``, ``No space left``),
  * no SQLite ``-shm``/``-wal`` sidecar files exist under the data dir
    (the base-phase no-mmap proof: WAL mode would have created them).

Usage:
    python scripts/load_soak_probe.py [--port 18995] [--requests 100]
        [--workers 4] [--data-dir DIR] [--keep] [--repo DIR] [--python BIN]

Exit code 0 = soak passed; 1 = soak failed (reason printed); 2 = probe
itself could not run (bad args / gateway never became ready).
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LEGACY_VENV_PYTHON = os.path.join(REPO, "..", "venv-v6", "bin", "python")
# venv-v6 是旧布局；不存在时用当前解释器，避免默认调用直接
# FileNotFound（acceptance2 load soak 实发）。
DEFAULT_PYTHON = (
    _LEGACY_VENV_PYTHON if os.path.exists(_LEGACY_VENV_PYTHON) else sys.executable
)

QUOTA_MARKERS = ("Errno 122", "disk I/O error", "disk full", "No space left")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _http(base: str, method: str, path: str, *, token=None, payload=None, timeout=30):
    req = urllib.request.Request(base + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except Exception as exc:  # noqa: BLE001 - timeout/connection errors are load failures
        return 0, str(exc).encode("utf-8")


def _wait_ready(base: str, proc: subprocess.Popen, timeout: float = 300.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        status, _ = _http(base, "GET", "/v1/ready", timeout=5)
        if status == 200:
            return True
        time.sleep(2)
    return False


def run_soak(*, port: int, requests: int, workers: int, data_dir: str,
             python: str, repo: str, log_path: str) -> dict:
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ)
    env.update({
        "HOST": "127.0.0.1",
        "PORT": str(port),
        "JARVIS_DATA_DIR": data_dir,
        "AUDIT_DB_PATH": os.path.join(data_dir, "audit_store.db"),
        "TMPDIR": tempfile.gettempdir(),
        "PYTHONUNBUFFERED": "1",
    })
    log_fh = open(log_path, "wb")
    proc = subprocess.Popen(
        [python, "-m", "src.gateway"],
        cwd=repo, env=env, stdout=log_fh, stderr=subprocess.STDOUT,
    )
    result: dict = {"ok": False, "port": port, "data_dir": data_dir,
                    "requests": requests, "errors": []}
    try:
        if not _wait_ready(base, proc):
            result["errors"].append(
                f"gateway never became ready (exit={proc.poll()}); see {log_path}")
            return result
        # Register a root for the load (idempotent: 409 means one exists).
        status, body = _http(base, "POST", "/v1/accounts/register", payload={
            "principal": "soakroot", "password": "soak-pass-1234",
            "display_name": "Soak Probe",
        })
        if status not in (200, 201, 409):
            result["errors"].append(f"register root -> {status}: {body[:300]!r}")
            return result
        status, body = _http(base, "POST", "/v1/auth/login", payload={
            "principal": "soakroot", "secret": "soak-pass-1234",
        })
        if status != 200:
            result["errors"].append(f"login -> {status}: {body[:300]!r}")
            return result
        token = json.loads(body)["access_token"]

        # One bot to write memory against: /v1/accounts/register is
        # root-only (second registration -> 409 by design), so per-request
        # account creation cannot be the write load. Bot memory writes land
        # in the account-memory SQLite store instead.
        status, body = _http(base, "POST", "/v1/workbench/bots", token=token,
                             payload={"name": "soak-bot"})
        if status != 201:
            result["errors"].append(f"create bot -> {status}: {body[:300]!r}")
            return result
        bot_doc = json.loads(body)
        bot_id = (bot_doc.get("bot") or {}).get("id") or bot_doc.get("id")
        if not bot_id:
            result["errors"].append(f"create bot: no id in {body[:300]!r}")
            return result
        result["bot_id"] = bot_id

        # Mixed read/write load: ready + config (reads), bot memory writes
        # (SQLite writes), login + channels (authed reads; login also
        # writes audit events).
        counts = {"ok": 0, "bad": 0}
        failures: list[str] = []
        lock = threading.Lock()
        counter = {"n": 0}

        def _worker() -> None:
            while True:
                with lock:
                    counter["n"] += 1
                    i = counter["n"]
                if i > requests:
                    return
                kind = i % 4
                if kind == 0:
                    status, _ = _http(base, "GET", "/v1/ready")
                    want = 200
                elif kind == 1:
                    status, _ = _http(base, "POST", f"/v1/workbench/bots/{bot_id}/memory",
                                      token=token,
                                      payload={"text": f"soak entry {i}"})
                    want = 201
                elif kind == 2:
                    status, _ = _http(base, "POST", "/v1/auth/login", payload={
                        "principal": "soakroot", "secret": "soak-pass-1234",
                    })
                    want = 200
                else:
                    status, _ = _http(base, "GET", "/v1/channels", token=token)
                    want = 200
                with lock:
                    if status == want:
                        counts["ok"] += 1
                    else:
                        counts["bad"] += 1
                        if len(failures) < 5:
                            failures.append(f"req {i} kind={kind} -> {status} (want {want})")

        threads = [threading.Thread(target=_worker) for _ in range(workers)]
        t0 = time.time()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        result["elapsed_s"] = round(time.time() - t0, 1)
        result["ok_requests"] = counts["ok"]
        result["bad_requests"] = counts["bad"]
        result["errors"].extend(failures)

        # Post-load verdicts.
        if proc.poll() is not None:
            result["errors"].append(f"gateway died during load (exit={proc.poll()})")
        status, _ = _http(base, "GET", "/v1/ready", timeout=10)
        result["ready_after"] = status
        if status != 200:
            result["errors"].append(f"ready after load -> {status} (want 200)")
        if counts["bad"]:
            result["errors"].append(f"{counts['bad']} load requests failed")
        log_fh.flush()
        with open(log_path, "rb") as fh:
            log_text = fh.read().decode("utf-8", errors="replace")
        quota_hits = [m for m in QUOTA_MARKERS if m in log_text]
        result["quota_markers"] = quota_hits
        if quota_hits:
            result["errors"].append(f"quota/disk markers in gateway log: {quota_hits}")
        sidecars = []
        for root, _dirs, files in os.walk(data_dir):
            for f in files:
                if f.endswith(("-shm", "-wal")):
                    sidecars.append(os.path.join(root, f))
        result["sqlite_sidecars"] = sidecars
        if sidecars:
            result["errors"].append(f"SQLite -shm/-wal sidecars exist (WAL mode?): {sidecars[:3]}")
        result["ok"] = not result["errors"]
        return result
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
        log_fh.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=0, help="gateway port (0 = pick free)")
    ap.add_argument("--requests", type=int, default=100, help="total load requests")
    ap.add_argument("--workers", type=int, default=4, help="concurrent workers")
    ap.add_argument("--data-dir", default=None, help="data dir (default: fresh temp dir)")
    ap.add_argument("--keep", action="store_true", help="keep the temp data dir")
    ap.add_argument("--repo", default=REPO, help="repo root")
    ap.add_argument("--python", default=DEFAULT_PYTHON, help="python binary")
    args = ap.parse_args(argv)
    port = args.port or _free_port()
    tmp = None
    if args.data_dir:
        data_dir = args.data_dir
    else:
        tmp = tempfile.mkdtemp(prefix="jarvis-soak-")
        data_dir = tmp
    os.makedirs(data_dir, exist_ok=True)
    log_path = os.path.join(data_dir, "soak-gateway.log")
    result = run_soak(port=port, requests=args.requests, workers=args.workers,
                      data_dir=data_dir, python=args.python, repo=args.repo,
                      log_path=log_path)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if tmp and not args.keep:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    if result["ok"]:
        print(f"SOAK PASS: {result['ok_requests']}/{args.requests} ok in "
              f"{result.get('elapsed_s')}s, ready={result.get('ready_after')}")
        return 0
    print("SOAK FAIL: " + "; ".join(result["errors"]), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
