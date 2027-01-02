"""Batch 11 POC: codegraph + context7 whole official sets.

codegraph (@colbymchenry/codegraph 1.6.7, MIT per package.json;
the npm tarball ships no LICENSE file) is run whole on a fixed
two-function fixture: init builds the local index, status and
callers must report the fixture graph (main_entry calls helper),
telemetry hard-off via CODEGRAPH_TELEMETRY=0 + DO_NOT_TRACK=1.
It lost the code-graph choose-one to graphify (already the sole
Space-isolated authority, shipped in the release lock, with a
gateway API); this POC is the choose-one evidence, codegraph is
not installed as a second authority and gets no entry/preset.

context7 is probed through the single exit
src.common.context7_status.probe_context7_mcp (pinned official
MCP server, initialize + tools/list, no API key, no docs query),
the identical path the clickable context7-check entry runs.
Exit 0 only if both official packages really run as asserted.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.context7_status import probe_context7_mcp  # noqa: E402

CODEGRAPH_PIN = "@colbymchenry/codegraph@1.6.7"
FIXTURE = ("def helper():\n    return 42\n\n\n"
           "def main_entry():\n    return helper() + 1\n")


def run_codegraph() -> bool:
    if shutil.which("npx") is None:
        print("FAIL npx not found")
        return False
    env = dict(os.environ)
    env["CODEGRAPH_TELEMETRY"] = "0"
    env["DO_NOT_TRACK"] = "1"
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "app.py").write_text(FIXTURE, encoding="utf-8")

        def cg(*args: str) -> subprocess.CompletedProcess:
            return subprocess.run(
                ["npx", "-y", CODEGRAPH_PIN, *args], cwd=tmp,
                env=env, text=True, capture_output=True,
                timeout=600)

        init = cg("init", ".")
        if init.returncode != 0:
            print("FAIL codegraph init", init.returncode,
                  init.stderr[-1000:])
            return False
        status = json.loads(cg("status", ".", "--json").stdout)
        callers = json.loads(cg("callers", "helper", "--json").stdout)
    names = [c["name"] for d in callers.get("definitions", [])
             for c in d.get("callers", [])]
    print(f"codegraph version={status.get('version')} "
          f"files={status.get('fileCount')} "
          f"nodes={status.get('nodeCount')} "
          f"edges={status.get('edgeCount')} callers={names}")
    ok = (status.get("version") == "1.6.7"
          and status.get("fileCount") == 1
          and status.get("nodeCount", 0) >= 3
          and "main_entry" in names)
    print("PASS codegraph official package fixture graph"
          if ok else "FAIL codegraph fixture graph mismatch")
    return ok


def main() -> int:
    ok = run_codegraph()
    result = probe_context7_mcp()
    print(f"context7 server={result.get('server_name')} "
          f"version={result.get('server_version')} "
          f"tools={result.get('tools')}")
    if not result["passed"]:
        print("FAIL context7", result.get("reason", "probe mismatch"))
        ok = False
    else:
        print("PASS context7 official MCP initialize + tools/list")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
