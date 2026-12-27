"""Interactive shell / REPL CLI commands for Jarvis AI OS.

Provides an interactive shell with:
- Shell commands for exploring the system
- Command history
- Help system
- Tab completion (when readline is available)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List

from ..brand import resolve_brand
from ..common.shell_cli_value import (
    MAX_HISTORY,
    MAX_VARIABLES,
    args_or_none,
    command_fields_or_none,
    count_or_zero,
    history_clean,
    line_or_none,
    text_or_empty,
    var_name_or_none,
    var_value_or_none,
    variables_clean,
)
from ..version import APP_VERSION

_INVALID_ARGS = {"error": "Invalid arguments"}

# Dual-engine 165A: shell CLI judgement sole
# authority is the TS core
# sidecar/src/shell-cli-judgement.ts (IPC
# shell.cli, global_legacy envelope); this module
# only extracts typed facts (probe outcomes,
# counts, equality tokens, sort ranks) and refills
# the user's command text, arguments, variable
# values and history originals locally -- original
# text never crosses IPC. Command registry data,
# argparse registration, REPL input/output and
# brand/version/clock/id probes stay Python data
# plane; core unavailable fails closed, no shell
# verdict is fabricated.


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import shell_cli_judgement as contract

    return contract.judge(method, params)


def _probe(fn: Any) -> tuple[Any, BaseException | None]:
    """Run one typed-fact probe; capture outcome, never judge."""
    try:
        return fn(), None
    except Exception as exc:  # probe boundary: TS selects re-raise
        return None, exc


def _err(exc: BaseException | None) -> str | None:
    return type(exc).__name__ if exc is not None else None


def _truthy(value: Any) -> tuple[bool, BaseException | None]:
    result, exc = _probe(lambda: bool(value))
    return bool(result), exc


@dataclass
class ShellCommand:
    """A command available in the interactive shell.

    Direct construction is judged by ``shell_cli_value``
    (shell-check-c): garbage name/description/handler/aliases
    raise instead of storing and breaking help for all.
    """
    name: str
    description: str
    handler: Callable[[List[str]], Dict[str, Any]]
    aliases: List[str] = field(default_factory=list)
    category: str = "general"

    def __post_init__(self) -> None:
        fields = command_fields_or_none(
            self.name, self.description, self.handler,
            self.aliases, self.category)
        if fields is None:
            raise ValueError("invalid shell command")
        self.name = fields["name"]
        self.description = fields["description"]
        self.aliases = fields["aliases"]
        self.category = fields["category"]


class ShellSession:
    """Interactive shell session for Jarvis AI OS.

    Provides a REPL environment with commands for exploring the system.
    """

    def __init__(self) -> None:
        self._history: List[str] = []
        self._commands: Dict[str, ShellCommand] = {}
        self._running: bool = False
        self._context: Dict[str, Any] = {
            "started_at": datetime.utcnow().isoformat(),
            "commands_executed": 0,
            "variables": {},
        }
        self._register_builtin_commands()

    def _register_builtin_commands(self) -> None:
        """Register all built-in shell commands."""
        commands = [
            ShellCommand(
                name="help",
                description="Show available commands or help for a specific command",
                handler=self._cmd_help,
                aliases=["?", "h"],
                category="general",
            ),
            ShellCommand(
                name="exit",
                description="Exit the shell",
                handler=self._cmd_exit,
                aliases=["quit", "q"],
                category="general",
            ),
            ShellCommand(
                name="history",
                description="Show command history",
                handler=self._cmd_history,
                aliases=["hist"],
                category="general",
            ),
            ShellCommand(
                name="status",
                description="Show shell session status",
                handler=self._cmd_status,
                aliases=["stat"],
                category="general",
            ),
            ShellCommand(
                name="echo",
                description="Echo back arguments",
                handler=self._cmd_echo,
                category="general",
            ),
            ShellCommand(
                name="set",
                description="Set a shell variable",
                handler=self._cmd_set,
                category="general",
            ),
            ShellCommand(
                name="vars",
                description="List all shell variables",
                handler=self._cmd_vars,
                category="general",
            ),
            ShellCommand(
                name="clear",
                description="Clear the screen",
                handler=self._cmd_clear,
                aliases=["cls"],
                category="general",
            ),
            ShellCommand(
                name="time",
                description="Show current time",
                handler=self._cmd_time,
                category="system",
            ),
            ShellCommand(
                name="info",
                description="Show system information",
                handler=self._cmd_info,
                aliases=["about"],
                category="system",
            ),
            ShellCommand(
                name="whoami",
                description="Show current user/session info",
                handler=self._cmd_whoami,
                category="system",
            ),
            ShellCommand(
                name="version",
                description="Show Jarvis version",
                handler=self._cmd_version,
                aliases=["ver"],
                category="system",
            ),
            ShellCommand(
                name="agent",
                description="Agent management commands (use 'agent help' for subcommands)",
                handler=self._cmd_agent,
                category="management",
            ),
            ShellCommand(
                name="memory",
                description="Memory system commands (use 'memory help' for subcommands)",
                handler=self._cmd_memory,
                category="management",
            ),
            ShellCommand(
                name="health",
                description="Health check commands (use 'health help' for subcommands)",
                handler=self._cmd_health,
                category="system",
            ),
        ]
        for cmd in commands:
            self._commands[cmd.name] = cmd
            for alias in cmd.aliases:
                self._commands[alias] = cmd

    # =================================================================
    # Built-in command handlers (judgement in the TS core)
    # =================================================================

    def _registry_facts(self) -> tuple[list[Any], list[dict[str, Any]],
                                       BaseException | None,
                                       BaseException | None]:
        """Typed facts for the registry: equality tokens + sort ranks.

        Names/categories originals stay local; only token ids and
        sorted ranks cross IPC.
        """
        entries, entries_exc = _probe(
            lambda: [cmd for cmd in self._commands.values()
                     if isinstance(cmd, ShellCommand)
                     and command_fields_or_none(
                         cmd.name, cmd.description, cmd.handler,
                         cmd.aliases, cmd.category) is not None])
        if entries_exc is not None:
            return [], [], entries_exc, None
        names = [cmd.name for cmd in entries]
        cats = [cmd.category for cmd in entries]
        sort_exc: BaseException | None = None
        name_ranks: dict[Any, int] = {}
        cat_ranks: dict[Any, int] = {}
        try:
            name_ranks = {value: rank for rank, value in
                          enumerate(sorted(set(names)))}
            cat_ranks = {value: rank for rank, value in
                         enumerate(sorted(set(cats)))}
        except Exception as exc:  # sort probe: TS selects re-raise
            sort_exc = exc
        name_tokens: dict[Any, int] = {}
        cat_tokens: dict[Any, int] = {}
        facts = []
        for name, cat in zip(names, cats):
            if name not in name_tokens:
                name_tokens[name] = len(name_tokens)
            if cat not in cat_tokens:
                cat_tokens[cat] = len(cat_tokens)
            facts.append({
                "name_token": name_tokens[name],
                "name_rank": name_ranks.get(name, 0),
                "cat_token": cat_tokens[cat],
                "cat_rank": cat_ranks.get(cat, 0),
            })
        return entries, facts, None, sort_exc

    def _cmd_help(self, args: List[str]) -> Dict[str, Any]:
        """Help command handler."""
        judged = args_or_none(args)
        if judged is None:
            return dict(_INVALID_ARGS)
        args = judged
        args_truthy, args_exc = _truthy(args)
        target = None
        cmd = None
        target_exc: BaseException | None = None
        target_present = False
        target_truthy_exc: BaseException | None = None
        target_match = -1
        entries: list[Any] = []
        facts: list[dict[str, Any]] = []
        entries_exc: BaseException | None = None
        sort_exc: BaseException | None = None
        if args_truthy and args_exc is None:
            def _target() -> Any:
                found = args[0]
                return found, self._commands.get(found)
            probed, target_exc = _probe(_target)
            if target_exc is None:
                target, cmd = probed
                target_present, target_truthy_exc = _truthy(cmd)
                entries, facts, entries_exc, sort_exc = \
                    self._registry_facts()
                if entries_exc is None:
                    target_match = -2
                    for index, entry in enumerate(entries):
                        if entry is cmd:
                            target_match = index
                            break
                    if cmd is None:
                        target_match = -1
        else:
            entries, facts, entries_exc, sort_exc = \
                self._registry_facts()
        verdict = _judge("help", {
            "args_truthy": args_truthy,
            "args_error": _err(args_exc),
            "target_error": _err(target_exc),
            "target_truthy_error": _err(target_truthy_exc),
            "target_present": target_present,
            "target_match": target_match,
            "entries": facts,
            "entries_error": _err(entries_exc),
            "sort_error": _err(sort_exc),
        })
        action = verdict["action"]
        if action == "raise":
            source = verdict["source"]
            exc = {"args": args_exc, "target": target_exc,
                   "target_truthy": target_truthy_exc,
                   "entries": entries_exc,
                   "sort": sort_exc}[source]
            raise exc  # type: ignore[misc]
        if action == "detail":
            return {
                "command": cmd.name,
                "description": cmd.description,
                "aliases": list(cmd.aliases),
                "category": cmd.category,
                "usage": f"{cmd.name} [arguments...]",
            }
        if action == "unknown":
            return {"error": f"Unknown command: {target}"}
        name_by_token: dict[int, Any] = {}
        cat_by_token: dict[int, Any] = {}
        for entry, fact in zip(entries, facts):
            name_by_token.setdefault(fact["name_token"], entry.name)
            cat_by_token.setdefault(fact["cat_token"], entry.category)
        return {
            "available_commands": {
                cat_by_token[group["cat_token"]]: [
                    name_by_token[token]
                    for token in group["name_tokens"]]
                for group in verdict["groups"]
            },
            "total": verdict["total"],
            "hint": "Type 'help <command>' for detailed help on a command",
        }

    def _assemble(self, kind: str,
                  facts: dict[str, Any] | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"kind": kind}
        params.update(facts or {})
        return _judge("assemble", params)

    def _cmd_exit(self, args: List[str]) -> Dict[str, Any]:
        """Exit command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        verdict = self._assemble("exit")
        self._running = verdict["running"] is True
        context = self._context if isinstance(
            self._context, dict) else {}
        return {"status": "exiting",
                "commands_executed": count_or_zero(
                    context.get("commands_executed"))}

    def _cmd_history(self, args: List[str]) -> Dict[str, Any]:
        """History command handler."""
        judged = args_or_none(args)
        if judged is None:
            return dict(_INVALID_ARGS)
        args = judged
        self._history = history_clean(self._history)
        args_truthy, args_exc = _truthy(args)
        limit_value: str | None = None
        limit_exc: BaseException | None = None
        if args_truthy and args_exc is None:
            probed, limit_exc = _probe(lambda: int(args[0]))
            if limit_exc is None:
                limit_value = str(probed)
        history_len, len_exc = _probe(lambda: len(self._history))
        verdict = _judge("history", {
            "args_truthy": args_truthy,
            "args_error": _err(args_exc),
            "limit_value": limit_value,
            "limit_error": _err(limit_exc),
            "history_len": history_len or 0,
            "len_error": _err(len_exc),
        })
        if verdict["action"] == "raise":
            exc = {"args": args_exc, "limit": limit_exc,
                   "len": len_exc}[verdict["source"]]
            raise exc  # type: ignore[misc]
        history = self._history[verdict["start"]:]
        return {
            "count": verdict["count"],
            "total": verdict["total"],
            "history": [
                {"index": verdict["start"] + i, "command": cmd}
                for i, cmd in enumerate(history)
            ],
        }

    def _cmd_status(self, args: List[str]) -> Dict[str, Any]:
        """Status command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        context = self._context if isinstance(
            self._context, dict) else {}
        executed = count_or_zero(context.get("commands_executed"))
        history = history_clean(self._history)
        variables = variables_clean(context.get("variables"))
        verdict = self._assemble("status", {
            "commands_executed": executed,
            "history_size": len(history),
            "variables_count": len(variables),
            "running": self._running is True,
        })
        return {
            "session_started": text_or_empty(
                context.get("started_at")),
            "commands_executed": executed,
            "history_size": verdict["history_size"],
            "variables_count": verdict["variables_count"],
            "running": self._running is True,
        }

    def _cmd_echo(self, args: List[str]) -> Dict[str, Any]:
        """Echo command handler."""
        judged = args_or_none(args)
        if judged is None:
            return dict(_INVALID_ARGS)
        self._assemble("echo")
        return {"echo": " ".join(judged)}

    def _cmd_set(self, args: List[str]) -> Dict[str, Any]:
        """Set variable command handler."""
        judged = args_or_none(args)
        if judged is None:
            return dict(_INVALID_ARGS)
        args = judged
        args_len, len_exc = _probe(lambda: len(args))
        verdict = _judge("set", {
            "args_len": args_len or 0,
            "args_len_error": _err(len_exc),
        })
        if verdict["action"] == "raise":
            raise len_exc  # type: ignore[misc]
        if verdict["action"] == "usage":
            return {"error": "Usage: set <name> <value>"}
        name = var_name_or_none(args[0])
        value = var_value_or_none(" ".join(args[1:]))
        if name is None or value is None:
            return {"error": "Invalid variable name or value"}
        if not isinstance(self._context, dict):
            self._context = {"started_at": "", "commands_executed": 0,
                             "variables": {}}
        variables = variables_clean(self._context.get("variables"))
        if name not in variables and len(variables) >= MAX_VARIABLES:
            return {"error": "Too many variables"}
        variables[name] = value
        self._context["variables"] = variables
        return {"variable": name, "value": value, "status": "set"}

    def _cmd_vars(self, args: List[str]) -> Dict[str, Any]:
        """List variables command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        context = self._context if isinstance(
            self._context, dict) else {}
        variables = variables_clean(context.get("variables"))
        verdict = self._assemble(
            "vars", {"count": len(variables)})
        return {
            "count": verdict["count"],
            "variables": variables,
        }

    def _cmd_clear(self, args: List[str]) -> Dict[str, Any]:
        """Clear screen command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        self._assemble("clear")
        return {"action": "clear_screen"}

    def _cmd_time(self, args: List[str]) -> Dict[str, Any]:
        """Time command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        self._assemble("time")
        now = datetime.utcnow()
        return {
            "utc": now.isoformat(),
            "timestamp": now.timestamp(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
        }

    def _cmd_info(self, args: List[str]) -> Dict[str, Any]:
        """Info command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        self._assemble("info")
        return {
            "system": resolve_brand()["lockup"],
            "description": "Enterprise-grade AI operating system",
            "version": APP_VERSION,
            "architecture": "multi-agent",
            "components": [
                "Agent Runtime",
                "Memory System",
                "Knowledge Base",
                "Audit System",
                "Gateway",
                "Health Monitor",
            ],
        }

    def _cmd_whoami(self, args: List[str]) -> Dict[str, Any]:
        """Whoami command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        self._assemble("whoami")
        context = self._context if isinstance(
            self._context, dict) else {}
        return {
            "user": "shell-user",
            "session_id": f"shell-{id(self)}",
            "role": "interactive",
            "started_at": text_or_empty(context.get("started_at")),
        }

    def _cmd_version(self, args: List[str]) -> Dict[str, Any]:
        """Version command handler."""
        if args_or_none(args) is None:
            return dict(_INVALID_ARGS)
        self._assemble("version")
        return {"product": resolve_brand()["lockup"],
                "version": APP_VERSION}

    def _cmd_unimplemented(self, name: str, manager: str,
                           subcommands: List[str], note: str,
                           args: List[str]) -> Dict[str, Any]:
        """未接线命令唯一判定（backend-five23）：agent/memory/health
        此前三份逐字复制——只有 help 真服务，其余如实报
        not_implemented，绝不回显成已执行。判定在 TS 核
        （dual165 A），此处只探针 + 本地回填。"""
        judged = args_or_none(args)
        if judged is None:
            return dict(_INVALID_ARGS)
        args = judged
        args_truthy, args_exc = _truthy(args)
        first_eq_help: bool | None = None
        first_exc: BaseException | None = None
        if args_truthy and args_exc is None:
            probed, first_exc = _probe(lambda: bool(args[0] == "help"))
            if first_exc is None:
                first_eq_help = bool(probed)
        verdict = _judge("unimplemented", {
            "args_truthy": args_truthy,
            "args_error": _err(args_exc),
            "first_eq_help": first_eq_help,
            "first_error": _err(first_exc),
        })
        if verdict["action"] == "raise":
            exc = {"args": args_exc,
                   "first": first_exc}[verdict["source"]]
            raise exc  # type: ignore[misc]
        if verdict["action"] == "help":
            return {
                "subcommands": subcommands,
                "usage": f"{name} <subcommand> [options...]",
                "note": note,
            }
        return {
            "error": f"{name} {args[0]} is not implemented in this shell: no {manager} is wired here; use 'jarvis-cli {name} ...'",
            "status": "not_implemented",
            f"{name}_command": args[0],
            "args": args[1:],
        }

    def _cmd_agent(self, args: List[str]) -> Dict[str, Any]:
        """Agent subcommand handler (only ``help`` is served here)."""
        return self._cmd_unimplemented(
            "agent", "agent manager",
            ["list", "create", "get", "delete", "run", "status", "stop", "metrics", "logs"],
            "Full agent management available via CLI: jarvis-cli agent ...",
            args)

    def _cmd_memory(self, args: List[str]) -> Dict[str, Any]:
        """Memory subcommand handler (only ``help`` is served here)."""
        return self._cmd_unimplemented(
            "memory", "memory manager",
            ["add", "get", "search", "delete", "list", "stats", "clear", "export", "import"],
            "Full memory management available via CLI: jarvis-cli memory ...",
            args)

    def _cmd_health(self, args: List[str]) -> Dict[str, Any]:
        """Health subcommand handler (only ``help`` is served here)."""
        return self._cmd_unimplemented(
            "health", "health checker",
            ["check", "status", "components", "history", "liveness", "readiness"],
            "Full health checks available via CLI: jarvis-cli health ...",
            args)

    # =================================================================
    # Shell execution
    # =================================================================

    def execute(self, command_line: str) -> Dict[str, Any]:
        """Execute a single shell command.

        Args:
            command_line: The full command line string.

        Returns:
            Dict with command result.
        """
        if line_or_none(command_line) is None:
            return {"error": "Invalid command",
                    "hint": "Type 'help' for available commands"}
        stripped, strip_exc = _probe(lambda: command_line.strip())
        stripped_empty = False
        empty_exc: BaseException | None = None
        parts: Any = None
        split_exc: BaseException | None = None
        first: Any = None
        parts0_exc: BaseException | None = None
        cmd_name: Any = None
        lower_exc: BaseException | None = None
        args: Any = None
        args_slice_exc: BaseException | None = None
        cmd: Any = None
        get_exc: BaseException | None = None
        cmd_present = False
        cmd_truthy_exc: BaseException | None = None
        if strip_exc is None:
            empty, empty_exc = _truthy(stripped)
            stripped_empty = not empty if empty_exc is None else False
        if strip_exc is None and empty_exc is None \
                and not stripped_empty:
            parts, split_exc = _probe(lambda: stripped.split())
            if split_exc is None:
                first, parts0_exc = _probe(lambda: parts[0])
            if split_exc is None and parts0_exc is None:
                cmd_name, lower_exc = _probe(lambda: first.lower())
            if split_exc is None and parts0_exc is None \
                    and lower_exc is None:
                args, args_slice_exc = _probe(lambda: parts[1:])
            if split_exc is None and parts0_exc is None \
                    and lower_exc is None and args_slice_exc is None:
                cmd, get_exc = _probe(
                    lambda: self._commands.get(cmd_name))
            if get_exc is None and split_exc is None \
                    and parts0_exc is None and lower_exc is None \
                    and args_slice_exc is None:
                cmd_present, cmd_truthy_exc = _truthy(cmd)
        verdict = _judge("execute_plan", {
            "strip_error": _err(strip_exc),
            "empty_error": _err(empty_exc),
            "stripped_empty": stripped_empty,
            "split_error": _err(split_exc),
            "parts0_error": _err(parts0_exc),
            "lower_error": _err(lower_exc),
            "args_slice_error": _err(args_slice_exc),
            "get_error": _err(get_exc),
            "cmd_present": cmd_present,
            "cmd_truthy_error": _err(cmd_truthy_exc),
        })
        if verdict.get("record"):
            self._history = history_clean(self._history)
            self._history.append(stripped)
            self._history = self._history[-MAX_HISTORY:]
            if not isinstance(self._context, dict):
                self._context = {"started_at": "",
                                 "commands_executed": 0,
                                 "variables": {}}
            self._context["commands_executed"] = count_or_zero(
                self._context.get("commands_executed")) + 1
        action = verdict["action"]
        if action == "empty":
            return {}
        if action == "raise":
            exc = {"strip": strip_exc, "empty": empty_exc,
                   "split": split_exc, "parts0": parts0_exc,
                   "lower": lower_exc,
                   "args_slice": args_slice_exc,
                   "get": get_exc,
                   "cmd_truthy": cmd_truthy_exc}[verdict["source"]]
            raise exc  # type: ignore[misc]
        if action == "unknown":
            return {"error": f"Unknown command: {cmd_name}",
                    "hint": "Type 'help' for available commands"}
        if not isinstance(cmd, ShellCommand) \
                or not callable(cmd.handler):
            return {"error": f"Unknown command: {cmd_name}",
                    "hint": "Type 'help' for available commands"}
        result: Any = None
        handler_exc: BaseException | None = None
        try:
            result = cmd.handler(args)
        except Exception as exc:  # TS selects wrapping below
            handler_exc = exc
        wrap = _judge("execute_wrap",
                      {"handler_error": handler_exc is not None})
        if wrap["action"] == "wrap_error":
            return {"error": f"Command error: {handler_exc}"}
        if not isinstance(result, dict):
            return {"error": "Command error: invalid result"}
        return result

    def run_interactive(self) -> int:
        """Run the interactive shell.

        Returns:
            Exit code.
        """
        self._running = True
        print(f"{resolve_brand()['lockup']} Shell")
        print("Type 'help' for available commands, 'exit' to quit.")
        print()

        while self._running:
            try:
                line = input("jarvis> ")
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if not line.strip():
                continue

            result = self.execute(line)
            if result:
                if "error" in result:
                    print(f"Error: {result['error']}")
                    if "hint" in result:
                        print(f"  {result['hint']}")
                elif result.get("action") == "clear_screen":
                    # Print ANSI clear code
                    print("\033[2J\033[H", end="")
                else:
                    print(json.dumps(result, indent=2, ensure_ascii=False))

        print("Goodbye!")
        return 0


# =====================================================================
# CLI Parser
# =====================================================================


def register_shell_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register shell subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_shell = subparsers.add_parser("shell", help="Interactive shell / REPL")
    shell_sub = p_shell.add_subparsers(dest="shell_command")

    # shell start (default)
    shell_sub.add_parser("start", help="Start interactive shell")

    # shell exec
    p_exec = shell_sub.add_parser("exec", help="Execute a single shell command")
    p_exec.add_argument("command", help="Command to execute")

    # shell history
    p_hist = shell_sub.add_parser("history", help="Show shell command history")
    p_hist.add_argument("--limit", type=int, default=20, help="History limit")

    # shell help
    p_help = shell_sub.add_parser("help", help="Show shell help")
    p_help.add_argument("command", nargs="?", help="Specific command to get help for")


# =====================================================================
# Command Handler
# =====================================================================


def handle_shell_command(
    args: argparse.Namespace, session: ShellSession
) -> int:
    """Dispatch a shell CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        session: ShellSession instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    if not all(callable(getattr(session, name, None))
               for name in ("execute", "_cmd_history", "_cmd_help")):
        print(json.dumps({"error": "Invalid shell session"},
                         indent=2, ensure_ascii=False))
        return 1
    shell_command = getattr(args, "shell_command", None)
    if shell_command is not None \
            and not isinstance(shell_command, str):
        print(json.dumps({"error": "Invalid shell command"},
                         indent=2, ensure_ascii=False))
        return 1
    truthy, truthy_exc = _truthy(shell_command)
    eq: dict[str, bool | None] = {
        "eq_start": None, "eq_exec": None,
        "eq_history": None, "eq_help": None}
    eq_exc: dict[str, BaseException | None] = {
        "eq_start": None, "eq_exec": None,
        "eq_history": None, "eq_help": None}
    # Sequential equality probes mirror the old
    # short-circuit dispatch order.
    for key, target in (("eq_start", "start"), ("eq_exec", "exec"),
                        ("eq_history", "history"),
                        ("eq_help", "help")):
        eq[key] = None
        eq_exc[key] = None
        if truthy_exc is not None or not truthy:
            continue
        if any(eq[prior] for prior in eq):
            continue
        probed, exc = _probe(
            lambda target=target: bool(shell_command == target))
        eq_exc[key] = exc
        if exc is None:
            eq[key] = bool(probed)
        if exc is not None:
            break
    verdict = _judge("handle_plan", {
        "truthy": truthy,
        "truthy_error": _err(truthy_exc),
        "eq_start": eq["eq_start"],
        "eq_start_error": _err(eq_exc["eq_start"]),
        "eq_exec": eq["eq_exec"],
        "eq_exec_error": _err(eq_exc["eq_exec"]),
        "eq_history": eq["eq_history"],
        "eq_history_error": _err(eq_exc["eq_history"]),
        "eq_help": eq["eq_help"],
        "eq_help_error": _err(eq_exc["eq_help"]),
    })
    if verdict["action"] == "raise":
        source = verdict["source"]
        exc = truthy_exc if source == "truthy" else eq_exc[source]
        raise exc  # type: ignore[misc]
    if verdict["action"] == "interactive":
        return session.run_interactive()
    if verdict["action"] == "unknown":
        outcome = _judge("handle_outcome", {"outcome": "unknown"})
        print(f"Unknown shell command: {shell_command}")
        return outcome["exit_code"]
    try:
        command = getattr(args, "command", None)
        if verdict["action"] == "exec":
            if line_or_none(command) is None:
                raise ValueError("Invalid command")
            result = session.execute(command)
        elif verdict["action"] == "history":
            limit = getattr(args, "limit", None)
            if isinstance(limit, bool) \
                    or not isinstance(limit, int):
                raise ValueError("Invalid history limit")
            result = session._cmd_history([str(limit)])
        else:
            if command is not None and args_or_none([command]) is None:
                raise ValueError("Invalid command")
            result = session._cmd_help(
                [command] if command else [])
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except ValueError as exc:
        outcome = _judge("handle_outcome",
                         {"outcome": "value_error"})
        print(json.dumps({"error": str(exc)}, indent=2,
                         ensure_ascii=False))
        return outcome["exit_code"]
    outcome = _judge("handle_outcome", {"outcome": "ok"})
    return outcome["exit_code"]
