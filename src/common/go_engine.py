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

from .spawn_value import judged_spawn_seq
from .engine_value import (
    engine_error_text,
    engine_hello,
    engine_method,
    engine_params,
    engine_response,
    engine_space_id,
    engine_status_hello,
    MAX_LINE_LEN,
)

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
    try:
        _proc = subprocess.Popen(
            [str(binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        )
    except Exception as exc:
        # Spawn failure fails closed in the unavailable shape;
        # the binary path / OS error text never rides out.
        raise GoEngineUnavailable(
            f"Go 引擎派生失败（{type(exc).__name__}），fail-closed。"
        ) from exc
    _hello = None
    return _proc


def _proc_alive(proc: Any) -> bool:
    """Live engine process (real Popen or test seam with the
    same stdin/stdout/poll shape); garbage reads not-alive."""
    try:
        return proc is not None and proc.poll() is None \
            and proc.stdin is not None and proc.stdout is not None
    except Exception:
        return False


def call(method: str, params: dict[str, Any], *, space_id: str = "system") -> Any:
    """One JSON-RPC round trip; Space envelope always present."""
    global _next_id, _hello
    judged_method = engine_method(method)
    judged_params = engine_params(params)
    judged_space = engine_space_id(space_id)
    if judged_method is None or judged_params is None or judged_space is None:
        raise GoEngineUnavailable("Go 引擎请求形状不合法，fail-closed。")
    with _lock:
        proc = _proc if _proc_alive(_proc) else _spawn()
        _next_id = judged_spawn_seq(_next_id) + 1
        req_id = _next_id
        req = {"id": req_id, "method": judged_method,
               "space_id": judged_space, "params": judged_params}
        try:
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            line = proc.stdout.readline(MAX_LINE_LEN + 2)
        except Exception as exc:
            raise GoEngineUnavailable(
                f"Go 引擎通信失败（{type(exc).__name__}），fail-closed。") from exc
        if not line:
            raise GoEngineUnavailable("Go 引擎无响应（进程已退出），fail-closed。")
        resp = engine_response(line, req_id)
        if resp is None:
            raise GoEngineUnavailable("Go 引擎响应形状不合法，fail-closed。")
        if resp.get("error") is not None:
            text = engine_error_text(resp.get("error"))
            raise GoEngineUnavailable(
                f"Go 引擎拒绝：{text}" if text else "Go 引擎拒绝，fail-closed。"
            )
        result = resp.get("result")
        if judged_method == "engine.hello":
            judged_hello = engine_hello(result, _PROTOCOL)
            if judged_hello is None:
                raise GoEngineUnavailable("Go 引擎协议版本不符，fail-closed。")
            _hello = judged_hello
            return judged_hello
        return result


def status() -> dict[str, Any]:
    """Health surface snapshot; never spawns just to report."""
    binary = _binary()
    running = _proc_alive(_proc)
    go_version, methods = engine_status_hello(_hello)
    return {
        "engine": "go",
        "available": binary is not None,
        "running": running,
        "go_version": go_version,
        "methods": methods,
    }
