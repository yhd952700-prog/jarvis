"""Host-command broker 的唯一生产执行体：LocalEnvironment。

后端五家融合第四批分片 B：旧双面（ShellAdapter 裸 subprocess、
WorldInterface._shell_run subprocess）删除，broker 授权管线之后
的真实执行只走 src/computer/terminal 的 LocalEnvironment
（Hermes terminal 本地面，MIT，登记见 SBOM-hermes terminal 组件）：
argv-only、子进程环境剥密钥、超时杀进程组、输出 capped+sanitize、
进程登记归属 Space/Bot。

口径：
- 缺 space_id fail-closed（space_required），不执行；bot 有
  服务端绑定时自报 space 与绑定不一致跨 Space 拒绝（cross_space）。
- use_shell=True 不另开执行面：shell 二进制（posix /bin/sh -c、
  Windows cmd /c）作为 argv[0] 进同一 LocalEnvironment；是否允许
  shell 仍由 broker 管线（validate 强制审批等）裁定，本层不放行。
- cwd：显式 cwd 作为会话工作目录（host command 的批准对象含 cwd，
  路径校验在 broker validate 层）；缺省落 per-Space 工作目录。
  LocalEnvironment 不是 OS 沙箱，从不如此宣称。
- secret_names 只记变量名：值经 vault secret_provider（env 条目
  引用 + credential 审批 claim）在执行瞬间注入子进程 env，输出
  擦除明文，lease 在执行返回后收口。未批/跨 Space 拒绝执行。
- 结果保留旧 dict 形（stdout/stderr str、returncode）并加
  exit_code/timed_out/duration_ms/backend/truncated。
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List

from src.common.shell_value import (
    command_argv_or_none, command_or_none, max_seconds_or_none,
    optional_id_or_none, secret_names_judged, shell_flag)

from .models import HostCommandRequest

#: Host command 超时上限（owner shell a2b 口径 60s；terminal 会话仍 30s）。
HOST_COMMAND_MAX_TIMEOUT_SECONDS = 60.0


def _argv_for(req: HostCommandRequest) -> List[str]:
    # Non-string commands never repr-execute; only a real True
    # arms a shell (shell-check 2026-12-26).
    judged = command_or_none(req.command)
    command = judged.strip() if judged else ""
    if not command:
        raise ValueError("host command requires a non-empty command")
    if shell_flag(req.use_shell):
        if os.name == "nt":
            return ["cmd", "/c", command]
        return ["/bin/sh", "-c", command]
    # Same argv authority as grant matching (host-check-d):
    # judged tokens are executed tokens, Windows paths intact.
    argv = command_argv_or_none(command)
    if not argv:
        raise ValueError("host command requires a non-empty command")
    return argv


def local_environment_executor(req: HostCommandRequest) -> Dict[str, Any]:
    """Broker CommandExecutor：授权已过才到这里，本层只执行。"""
    from src.computer.terminal.config import TerminalConfig
    from src.computer.terminal.local import LocalEnvironment
    from src.computer.terminal.workspace import (
        default_workspace_root, space_workspace)

    metadata = req.metadata if isinstance(req.metadata, dict) else {}
    space_raw = req.space_id or metadata.get("space_id") or ""
    space_id = optional_id_or_none(space_raw) or ""
    if not space_id:
        raise PermissionError(
            "space_required: host command execution needs space_id "
            "(LocalEnvironment fail-closed)")
    bot_raw = req.bot_key or metadata.get("bot_key") \
        or req.actor or "host-command"
    bot_key = optional_id_or_none(bot_raw)
    if not bot_key:
        raise PermissionError(
            "space_required: host command bot identity invalid; "
            "host command not executed")
    # Space 后加最终层：bot 有服务端绑定时自报 space 必须与绑定
    # 一致，跨 Space 自报 fail-closed 零执行（不建 workspace、不取
    # vault、不跑命令）。无绑定身份（owner-shell 等）space 已由
    # 上游成员校验核定（gateway automation），本层不猜测归属。
    bound_space = ""
    try:
        from src.company_space.store import company_space_store_if_exists

        store = company_space_store_if_exists()
        if store is not None:
            binding = store.bot_binding(bot_key)
            bound_space = str((binding or {}).get("space_id") or "").strip()
    except Exception as exc:  # noqa: BLE001 - 绑定判定故障 fail-closed
        raise PermissionError(
            "space_required: bot Space binding check unavailable; "
            "host command not executed") from exc
    if bound_space and bound_space != space_id:
        raise PermissionError(
            f"cross_space: bot {bot_key} belongs to {bound_space}, "
            f"not {space_id}; host command not executed")
    if req.cwd:
        if not isinstance(req.cwd, str) or "\x00" in req.cwd:
            raise ValueError("cwd is not a directory")
        workspace = Path(req.cwd).expanduser()
        if not workspace.is_dir():
            raise ValueError(f"cwd is not a directory: {req.cwd}")
    else:
        workspace = space_workspace(
            default_workspace_root(), space_id, bot_key)
    names = secret_names_judged(req.secret_names)
    if names is None:
        raise PermissionError(
            "secret_names invalid; host command not executed")
    # lease-check-c: judge timeout BEFORE acquiring the vault lease
    # (a tampered timeout leaked the lease unclosed), and judge the
    # injected env complete like the terminal service (incomplete
    # injection executed silently without the requested secret).
    if req.timeout_seconds is None:
        timeout = HOST_COMMAND_MAX_TIMEOUT_SECONDS
    else:
        judged_timeout = max_seconds_or_none(req.timeout_seconds)
        if judged_timeout is None:
            raise ValueError("timeout_seconds invalid")
        timeout = min(judged_timeout, HOST_COMMAND_MAX_TIMEOUT_SECONDS)
    lease = None
    injected: Dict[str, str] = {}
    try:
        if names:
            from src.common.terminal_value import env_map_or_none
            from src.computer.terminal.vault_provider import (
                vault_secret_provider)

            lease = vault_secret_provider(space_id, names, bot_key=bot_key)
            judged_env = env_map_or_none(getattr(lease, "env", None))
            injected = ({k: v for k, v in judged_env.items() if k in names}
                        if judged_env is not None else {})
            if set(injected) != set(names):
                raise PermissionError(
                    "vault_unavailable: secret provider returned "
                    "incomplete injection; command not executed")
        env = LocalEnvironment(
            workspace=workspace, space_id=space_id, bot_key=bot_key,
            config=TerminalConfig(
                max_timeout_seconds=HOST_COMMAND_MAX_TIMEOUT_SECONDS))
        result = env.execute(_argv_for(req), float(timeout),
                             injected_env=injected)
    finally:
        if lease is not None:
            lease.close()
    stdout = result["stdout"]
    stderr = result["stderr"]
    return {
        "stdout": stdout["text"],
        "stderr": stderr["text"],
        "returncode": result["exit_code"],
        "exit_code": result["exit_code"],
        "timed_out": result["timed_out"],
        "duration_ms": result["duration_ms"],
        "backend": "local",
        "space_id": space_id,
        "truncated": bool(stdout["truncated"] or stderr["truncated"]),
    }
