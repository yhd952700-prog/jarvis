"""Per-bot 终端会话服务（Computer Terminal 唯一权威的会话面）。

继任旧 src/ai/desktop_control/terminal.py（已删除），安全口径等价且加严：
- flag JARVIS_BOT_TERMINAL_ENABLED 默认关；关时无会话、无执行，明示未接通。
- 动作必须带 Space：会话绑定 space_id（显式传入须与服务端解析一致，
  解析不到 fail-closed，跨 Space 拒绝）；cwd 落 per-Space 工作目录。
- 每条命令逐条审批（既有 workflow approvals 面 kind="bot_terminal"）：
  无 approval_id 只建待批单；批准后凭 id 执行一次，命令+超时+space
  哈希绑定，拒绝/过期/他人/重放一律不执行；无 workflow store 不执行。
- Hermes detection 风险扫描：hardline 不建单直接拒绝；sensitive
  （sudo/凭证/对外发送）恒问并在审批单标注，四档不放行。
- 凭证只经 vault 短时注入：secret_names 只记名字进审批绑定哈希，
  值在执行瞬间由 secret_provider(space_id, names, bot_key=...) 取
  （生产接线 vault_provider：env 条目引用+credential 审批 claim），只进子进程
  env、输出擦除明文，绝不落审批单/历史/日志。
- 执行走 LocalEnvironment（argv-only、超时杀进程组、输出 capped）。
"""
from __future__ import annotations

import hashlib
import shlex
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from src.common.session_value import (
    secret_names_or_none,
    session_id_or_none,
    session_principal_or_none,
    session_timeout_or_none,
)
from src.common.singleton import LazySingleton
from src.common.workflow_store_lazy import WorkflowStoreLazyMixin
from src.computer.terminal.config import (
    APPROVAL_KIND,
    DEFAULT_TIMEOUT_SECONDS,
    ENV_VAR,
    MAX_ACTIVE_SESSIONS_PER_BOT,
    MAX_COMMAND_CHARS,
    MAX_HISTORY_ENTRIES,
    MAX_TIMEOUT_SECONDS,
    terminal_enabled,
)
from src.computer.terminal.lifecycle import transition
from src.computer.terminal.local import LocalEnvironment
from src.computer.terminal.risk import assess_command, tier_requires_approval
from src.computer.terminal.workspace import default_workspace_root, space_workspace


class TerminalDisabledError(RuntimeError):
    """Flag off: terminal face is not connected (honest, not faked)."""


class TerminalSessionNotFoundError(KeyError):
    pass


class TerminalBlockedError(PermissionError):
    """Space/approval/hardline gate: never executes."""


def _command_hash(bot_key: str, session_id: str, space_id: str, command: str,
                  timeout_seconds: float, secret_names) -> str:
    raw = "\x00".join([bot_key, session_id, space_id, command,
                       str(timeout_seconds),
                       ",".join(sorted(secret_names or ()))])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _default_space_resolver(bot_key: str) -> Optional[str]:
    try:
        from src.company_space.store import resolve_bot_space

        return resolve_bot_space(bot_key)
    except Exception:
        return None


class BotTerminalService(WorkflowStoreLazyMixin):
    def __init__(self, *, workflow_store: Optional[Any] = None,
                 enabled: Optional[Callable[[], bool]] = None,
                 runner: Optional[Callable[..., Dict[str, Any]]] = None,
                 approval_timeout_seconds: int = 1800,
                 workspace_root=None,
                 space_resolver: Optional[Callable[[str], Optional[str]]] = None,
                 secret_provider: Optional[Callable[..., Dict[str, str]]] = None,
                 approval_tier: str = "ask_first") -> None:
        self._workflow_store = workflow_store
        self._enabled = enabled or terminal_enabled
        self._runner = runner
        judged_timeout = session_timeout_or_none(
            approval_timeout_seconds, default=1800.0,
            low=1.0, high=86400.0)
        if judged_timeout is None:
            raise ValueError("approval_timeout_seconds 无效")
        self._approval_timeout = int(judged_timeout)
        self._workspace_root = workspace_root or default_workspace_root()
        self._space_resolver = space_resolver or _default_space_resolver
        self._secret_provider = secret_provider
        from src.common.terminal_value import tier_or_default

        self._approval_tier = tier_or_default(approval_tier)
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._consumed_approvals: set = set()
        # In-flight reservations: verify reserves atomically so two
        # concurrent callers with one approval_id cannot both run;
        # released only when vault resolution fails before consume.
        self._reserved_approvals: set = set()
        self._guard = threading.RLock()

    # -- state ---------------------------------------------------------
    def state(self, bot_key: str) -> Dict[str, Any]:
        from src.common.terminal_value import true_flag

        enabled = true_flag(self._enabled())
        judged_bot = session_id_or_none(bot_key)
        sessions = [self._public(s) for s in self._sessions.values()
                    if judged_bot is not None
                    and s["bot_key"] == judged_bot]
        return {
            "connected": enabled,
            "enabled": enabled,
            "approval_required": True,
            "flag_env": ENV_VAR,
            "backend": "local",
            "space_required": True,
            "sessions": sessions,
            "reason": "" if enabled else (
                f"终端未接通：{ENV_VAR} 未启用（默认关）；启用后每条命令"
                "仍须机主在待批面逐条批准才执行"),
        }

    def _require_enabled(self) -> None:
        from src.common.terminal_value import true_flag

        if not true_flag(self._enabled()):
            raise TerminalDisabledError(
                f"终端未接通：{ENV_VAR} 未启用（默认关），不执行任何命令")

    def _resolve_space(self, bot_key: str, space_id: str = "") -> str:
        # Resolver/explicit shapes judged (session-check-b): a
        # list space must never become the repr workspace path.
        resolved = session_id_or_none(self._space_resolver(bot_key)) or ""
        if space_id in (None, ""):
            explicit = ""
        else:
            explicit = session_id_or_none(space_id) or ""
            if not explicit:
                raise TerminalBlockedError(
                    "space_required: invalid space_id shape")
        if explicit and resolved and explicit != resolved:
            raise TerminalBlockedError(
                f"cross_space: bot {bot_key} belongs to {resolved}, "
                f"not {explicit}")
        space = explicit or resolved
        if not space:
            raise TerminalBlockedError(
                "space_required: bot has no Space binding; "
                "terminal action refused (fail-closed)")
        if explicit and not resolved:
            # 显式 space 但服务端无绑定：不信任自报归属。
            raise TerminalBlockedError(
                "space_required: bot has no Space binding; "
                "self-reported space_id is not authority")
        return space

    # -- lifecycle -------------------------------------------------------
    def start_session(self, *, bot_key: str, owner_account_id: str = "",
                      space_id: str = "") -> Dict[str, Any]:
        self._require_enabled()
        judged_bot = session_id_or_none(bot_key)
        if judged_bot is None:
            raise ValueError("bot_key 无效")
        bot_key = judged_bot
        if owner_account_id in (None, ""):
            owner_account_id = ""
        else:
            judged_owner = session_principal_or_none(owner_account_id)
            if judged_owner is None:
                raise ValueError("owner_account_id 无效")
            owner_account_id = judged_owner
        space = self._resolve_space(bot_key, space_id)
        workspace = space_workspace(self._workspace_root, space, bot_key)
        with self._guard:
            for sid in [k for k, v in self._sessions.items()
                        if v["status"] == "closed"]:
                self._sessions.pop(sid, None)
            active = [s for s in self._sessions.values()
                      if s["bot_key"] == bot_key and s["status"] == "active"]
            if len(active) >= MAX_ACTIVE_SESSIONS_PER_BOT:
                raise TerminalBlockedError(
                    f"该 Bot 已有 {len(active)} 个终端会话（上限 "
                    f"{MAX_ACTIVE_SESSIONS_PER_BOT}），先关闭再开")
            sid = "term_" + uuid.uuid4().hex[:12]
            self._sessions[sid] = {
                "session_id": sid, "bot_key": bot_key, "space_id": space,
                "owner_account_id": owner_account_id,
                "status": "active", "created_at": time.time(),
                "workspace": str(workspace),
                "pending": {}, "history": [],
            }
            return self._public(self._sessions[sid])

    def _session(self, bot_key: str, session_id: str,
                 space_id: str = "") -> Dict[str, Any]:
        judged_sid = session_id_or_none(session_id)
        judged_bot = session_id_or_none(bot_key)
        sess = self._sessions.get(judged_sid) if judged_sid else None
        if sess is None or judged_bot is None \
                or sess["bot_key"] != judged_bot:
            raise TerminalSessionNotFoundError(
                "terminal session not found for bot")
        explicit = session_id_or_none(space_id) or "" if space_id else ""
        if space_id and not explicit:
            raise TerminalBlockedError(
                "space_required: invalid space_id shape")
        if explicit and explicit != sess["space_id"]:
            raise TerminalBlockedError(
                f"cross_space: session belongs to {sess['space_id']}, "
                f"not {explicit}")
        # Space 后加最终层：每次动作复核服务端 bot 绑定。bot 改绑他
        # Space 后旧会话不得继续在本 Space 读/关/跑；解绑/解析不到
        # fail-closed（会话不关、零副作用，绑定恢复后可重试）。
        resolved = session_id_or_none(
            self._space_resolver(judged_bot)) or ""
        if not resolved:
            raise TerminalBlockedError(
                "space_required: bot has no Space binding; "
                "terminal action refused (fail-closed)")
        if resolved != sess["space_id"]:
            raise TerminalBlockedError(
                f"cross_space: bot {judged_bot} now belongs to {resolved}, "
                f"session belongs to {sess['space_id']}")
        return sess

    def session_status(self, bot_key: str, session_id: str,
                       space_id: str = "") -> Dict[str, Any]:
        return self._public(self._session(bot_key, session_id, space_id))

    def close_session(self, bot_key: str, session_id: str,
                      space_id: str = "") -> Dict[str, Any]:
        sess = self._session(bot_key, session_id, space_id)
        if sess["status"] != "closed":
            transition(sess, "closed")
        return self._public(sess)

    def _public(self, sess: Dict[str, Any]) -> Dict[str, Any]:
        return {"session_id": sess["session_id"], "bot_key": sess["bot_key"],
                "space_id": sess["space_id"],
                "status": sess["status"], "created_at": sess["created_at"],
                "pending_approval_ids": sorted(sess["pending"].keys()),
                "history": list(sess["history"])}

    # -- commands ----------------------------------------------------------
    def run_command(self, *, bot_key: str, session_id: str, command: str,
                    approval_id: str = "",
                    timeout_seconds: Optional[float] = None,
                    space_id: str = "",
                    secret_names: Optional[List[str]] = None) -> Dict[str, Any]:
        self._require_enabled()
        sess = self._session(bot_key, session_id, space_id)
        if sess["status"] != "active":
            raise TerminalBlockedError("终端会话已关闭，不执行命令")
        if not isinstance(command, str):
            raise ValueError("命令无效")
        command = command.strip()
        if not command or len(command) > MAX_COMMAND_CHARS or \
                any(ord(c) < 32 for c in command):
            raise ValueError("命令为空/过长/含控制字符")
        try:
            argv = shlex.split(command)
        except ValueError as exc:
            raise ValueError(f"命令解析失败：{exc}") from exc
        if not argv:
            raise ValueError("命令为空")
        assessment = assess_command(command)
        if assessment.risk == "hardline":
            raise TerminalBlockedError(
                f"hardline_refused: {assessment.description}；"
                "硬线命令任何批准都不执行")
        judged_timeout = session_timeout_or_none(
            timeout_seconds, default=float(DEFAULT_TIMEOUT_SECONDS),
            low=1.0, high=float(MAX_TIMEOUT_SECONDS))
        if judged_timeout is None:
            raise ValueError("timeout_seconds 无效")
        timeout = judged_timeout
        names = secret_names_or_none(secret_names)
        if names is None:
            raise ValueError("secret_names 无效")
        if approval_id in (None, ""):
            approval_id = ""
        elif session_id_or_none(approval_id) is None:
            raise ValueError("approval_id 无效")
        else:
            approval_id = session_id_or_none(approval_id)
        digest = _command_hash(sess["bot_key"], sess["session_id"],
                               sess["space_id"], command, timeout, names)
        if not approval_id:
            return self._request_approval(sess, command, timeout, digest,
                                          assessment, names)
        self._verify_approved(sess, str(approval_id), digest)
        # Vault 解析在消费 terminal 批准之前：vault 未批/锁定/跨 Space
        # 时命令不执行且 terminal 批准不烧，vault 批准后凭同一
        # approval_id 重试。provider 返回 lease（env+close 收口 claim）
        # 或 plain dict（测试替身）；明文只进子进程 env。
        lease = None
        injected = {}
        if names:
            if self._secret_provider is None:
                self._release_reservation(str(approval_id))
                raise TerminalBlockedError(
                    "vault_unavailable: secret injection requested but no "
                    "vault provider is wired; command not executed")
            try:
                provided = self._secret_provider(
                    sess["space_id"], names, bot_key=sess["bot_key"])
            except PermissionError as exc:
                self._release_reservation(str(approval_id))
                raise TerminalBlockedError(str(exc)) from exc
            if hasattr(provided, "env"):
                lease = provided
                injected = dict(provided.env or {})
            else:
                injected = dict(provided or {})
            from src.common.terminal_value import env_map_or_none

            judged_injected = env_map_or_none(injected)
            injected = ({k: v for k, v in judged_injected.items()
                         if k in names}
                        if judged_injected is not None else {})
            if set(injected) != set(names):
                if lease is not None:
                    lease.close()
                self._release_reservation(str(approval_id))
                raise TerminalBlockedError(
                    "vault_unavailable: secret provider returned incomplete "
                    "injection; command not executed")
        with self._guard:
            self._consumed_approvals.add(str(approval_id))
            while len(self._consumed_approvals) > 10000:
                self._consumed_approvals.pop()
            self._reserved_approvals.discard(str(approval_id))
            sess["pending"].pop(str(approval_id), None)
        try:
            if self._runner is not None:
                result = self._runner(argv, timeout, injected_env=injected)
            else:
                env = LocalEnvironment(
                    workspace=sess["workspace"], space_id=sess["space_id"],
                    bot_key=sess["bot_key"], session_id=sess["session_id"])
                result = env.execute(argv, timeout, injected_env=injected)
        finally:
            if lease is not None:
                lease.close()
        if not isinstance(result, dict):
            result = {"exit_code": None, "timed_out": False,
                      "stdout": {"text": "", "truncated": False, "bytes": 0},
                      "stderr": {"text": "runner result invalid",
                                 "truncated": False, "bytes": 0},
                      "duration_ms": 0}
        # Fixed identity fields last: a runner result must never
        # spoof command/space/risk in history.
        entry = {**result, "command": command, "argv": argv,
                 "approval_id": str(approval_id),
                 "space_id": sess["space_id"], "risk": assessment.risk,
                 "secret_names": names,
                 "timeout_seconds": timeout, "ts": time.time()}
        with self._guard:
            sess["history"] = (sess["history"] + [entry])[-MAX_HISTORY_ENTRIES:]
        return {"status": "executed", "session_id": sess["session_id"],
                "space_id": sess["space_id"], "risk": assessment.risk,
                **entry}

    def _request_approval(self, sess, command, timeout, digest,
                          assessment, names) -> Dict[str, Any]:
        store = self._store()
        if store is None:
            raise TerminalBlockedError(
                "审批面未接通（无 workflow store），命令不执行（fail-closed）")
        risk_note = (
            f"风险={assessment.risk}"
            + (f"（{assessment.description}）" if assessment.description else "")
            + ("；敏感恒问，四档不放行" if assessment.risk == "sensitive" else "")
            + (f"；vault 注入变量名={','.join(names)}（值不入单）" if names else ""))
        operation = (f"Bot {sess['bot_key']} 终端命令：{command}"
                     f"（超时 {timeout:g}s，argv 执行无 shell，"
                     f"Space={sess['space_id']}，{risk_note}）")
        approval = store.create_approval(
            run_id="", step_id="", node_id="", def_id="bot_terminal",
            title="终端命令审批（per-bot 终端）", operation=operation,
            reason="终端命令属高危动作，未经机主在待批面批准不得执行；超时默认失效。",
            approvers=[sess["owner_account_id"]] if sess["owner_account_id"] else [],
            submitted_by=sess["bot_key"],
            owner_account_id=sess["owner_account_id"],
            timeout_seconds=self._approval_timeout,
            kind=APPROVAL_KIND, ref_id=sess["session_id"],
            proposer=sess["bot_key"], action_text=operation,
            space_id=sess.get("space_id", ""),
            agent_id=sess.get("bot_key", ""))
        aid = session_id_or_none(
            approval.get("approval_id") if isinstance(approval, dict) else None)
        if aid is None:
            raise TerminalBlockedError(
                "审批面返回无效 approval_id，命令不执行（fail-closed）")
        with self._guard:
            sess["pending"][aid] = digest
        return {"status": "pending_approval", "approval_id": aid,
                "session_id": sess["session_id"], "command": command,
                "space_id": sess["space_id"], "risk": assessment.risk,
                "requires_approval": True,
                "tier_requires_approval": tier_requires_approval(
                    assessment.risk, self._approval_tier),
                "timeout_seconds": timeout,
                "message": "已在既有待批面建单，机主批准后凭 approval_id 执行一次；未批不执行。"}

    def _release_reservation(self, approval_id: str) -> None:
        with self._guard:
            self._reserved_approvals.discard(approval_id)

    def _verify_approved(self, sess, approval_id: str, digest: str) -> None:
        store = self._store()
        if store is None:
            raise TerminalBlockedError("审批面未接通，命令不执行（fail-closed）")
        # Reserve atomically with the consumed check: a concurrent
        # second caller with the same approval_id is refused here,
        # not after both have executed.
        with self._guard:
            if approval_id in self._consumed_approvals or \
                    approval_id in self._reserved_approvals:
                raise TerminalBlockedError(
                    "approval_already_consumed：批准已用过，不重复执行")
            self._reserved_approvals.add(approval_id)
        try:
            if sess["pending"].get(approval_id) != digest:
                raise TerminalBlockedError(
                    "approval_not_for_this_command：批准与本会话/本命令不匹配，不执行")
            approval = store.get_approval(approval_id)
            if approval is None:
                raise TerminalBlockedError("approval_not_found：批准单不存在，不执行")
            if not isinstance(approval, dict) \
                    or approval.get("kind") != APPROVAL_KIND or \
                    approval.get("ref_id") != sess["session_id"]:
                raise TerminalBlockedError("approval_not_for_this_session，不执行")
            approval_space = approval.get("space_id") or ""
            if approval_space and approval_space != sess.get("space_id", ""):
                raise TerminalBlockedError("approval_cross_space，不执行")
            if approval.get("status") != "approved":
                raise TerminalBlockedError(
                    f"approval_not_approved:{approval.get('status')}，未批不执行")
            from src.common.expiry import epoch_expired

            if epoch_expired(approval.get("expires_at")):
                raise TerminalBlockedError("approval_expired：批准已过期，不执行")
        except Exception:
            self._release_reservation(approval_id)
            raise


def _make_default_terminal_service() -> BotTerminalService:
    # 生产接线：vault secret_provider 真接（env 条目引用 +
    # credential 审批 claim 链），不再是 None 空转。
    from src.computer.terminal.vault_provider import vault_secret_provider

    return BotTerminalService(secret_provider=vault_secret_provider)


# 进程单例唯一权威 LazySingleton（backend-five18 分片 B）
_default_singleton: LazySingleton[BotTerminalService] = LazySingleton(
    lambda: _make_default_terminal_service())


def get_default_terminal_service() -> BotTerminalService:
    return _default_singleton.get()


def reset_default_terminal_service() -> None:
    _default_singleton.reset()
