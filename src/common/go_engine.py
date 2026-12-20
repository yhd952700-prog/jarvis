"""Go engine client: stateless judgement sidecar (Hughes 2026-12-19).

Single ledger stays in Python/SQLite. The Go process writes no
state; this client fails closed when the binary is unavailable --
never falls back to a second Python implementation (that would be
the patch/overlap Hughes banned). Credentials travel by vault
reference only; plaintext credential fields are rejected Go-side.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any

_PROTOCOL = 1
_lock = threading.Lock()
_proc: subprocess.Popen | None = None
_next_id = 0
_hello: dict[str, Any] | None = None


class GoEngineUnavailable(RuntimeError):
    """Go engine binary missing/dead: fail closed, no fallback."""


def _binary() -> Path | None:
    env = os.environ.get("JARVIS_GO_ENGINE_BIN")
    if env:
        p = Path(env)
        return p if p.is_file() else None
    repo = Path(__file__).resolve().parents[2]
    for name in ("jarvis-go-engine.exe", "jarvis-go-engine"):
        p = repo / "go-engine" / "bin" / name
        if p.is_file():
            return p
    found = shutil.which("jarvis-go-engine")
    return Path(found) if found else None


def _spawn() -> subprocess.Popen:
    global _proc, _hello
    binary = _binary()
    if binary is None:
        raise GoEngineUnavailable(
            "Go 引擎二进制未找到（JARVIS_GO_ENGINE_BIN / go-engine/bin/），"
            "文件哈希判定 fail-closed，不回落第二实现。"
        )
    _proc = subprocess.Popen(
        [str(binary)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    )
    _hello = None
    return _proc


def call(method: str, params: dict[str, Any], *, space_id: str = "system") -> Any:
    """One JSON-RPC round trip; Space envelope always present."""
    global _next_id, _hello
    with _lock:
        proc = _proc if (_proc is not None and _proc.poll() is None) else _spawn()
        _next_id += 1
        req = {"id": _next_id, "method": method, "space_id": space_id, "params": params}
        try:
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
        except (OSError, AssertionError) as exc:
            raise GoEngineUnavailable(f"Go 引擎通信失败：{exc}") from exc
        if not line:
            raise GoEngineUnavailable("Go 引擎无响应（进程已退出），fail-closed。")
        resp = json.loads(line)
        if resp.get("error"):
            raise GoEngineUnavailable(f"Go 引擎拒绝：{resp['error']}")
        result = resp.get("result")
        if method == "engine.hello":
            if not isinstance(result, dict) or result.get("protocol") != _PROTOCOL:
                raise GoEngineUnavailable("Go 引擎协议版本不符，fail-closed。")
            _hello = result
        return result


def status() -> dict[str, Any]:
    """Health surface snapshot; never spawns just to report."""
    binary = _binary()
    running = _proc is not None and _proc.poll() is None
    return {
        "engine": "go",
        "available": binary is not None,
        "running": running,
        "go_version": (_hello or {}).get("go_version"),
        "methods": (_hello or {}).get("methods", []),
    }
