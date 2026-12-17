"""Per-bot terminal session face (computer-screen): approval-gated, default-off.

Safety posture (fail-closed at every layer):
* Feature flag ``JARVIS_BOT_TERMINAL_ENABLED`` defaults OFF; unset/anything
  but an explicit true value means no session can start and no command
  runs (the console reports the terminal as not connected, honestly).
* Every command needs its own approval in the EXISTING workflow
  approvals face (kind="bot_terminal", ref_id=session_id) -- the same
  table the approvals centre already shows. Posting a command without
  an approval_id only creates the pending record; nothing executes.
  Re-posting with an approved id executes exactly once (consumed set),
  and only if the command+timeout hash matches what was approved.
  Rejected/expired/unknown/foreign ids never execute. With no workflow
  store wired, commands are denied (fail-closed), never run unapproved.
* Execution is argv-only (shlex split, ``shell=False``): shell
  metacharacters are literal arguments, never interpreted. Timeout is
  clamped to [1, MAX_TIMEOUT_SECONDS]; stdout+stderr are each capped at
  MAX_OUTPUT_BYTES with an explicit ``truncated`` flag. The child
  environment drops secret-looking variables (*KEY*/*TOKEN*/*SECRET*/
  *PASSWORD*/*CREDENTIAL*). This is NOT an OS sandbox and is never
  described as one; the gate is flag + per-command owner approval.
* Sessions are per-bot: a session id presented under another bot_key
  is "not found", and history/audit stays inside its own session.
"""
from __future__ import annotations

import hashlib
import os
import shlex
import subprocess
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

ENV_VAR = "JARVIS_BOT_TERMINAL_ENABLED"
APPROVAL_KIND = "bot_terminal"
MAX_TIMEOUT_SECONDS = 30.0
DEFAULT_TIMEOUT_SECONDS = 15.0
MAX_OUTPUT_BYTES = 65536
MAX_COMMAND_CHARS = 2000
MAX_ACTIVE_SESSIONS_PER_BOT = 4
MAX_HISTORY_ENTRIES = 50
_TRUE_VALUES = {"true", "1", "yes", "on"}
_SECRET_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "AUTH")


def terminal_enabled() -> bool:
    """True only for an explicit opt-in; default OFF (safe)."""
    return (os.environ.get(ENV_VAR) or "").strip().lower() in _TRUE_VALUES


class TerminalDisabledError(RuntimeError):
    """Flag off: terminal face is not connected (honest, not faked)."""


class TerminalSessionNotFoundError(KeyError):
    pass


class TerminalBlockedError(PermissionError):
    """Approval missing/not approved/consumed/mismatched: never executes."""


def _command_hash(bot_key: str, session_id: str, command: str,
                  timeout_seconds: float) -> str:
    raw = f"{bot_key}\x00{session_id}\x00{command}\x00{timeout_seconds}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _cap_output(data: bytes) -> Dict[str, Any]:
    truncated = len(data) > MAX_OUTPUT_BYTES
    text = data[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")
    # F-wire (Hermes text_sanitize, flag JARVIS_HERMES_TEXT_SANITIZE_ENABLED,
    # default OFF): when explicitly enabled, terminal output is stripped of
    # ANSI/ECMA-48 escapes and bare control chars before it reaches the
    # console/model, so subprocess output cannot spoof the display or smuggle
    # escape bytes into stored text. Flag off (default) the text above is
    # returned byte-identical to before; rollback = unset the env var.
    # ``bytes``/``truncated`` always describe the original subprocess output.
    # F-soak hardening: also strip invisible Unicode TAG chars and bidi
    # controls (strip_tool_metadata_text) -- sanitize_display_text alone let
    # both through, which is the same display-spoofing channel. And fail
    # open to the pre-wire text on any port error (including import
    # failure): a broken optional port must never take the terminal down,
    # flag on or off.
    try:
        from src.integrations.hermes.text_sanitize import (
            sanitize_display_text,
            strip_tool_metadata_text,
            text_sanitize_enabled,
        )

        if text_sanitize_enabled():
            text = strip_tool_metadata_text(sanitize_display_text(text))
    except Exception:  # noqa: BLE001 - optional port; pre-wire text stands
        pass
    return {"text": text, "truncated": truncated, "bytes": len(data)}


def _child_env() -> Dict[str, str]:
    return {k: v for k, v in os.environ.items()
            if not any(m in k.upper() for m in _SECRET_MARKERS)}


def _default_runner(argv: List[str], timeout_seconds: float) -> Dict[str, Any]:
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, shell=False, capture_output=True,
                              timeout=timeout_seconds, env=_child_env())
        out, err, code, timed_out = proc.stdout, proc.stderr, proc.returncode, False
    except subprocess.TimeoutExpired as exc:
        out, err, code, timed_out = exc.stdout or b"", exc.stderr or b"", None, True
    except OSError as exc:  # binary missing / not executable: honest result
        out, err, code, timed_out = b"", str(exc).encode(), None, False
    return {"exit_code": code, "timed_out": timed_out,
            "stdout": _cap_output(out), "stderr": _cap_output(err),
            "duration_ms": int((time.monotonic() - started) * 1000)}


class BotTerminalService:
    def __init__(self, *, workflow_store: Optional[Any] = None,
                 enabled: Optional[Callable[[], bool]] = None,
                 runner: Optional[Callable[[List[str], float], Dict[str, Any]]] = None,
                 approval_timeout_seconds: int = 1800) -> None:
        self._workflow_store = workflow_store
        self._enabled = enabled or terminal_enabled
        self._runner = runner or _default_runner
        self._approval_timeout = int(approval_timeout_seconds)
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._consumed_approvals: set = set()
        self._guard = threading.RLock()

    # -- state ---------------------------------------------------------
    def state(self, bot_key: str) -> Dict[str, Any]:
        enabled = bool(self._enabled())
        sessions = [self._public(s) for s in self._sessions.values()
                    if s["bot_key"] == str(bot_key)]
        return {
            "connected": enabled,
            "enabled": enabled,
            "approval_required": True,
            "flag_env": ENV_VAR,
            "sessions": sessions,
            "reason": "" if enabled else (
                f"终端未接通：{ENV_VAR} 未启用（默认关）；启用后每条命令"
                "仍须机主在待批面逐条批准才执行"),
        }

    def _require_enabled(self) -> None:
        if not self._enabled():
            raise TerminalDisabledError(
                f"终端未接通：{ENV_VAR} 未启用（默认关），不执行任何命令")

    def _store(self) -> Optional[Any]:
        if self._workflow_store is not None:
            return self._workflow_store
        try:
            from src.workflow.store import get_workflow_store

            self._workflow_store = get_workflow_store()
        except Exception:  # noqa: BLE001 - no store => fail-closed below
            return None
        return self._workflow_store

    # -- lifecycle -------------------------------------------------------
    def start_session(self, *, bot_key: str, owner_account_id: str = "") -> Dict[str, Any]:
        self._require_enabled()
        bot_key = str(bot_key or "").strip()
        if not bot_key:
            raise ValueError("bot_key 不能为空")
        with self._guard:
            active = [s for s in self._sessions.values()
                      if s["bot_key"] == bot_key and s["status"] == "active"]
            if len(active) >= MAX_ACTIVE_SESSIONS_PER_BOT:
                raise TerminalBlockedError(
                    f"该 Bot 已有 {len(active)} 个终端会话（上限 "
                    f"{MAX_ACTIVE_SESSIONS_PER_BOT}），先关闭再开")
            sid = "term_" + uuid.uuid4().hex[:12]
            self._sessions[sid] = {
                "session_id": sid, "bot_key": bot_key,
                "owner_account_id": str(owner_account_id or ""),
                "status": "active", "created_at": time.time(),
                "pending": {}, "history": [],
            }
            return self._public(self._sessions[sid])

    def _session(self, bot_key: str, session_id: str) -> Dict[str, Any]:
        sess = self._sessions.get(str(session_id))
        if sess is None or sess["bot_key"] != str(bot_key):
            raise TerminalSessionNotFoundError(
                f"terminal session not found for bot: {session_id}")
        return sess

    def session_status(self, bot_key: str, session_id: str) -> Dict[str, Any]:
        return self._public(self._session(bot_key, session_id))

    def close_session(self, bot_key: str, session_id: str) -> Dict[str, Any]:
        sess = self._session(bot_key, session_id)
        sess["status"] = "closed"
        sess["pending"] = {}
        return self._public(sess)

    def _public(self, sess: Dict[str, Any]) -> Dict[str, Any]:
        return {"session_id": sess["session_id"], "bot_key": sess["bot_key"],
                "status": sess["status"], "created_at": sess["created_at"],
                "pending_approval_ids": sorted(sess["pending"].keys()),
                "history": list(sess["history"])}

    # -- commands ----------------------------------------------------------
    def run_command(self, *, bot_key: str, session_id: str, command: str,
                    approval_id: str = "",
                    timeout_seconds: Optional[float] = None) -> Dict[str, Any]:
        self._require_enabled()
        sess = self._session(bot_key, session_id)
        if sess["status"] != "active":
            raise TerminalBlockedError("终端会话已关闭，不执行命令")
        command = str(command or "").strip()
        if not command or len(command) > MAX_COMMAND_CHARS or \
                any(ord(c) < 32 for c in command):
            raise ValueError("命令为空/过长/含控制字符")
        try:
            argv = shlex.split(command)
        except ValueError as exc:
            raise ValueError(f"命令解析失败：{exc}") from exc
        if not argv:
            raise ValueError("命令为空")
        timeout = DEFAULT_TIMEOUT_SECONDS if timeout_seconds is None \
            else float(timeout_seconds)
        timeout = min(max(timeout, 1.0), MAX_TIMEOUT_SECONDS)
        digest = _command_hash(sess["bot_key"], sess["session_id"], command, timeout)

        if not approval_id:
            return self._request_approval(sess, command, timeout, digest)
        self._verify_approved(sess, str(approval_id), digest)
        with self._guard:
            self._consumed_approvals.add(str(approval_id))
            sess["pending"].pop(str(approval_id), None)
        result = self._runner(argv, timeout)
        entry = {"command": command, "argv": argv, "approval_id": str(approval_id),
                 "timeout_seconds": timeout, "ts": time.time(), **result}
        with self._guard:
            sess["history"] = (sess["history"] + [entry])[-MAX_HISTORY_ENTRIES:]
        return {"status": "executed", "session_id": sess["session_id"], **entry}

    def _request_approval(self, sess, command, timeout, digest) -> Dict[str, Any]:
        store = self._store()
        if store is None:
            raise TerminalBlockedError(
                "审批面未接通（无 workflow store），命令不执行（fail-closed）")
        operation = (f"Bot {sess['bot_key']} 终端命令：{command}"
                     f"（超时 {timeout:g}s，argv 执行无 shell）")
        approval = store.create_approval(
            run_id="", step_id="", node_id="", def_id="bot_terminal",
            title="终端命令审批（per-bot 终端）", operation=operation,
            reason="终端命令属高危动作，未经机主在待批面批准不得执行；超时默认失效。",
            approvers=[sess["owner_account_id"]] if sess["owner_account_id"] else [],
            submitted_by=sess["bot_key"],
            owner_account_id=sess["owner_account_id"],
            timeout_seconds=self._approval_timeout,
            kind=APPROVAL_KIND, ref_id=sess["session_id"],
            proposer=sess["bot_key"], action_text=operation)
        aid = str(approval["approval_id"])
        with self._guard:
            sess["pending"][aid] = digest
        return {"status": "pending_approval", "approval_id": aid,
                "session_id": sess["session_id"], "command": command,
                "timeout_seconds": timeout,
                "message": "已在既有待批面建单，机主批准后凭 approval_id 执行一次；未批不执行。"}

    def _verify_approved(self, sess, approval_id: str, digest: str) -> None:
        store = self._store()
        if store is None:
            raise TerminalBlockedError("审批面未接通，命令不执行（fail-closed）")
        if approval_id in self._consumed_approvals:
            raise TerminalBlockedError("approval_already_consumed：批准已用过，不重复执行")
        if sess["pending"].get(approval_id) != digest:
            raise TerminalBlockedError(
                "approval_not_for_this_command：批准与本会话/本命令不匹配，不执行")
        approval = store.get_approval(approval_id)
        if approval is None:
            raise TerminalBlockedError("approval_not_found：批准单不存在，不执行")
        if str(approval.get("kind") or "") != APPROVAL_KIND or \
                str(approval.get("ref_id") or "") != sess["session_id"]:
            raise TerminalBlockedError("approval_not_for_this_session，不执行")
        if str(approval.get("status") or "") != "approved":
            raise TerminalBlockedError(
                f"approval_not_approved:{approval.get('status')}，未批不执行")


_default_service: Optional[BotTerminalService] = None
_default_lock = threading.Lock()


def get_default_terminal_service() -> BotTerminalService:
    global _default_service
    if _default_service is None:
        with _default_lock:
            if _default_service is None:
                _default_service = BotTerminalService()
    return _default_service


def reset_default_terminal_service() -> None:
    global _default_service
    with _default_lock:
        _default_service = None


__all__ = [
    "APPROVAL_KIND", "ENV_VAR", "MAX_OUTPUT_BYTES", "MAX_TIMEOUT_SECONDS",
    "BotTerminalService", "TerminalBlockedError", "TerminalDisabledError",
    "TerminalSessionNotFoundError", "get_default_terminal_service",
    "reset_default_terminal_service", "terminal_enabled",
]
