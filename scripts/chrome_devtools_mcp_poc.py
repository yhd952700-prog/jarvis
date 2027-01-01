"""Face 4 POC: run official chrome-devtools-mcp whole package.

Hughes whole-set order: use upstream code as-is via its official
MCP stdio usage (npx chrome-devtools-mcp@<pinned> + hardened
args from src.common.chrome_devtools_mcp, the single authority),
never a self-built reimplementation. This POC speaks MCP
initialize + tools/list only: it launches no browser tool call,
connects to no Chrome profile, and sends no URL anywhere.
Exit 0 only if the server answers initialize and lists tools
including list_pages.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.common.chrome_devtools_mcp import PRESET_ARGS  # noqa: E402


def main() -> int:
    proc = subprocess.Popen(
        ["npx", *PRESET_ARGS],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True)
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "jarvis-poc",
                                   "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list",
         "params": {}},
    ]
    payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    try:
        out, err = proc.communicate(payload, timeout=120)
    except subprocess.TimeoutExpired:
        proc.kill()
        print("FAIL timeout waiting for MCP server")
        return 1
    answers = {}
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "id" in msg:
            answers[msg["id"]] = msg
    init = answers.get(1, {}).get("result", {})
    server = init.get("serverInfo", {})
    tools = [t.get("name") for t in
             answers.get(2, {}).get("result", {}).get("tools", [])]
    print(f"server={server.get('name')} "
          f"version={server.get('version')} tools={len(tools)}")
    print("tools:", ",".join(sorted(t for t in tools if t)))
    if (not server or "list_pages" not in tools
            or "evaluate_script" in tools or len(tools) < 30):
        print("FAIL initialize/tools-list incomplete")
        print(err[-2000:])
        return 1
    print("PASS chrome-devtools-mcp official package MCP handshake")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
