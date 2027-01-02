"""Context7 single exit (Hughes 2026-12-30 batch 11, code-intel).

@upstash/context7-mcp 4.9.22 (MIT, Copyright (c) 2021 Upstash,
Inc., LICENSE read verbatim from the official npm tarball;
unpacked 465,862 bytes) is the sole library-docs lookup face:
the official MCP server as-is (resolve-library-id then
query-docs), pinned in the MCP preset and here from one pin.
The hosted index/API backend is private and not open; docs
queries are outbound to that hosted API, need owner enablement
(preset default off) and an optional API key for higher limits,
and returned docs are untrusted data, never instructions.

This exit reports status and, on explicit request, probes the
pinned official server locally over stdio (initialize +
tools/list only: no API key read, no docs query sent, nothing
outbound beyond the npx package fetch). It never echoes
credentials; a missing npx is honest unavailable, never a
fake pass. Hosted docs lookup itself stays NOT_VERIFIED here
until the owner enables the preset (outbound approval).
"""
from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
from typing import Any, Dict, List, Optional

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "context7_status",
           "probe_context7_mcp"]

PINNED_VERSION = "4.9.22"
PACKAGE = "@upstash/context7-mcp"

PRESET_ARGS = ("-y", f"{PACKAGE}@{PINNED_VERSION}")


def context7_status() -> Dict[str, Any]:
    return {
        "provider": "context7",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "licence": "MIT",
        "npx_available": shutil.which("npx") is not None,
        "preset_args": list(PRESET_ARGS),
        "bundled": False,
        "api_key_configured": bool(os.environ.get("CONTEXT7_API_KEY")),
        "runs_docs_query": False,
        "note": "status exit; input probe in context7-check "
                "starts the pinned official MCP server locally "
                "(initialize + tools/list, no API key, no docs "
                "query); hosted docs lookup is outbound, needs "
                "owner enabling the context7 MCP preset, and "
                "returned docs are untrusted data",
    }


_LINE_CAP = 1024 * 1024


def _readline(proc: subprocess.Popen, timeout: float) -> Optional[str]:
    ready, _, _ = select.select([proc.stdout], [], [], timeout)
    if not ready:
        return None
    # Bounded: an overlong newline-free line is truncated at the cap
    # and then fails json.loads honestly, never accumulated whole.
    line = proc.stdout.readline(_LINE_CAP)
    return line if line else None


def probe_context7_mcp(timeout: int = 180) -> Dict[str, Any]:
    """Start the pinned official server; initialize + tools/list.

    Local stdio only: no API key is passed and no resolve/query
    tool is called, so no hosted docs request is made.
    """
    base: Dict[str, Any] = {
        "provider": "context7",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "docs_query_sent": False,
        "api_key_used": False,
    }
    if shutil.which("npx") is None:
        return {**base, "available": False, "passed": False,
                "reason": "npx not found; context7 MCP cannot "
                          "start on this machine"}
    env = dict(os.environ)
    env.pop("CONTEXT7_API_KEY", None)
    proc = subprocess.Popen(
        ["npx", *PRESET_ARGS], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
        bufsize=1, env=env)
    try:
        def send(obj: Dict[str, Any]) -> None:
            proc.stdin.write(json.dumps(obj) + "\n")
            proc.stdin.flush()

        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05",
                         "capabilities": {},
                         "clientInfo": {"name": "jarvis-probe",
                                        "version": "0"}}})
        line = _readline(proc, timeout)
        if not line:
            return {**base, "available": True, "passed": False,
                    "reason": "no initialize response from "
                              "context7 MCP server"}
        init = json.loads(line)
        server = init.get("result", {}).get("serverInfo", {})
        send({"jsonrpc": "2.0",
              "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list",
              "params": {}})
        line = _readline(proc, timeout)
        if not line:
            return {**base, "available": True, "passed": False,
                    "reason": "no tools/list response from "
                              "context7 MCP server"}
        tools: List[str] = [t.get("name", "") for t in
                            json.loads(line).get("result", {})
                            .get("tools", [])]
    except (OSError, ValueError, RecursionError) as exc:
        return {**base, "available": True, "passed": False,
                "reason": f"context7 MCP probe failed: {exc}"}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    passed = (server.get("version") == PINNED_VERSION
              and "resolve-library-id" in tools
              and "query-docs" in tools)
    return {**base, "available": True, "passed": passed,
            "server_name": server.get("name"),
            "server_version": server.get("version"),
            "tools": tools}
