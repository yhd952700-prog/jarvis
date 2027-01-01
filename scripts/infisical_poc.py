"""Infisical whole-official POC (Actions only, heavy).

Official stack form (docker-compose.prod.yml): backend
infisical/infisical:v0.167.32 exact tag pin + PostgreSQL +
Redis (workflow service digests reused), generated
ENCRYPTION_KEY/AUTH_SECRET/DB password on the runner, no
LICENSE_KEY (ee/ stays off), loopback port. Asserts the
backend answers HTTP and prints the pulled RepoDigest so
the pin can be digest-hardened from evidence. No account,
project or secret is created; nothing persisted.
"""
import secrets
import subprocess
import time
import urllib.request

IMAGE = "infisical/infisical:v0.167.32@sha256:d557edb65d346e072f7ce5e75692a60482438dd9d11b9398c3d6be6c5c470336"
POSTGRES = ("postgres:16-alpine@sha256:e7642ac3e515e24afb33f"
            "63eb6a21f3326e4c0ae6110129f5ef206ee48502c93")
REDIS = ("redis:7-alpine@sha256:7f7d30b7fdd09467bac58198a1f"
         "166dd69789d348d4fe859cccb20e0cf287fbe")
NET = "jarvis-infisical-poc"
PORT = 18081


def run(*args, timeout=300):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=timeout)


def start(*args):
    proc = run(*args, timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]


def main():
    for name in ("infisical-poc", "infisical-poc-db",
                 "infisical-poc-redis"):
        run("docker", "rm", "-f", name, timeout=60)
    run("docker", "network", "rm", NET, timeout=60)
    start("docker", "network", "create", NET)
    db_password = secrets.token_urlsafe(24)
    try:
        start("docker", "run", "-d", "--name",
              "infisical-poc-db", "--network", NET,
              "--network-alias", "db",
              "-e", f"POSTGRES_PASSWORD={db_password}",
              "-e", "POSTGRES_DB=infisical", POSTGRES)
        start("docker", "run", "-d", "--name",
              "infisical-poc-redis", "--network", NET,
              "--network-alias", "redis", REDIS)
        start(
            "docker", "run", "-d", "--name", "infisical-poc",
            "--network", NET,
            "-p", f"127.0.0.1:{PORT}:8080",
            "-e", "NODE_ENV=production",
            "-e", f"ENCRYPTION_KEY={secrets.token_hex(16)}",
            "-e", f"AUTH_SECRET={secrets.token_urlsafe(32)}",
            "-e", ("DB_CONNECTION_URI=postgres://postgres:"
                   f"{db_password}@db:5432/infisical"),
            "-e", "REDIS_URL=redis://redis:6379",
            "-e", f"SITE_URL=http://127.0.0.1:{PORT}",
            IMAGE)
        deadline = time.time() + 540
        status = None
        while time.time() < deadline:
            for path in ("/api/status", "/"):
                try:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{PORT}{path}")
                    with urllib.request.urlopen(
                            req, timeout=10) as r:
                        status = (path, r.status)
                    break
                except Exception:
                    continue
            if status:
                break
            time.sleep(5)
        assert status and status[1] == 200, status
        digest = run("docker", "image", "inspect", IMAGE,
                     "--format", "{{index .RepoDigests 0}}",
                     timeout=60).stdout.strip()
        print(f"INFISICAL_POC PASS version=v0.167.32 "
              f"path={status[0]} http={status[1]} "
              f"digest={digest}")
    finally:
        for name in ("infisical-poc", "infisical-poc-db",
                     "infisical-poc-redis"):
            run("docker", "rm", "-f", name, timeout=60)
        run("docker", "network", "rm", NET, timeout=60)


if __name__ == "__main__":
    main()
