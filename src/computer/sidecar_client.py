"""Python supervisor for the Node Computer sidecar (dual engine).

Authority split (Hughes dual-engine ruling 2026-12-19, "要带双引擎";
see src/computer/sidecar/src/server.ts for the full statement):

* Persistent state truth: :class:`src.computer.lease.ComputerLeaseRegistry`
  (SQLite) -- the only lease ledger. The sidecar is stateless.
* Transition authority: the Rakazo lifecycle/recovery/idle/wake/
  replacement core running in Node (src/computer/sidecar/src/rakazo/).
  Python carries no duplicate transition table.
* Approval face: OpenMausBot computer-asks / permission-command /
  safety-floor in Node, plus Space/always-ask re-validation there.
  Python validates company/space/bot, the per-Space desktop switch
  (default off) and always-ask kinds before calling; the sidecar
  independently re-validates the same fields. Either engine refusing
  means refusal.
* Fail-closed: sidecar unavailable (node missing, spawn failure,
  timeout, crash, malformed reply) raises :class:`SidecarUnavailable`
  and the caller refuses the action/transition. There is deliberately
  NO Python fallback copy of the transition logic to fall back to.

Transport: stdio newline-delimited JSON-RPC 2.0 -- no listening port,
no token to store or leak, process lifetime == pipe lifetime. This
supervisor owns spawn, health check, per-call timeout, emergency-stop
linkage (``emergency_stop`` kills the child; subsequent calls fail
closed until ``restart``), crash detection and restart.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Optional

SIDECAR_DIR = Path(__file__).resolve().parent / "sidecar"
SERVER_ENTRY = SIDECAR_DIR / "src" / "server.ts"
DEFAULT_TIMEOUT_SECONDS = 10.0
STARTUP_TIMEOUT_SECONDS = 15.0


class SidecarUnavailable(RuntimeError):
    """Sidecar cannot answer; caller must fail closed (refuse)."""

    def __init__(self, reason: str = "sidecar_unavailable", message: str = ""):
        self.reason = reason
        super().__init__(message or reason)


class SidecarRefused(RuntimeError):
    """Sidecar answered and refused (Space/approval/transition verdict)."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


def _node_binary() -> Optional[str]:
    explicit = (os.environ.get("JARVIS_NODE_BINARY") or "").strip()
    if explicit:
        return explicit
    return shutil.which("node")


class ComputerSidecarClient:
    """One supervised Node child process; thread-safe request/response."""

    def __init__(self, *, node_binary: Optional[str] = None,
                 server_entry: Optional[Path] = None,
                 timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self._node = node_binary or _node_binary()
        self._entry = Path(server_entry) if server_entry else SERVER_ENTRY
        self._timeout = float(timeout_seconds)
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.RLock()
        self._next_id = 0
        self._stopped = False  # emergency-stop latch
        self.cold_start_ms: Optional[float] = None

    # ------------------------------------------------------------ life
    def _spawn_locked(self) -> None:
        if self._stopped:
            raise SidecarUnavailable(
                "sidecar_emergency_stopped",
                "computer sidecar is emergency-stopped; restart required")
        if not self._node:
            raise SidecarUnavailable(
                "sidecar_unavailable",
                "node binary not found (set JARVIS_NODE_BINARY); "
                "computer actions fail closed")
        if not self._entry.is_file():
            raise SidecarUnavailable(
                "sidecar_unavailable",
                f"sidecar entry missing: {self._entry}")
        started = time.monotonic()
        try:
            self._proc = subprocess.Popen(
                [self._node, str(self._entry)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, bufsize=1,
                cwd=str(SIDECAR_DIR),
            )
        except OSError as exc:
            self._proc = None
            raise SidecarUnavailable(
                "sidecar_unavailable", f"sidecar spawn failed: {exc}") from exc
        try:
            health = self._call_locked("sidecar.health", {},
                                       STARTUP_TIMEOUT_SECONDS)
        except SidecarUnavailable:
            self._kill_locked()
            raise
        if not health.get("ok"):
            self._kill_locked()
            raise SidecarUnavailable("sidecar_unavailable",
                                     "sidecar health check failed")
        self.cold_start_ms = (time.monotonic() - started) * 1000.0

    def _kill_locked(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001 - best-effort teardown
            pass
        for stream in (proc.stdin, proc.stdout):
            try:
                if stream:
                    stream.close()
            except Exception:  # noqa: BLE001
                pass

    def emergency_stop(self) -> None:
        """Kill the child and latch stopped: every later call fails
        closed until :meth:`restart`. Wired to the global emergency
        stop by the caller; desktop actions must not outlive it."""
        with self._lock:
            self._stopped = True
            self._kill_locked()

    def restart(self) -> dict:
        """Clear the emergency-stop latch and respawn + health-check."""
        with self._lock:
            self._stopped = False
            self._kill_locked()
            self._spawn_locked()
            return self._call_locked("sidecar.health", {}, self._timeout)

    def close(self) -> None:
        with self._lock:
            self._kill_locked()

    @property
    def pid(self) -> Optional[int]:
        proc = self._proc
        return proc.pid if proc is not None and proc.poll() is None else None

    def kill_child_for_test(self) -> None:
        """Hard-kill the child without latching stop (crash drill)."""
        with self._lock:
            if self._proc is not None and self._proc.poll() is None:
                self._proc.kill()
                self._proc.wait(timeout=5)

    # ------------------------------------------------------------ call
    def _call_locked(self, method: str, params: dict,
                     timeout: float) -> dict:
        proc = self._proc
        if proc is None or proc.poll() is not None or proc.stdin is None \
                or proc.stdout is None:
            raise SidecarUnavailable(
                "sidecar_unavailable", "computer sidecar is not running")
        self._next_id += 1
        request_id = self._next_id
        line = json.dumps({"jsonrpc": "2.0", "id": request_id,
                           "method": method, "params": params}) + "\n"
        result: dict[str, Any] = {}

        def _exchange() -> None:
            try:
                proc.stdin.write(line)
                proc.stdin.flush()
                result["line"] = proc.stdout.readline()
            except Exception as exc:  # noqa: BLE001
                result["error"] = exc

        worker = threading.Thread(target=_exchange, daemon=True)
        worker.start()
        worker.join(timeout)
        if worker.is_alive():
            # A wedged sidecar must not wedge Computer: kill it; the
            # next call respawns. This call fails closed.
            self._kill_locked()
            raise SidecarUnavailable(
                "sidecar_timeout",
                f"computer sidecar timed out on {method}; refused")
        if "error" in result or not result.get("line"):
            self._kill_locked()
            raise SidecarUnavailable(
                "sidecar_unavailable",
                f"computer sidecar died during {method}; refused")
        try:
            reply = json.loads(result["line"])
        except (TypeError, ValueError) as exc:
            self._kill_locked()
            raise SidecarUnavailable(
                "sidecar_unavailable",
                "computer sidecar sent a malformed reply; refused") from exc
        if reply.get("id") != request_id:
            self._kill_locked()
            raise SidecarUnavailable(
                "sidecar_unavailable",
                "computer sidecar reply id mismatch; refused")
        if "error" in reply:
            data = reply["error"].get("data") or {}
            raise SidecarRefused(str(data.get("reason")
                                     or reply["error"].get("message")
                                     or "sidecar_refused"))
        return reply.get("result") or {}

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        """Call the sidecar, spawning it on first use. Raises
        SidecarUnavailable (fail closed) or SidecarRefused."""
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                if self._proc is not None:
                    self._kill_locked()  # reap crashed child
                self._spawn_locked()
            return self._call_locked(method, params or {}, self._timeout)

    def health(self) -> dict:
        return self.call("sidecar.health")


_default_client: Optional[ComputerSidecarClient] = None
_default_lock = threading.Lock()


def get_default_client() -> ComputerSidecarClient:
    global _default_client
    if _default_client is None:
        with _default_lock:
            if _default_client is None:
                _default_client = ComputerSidecarClient()
    return _default_client


def reset_default_client() -> None:
    global _default_client
    with _default_lock:
        if _default_client is not None:
            _default_client.close()
        _default_client = None


__all__ = [
    "ComputerSidecarClient", "DEFAULT_TIMEOUT_SECONDS", "SERVER_ENTRY",
    "SIDECAR_DIR", "SidecarRefused", "SidecarUnavailable",
    "get_default_client", "reset_default_client",
]
