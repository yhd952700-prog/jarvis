"""Account-free POC for the official Feishu/Lark CLI whole set.

Runs on the feishu-cli-verify Actions runner only. Proves the
pinned official install starts and exposes its command surface
without any real account: --version pin, --help domains, and
an unauthenticated auth probe that must fail closed (nonzero
or explicit not-logged-in), never fake success. Real-account
send/read is NOT_VERIFIED (Hughes connects his own account;
upstream warns the CLI acts under the authorized user
identity, so wiring stays behind Jarvis approval gates).
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

PIN = "1.0.102"


def run(binary: str, args: list[str], env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [binary, *args], capture_output=True, text=True,
        timeout=60, env=env)


def main() -> int:
    binary = sys.argv[1] if len(sys.argv) > 1 else "lark-cli"
    env = dict(os.environ)
    # Isolated HOME: no config, no token, no real account.
    env["HOME"] = tempfile.mkdtemp(prefix="lark-cli-poc-")
    for key in list(env):
        if "FEISHU" in key or "LARK" in key:
            del env[key]

    ver = run(binary, ["--version"], env)
    print("version rc=", ver.returncode, (ver.stdout + ver.stderr).strip())
    assert ver.returncode == 0, "lark-cli --version failed"
    assert PIN in ver.stdout + ver.stderr, "pinned version mismatch"

    help_ = run(binary, ["--help"], env)
    out = help_.stdout + help_.stderr
    print("help rc=", help_.returncode, "bytes=", len(out))
    assert help_.returncode == 0, "lark-cli --help failed"
    for token in ("auth", "config"):
        assert token in out.lower(), f"help missing {token} surface"

    # Unauthenticated probe must fail closed, never fake green.
    auth = run(binary, ["auth", "status"], env)
    print("auth status rc=", auth.returncode,
          (auth.stdout + auth.stderr).strip()[:400])
    assert auth.returncode != 0 or "not" in (
        auth.stdout + auth.stderr).lower(), \
        "unauthenticated auth status claimed success"

    print("PASS account-free CLI surface; real-account "
          "send/read NOT_VERIFIED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
