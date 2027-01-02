"""Pi whole official set POC (Actions pi-verify only).

Install happens in the workflow (locked npm ci --ignore-scripts
from packaging/ci-npm-pi, @earendil-works/pi-coding-agent 1.11.0). This
script proves the installed CLI really runs: --version pin,
--help mode surface, and RPC JSONL get_state (get_commands sent, not asserted) in an
isolated HOME/cwd with --no-session. No model key: prompt and
tool execution are NOT_VERIFIED, never faked.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def run(pi: str, args: list[str], env: dict, cwd: str,
        stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [pi, *args], input=stdin, capture_output=True, text=True,
        timeout=120, env=env, cwd=cwd)


def main() -> int:
    # Resolve before chdir: run() executes with cwd=tmp, so a relative
    # bin path (packaging/ci-npm-pi/node_modules/.bin/pi) would not be
    # found there (run 53307613053 FileNotFoundError).
    pi = sys.argv[1] if len(sys.argv) > 1 else "pi"
    if "/" in pi:
        pi = str(Path(pi).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ)
        env["HOME"] = tmp
        env["PI_CODING_AGENT_DIR"] = str(Path(tmp) / ".pi" / "agent")
        env["PI_SKIP_VERSION_CHECK"] = "1"
        ver = run(pi, ["--version"], env, tmp)
        print("version rc", ver.returncode, ver.stdout.strip(),
              ver.stderr.strip()[:200])
        assert ver.returncode == 0
        assert "1.11.0" in ver.stdout, ver.stdout
        help_out = run(pi, ["--help"], env, tmp)
        print("help rc", help_out.returncode,
              help_out.stdout[:400].replace("\n", " | "))
        assert help_out.returncode == 0
        for needle in ("rpc", "json"):
            assert needle in help_out.stdout.lower(), needle
        cmds = "\n".join([
            json.dumps({"id": "state-1", "type": "get_state"}),
            json.dumps({"id": "cmds-1", "type": "get_commands"}),
        ]) + "\n"
        rpc = run(pi, ["--mode", "rpc", "--no-session"], env, tmp,
                  stdin=cmds)
        print("rpc rc", rpc.returncode)
        assert rpc.returncode == 0, rpc.stderr
        print("rpc stdout", rpc.stdout[:2000])
        print("rpc stderr", rpc.stderr[:500])
        records = []
        for line in rpc.stdout.split("\n"):
            line = line.strip()
            if line.startswith("{"):
                records.append(json.loads(line))
        state = [r for r in records
                 if r.get("id") == "state-1"
                 and r.get("type") == "response"]
        assert state and state[0].get("success") is True, records
        data = state[0].get("data") or {}
        assert "messageCount" in data, data
        print("PASS pi 1.11.0 version/help/RPC get_state; "
              "model prompt + tool execution NOT_VERIFIED "
              "(no live key)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
