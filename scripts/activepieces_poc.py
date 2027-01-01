"""Activepieces whole-official-set POC (Actions heavy runner only).

重活预检 (precheck, verified before run):
- Official self-host single-container (hobbyist) route:
  ghcr.io/activepieces/activepieces:0.95.0 pinned (never
  latest; upstream latest tag was stale for months in 2026),
  AP_DB_TYPE=PGLITE + AP_REDIS_TYPE=MEMORY embedded stores,
  port 8080:80. Production route is Compose (app+worker+
  Postgres pgvector+Redis, >=2 vCPU/4GB) and is NOT_VERIFIED
  here; this POC proves the CE platform boots whole.
- AP_EDITION=ce explicit: Community Edition MIT core only;
  ee/ enterprise code never enabled (commercial licence).
  The one-line installer writes AP_EDITION=ee, so it is not
  used. AP_TELEMETRY_ENABLED=false.
- Secrets generated fresh in the runner (AP_ENCRYPTION_KEY
  32 hex, AP_JWT_SECRET 64 hex); never committed.
- Assert /api/v1/health healthy and frontend root 200.
  Flow creation/execution and piece catalogue NOT_VERIFIED.
  Heavy image (GB) runs on Actions only, never this host.
"""
from __future__ import annotations

import secrets
import subprocess
import time
import urllib.error
import urllib.request

IMAGE = "ghcr.io/activepieces/activepieces:0.95.0@sha256:bd0e6e935689f8a644a912db9511c2d71b944d90a15e128b1eff7535eb1adf39"
NAME = "jarvis-activepieces-poc"


def _get(url: str, timeout: float = 5.0) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, resp.read(4096).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(4096).decode("utf-8", "replace")


def main() -> int:
    subprocess.run(["docker", "rm", "-f", NAME], timeout=60,
                   capture_output=True, check=False)
    env = {
        "AP_EDITION": "ce",
        "AP_DB_TYPE": "PGLITE",
        "AP_REDIS_TYPE": "MEMORY",
        "AP_FRONTEND_URL": "http://localhost:8080",
        "AP_ENCRYPTION_KEY": secrets.token_hex(16),
        "AP_JWT_SECRET": secrets.token_hex(32),
        "AP_TELEMETRY_ENABLED": "false",
        "AP_EXECUTION_MODE": "SANDBOX_CODE_ONLY",
    }
    cmd = ["docker", "run", "-d", "--name", NAME,
           "-p", "127.0.0.1:8080:80", "--stop-timeout", "60"]
    for key, value in env.items():
        cmd += ["-e", f"{key}={value}"]
    cmd.append(IMAGE)
    subprocess.run(cmd, check=True, timeout=300)
    try:
        deadline = time.time() + 600
        health = None
        while time.time() < deadline:
            try:
                code, body = _get("http://127.0.0.1:8080/api/v1/health")
                if code == 200:
                    health = body
                    break
            except OSError:
                pass
            time.sleep(5)
        if health is None:
            logs = subprocess.run(
                ["docker", "logs", "--tail", "100", NAME],
                capture_output=True, text=True, check=False, timeout=60)
            print(logs.stdout[-4000:], logs.stderr[-4000:])
            raise AssertionError("activepieces health never 200")
        print("health:", health.strip()[:500])
        code, _ = _get("http://127.0.0.1:8080/", timeout=15)
        print("root HTTP status:", code)
        assert code == 200, code
        print("PASS activepieces CE 0.95.0 whole official set "
              "serving; flow execution NOT_VERIFIED, "
              "Compose production route NOT_VERIFIED")
        return 0
    finally:
        subprocess.run(["docker", "rm", "-f", NAME], timeout=60,
                       capture_output=True, check=False)


if __name__ == "__main__":
    raise SystemExit(main())
