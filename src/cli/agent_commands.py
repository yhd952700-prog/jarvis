"""Agent management CLI commands for Jarvis AI OS.

Provides command-line interface for managing AI agents including:
- agent list, agent create, agent get, agent delete
- agent run, agent status, agent stop
- agent metrics, agent logs

AgentManager judgement sole authority is the TS core
``sidecar/src/agent-cli-judgement.ts`` (IPC
``agent.cli``, global_legacy envelope); this module
only probes typed facts and refills local text, and
fails closed when the core is unavailable.
"""

from __future__ import annotations

import argparse
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from src.common.cli_value import dict_or_raise, int_or_raise, optional_text_or_raise, text_or_raise


class CliAgentStatus(str, Enum):
    """Agent runtime status."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class AgentRecord:
    """An agent record stored in the CLI registry."""
    agent_id: str
    name: str
    role: str
    status: CliAgentStatus = CliAgentStatus.IDLE
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_run: Optional[str] = None
    total_tasks: int = 0
    config: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        text_or_raise(self.agent_id, "agent_id")
        text_or_raise(self.name, "name")
        text_or_raise(self.role, "role")
        if not isinstance(self.status, CliAgentStatus):
            raise ValueError("status must be a CliAgentStatus")
        text_or_raise(self.description, "description", allow_empty=True)
        text_or_raise(self.created_at, "created_at")
        if self.last_run is not None:
            text_or_raise(self.last_run, "last_run")
        int_or_raise(self.total_tasks, "total_tasks", minimum=0)
        dict_or_raise(self.config, "config")


class AgentManager:
    """In-memory agent manager for CLI operations.

    In a production deployment this would delegate to the agent runtime
    service. For the CLI scaffold we maintain an in-memory registry so
    commands are independently testable.

    Judgement sole authority is the TS core
    ``sidecar/src/agent-cli-judgement.ts`` (IPC
    ``agent.cli``, global_legacy envelope, dual-engine
    301st batch A); this class only probes in the old
    order, extracts typed facts and refills local text.
    Core unavailable raises fail-closed; no Python
    fallback verdict is fabricated.
    """

    def __init__(self) -> None:
        self._agents: Dict[str, AgentRecord] = {}

    @staticmethod
    def _judge(phase: str, params: dict[str, Any]) -> dict[str, Any]:
        from src.dual_engine import agent_cli_judgement as contract

        return contract.judge(
            "agent_cli", contract.GLOBAL_SPACE,
            {"phase": phase, **params})

    def list_agents(
        self,
        role: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List agents with optional filtering."""
        role = optional_text_or_raise(role, "role")
        status = optional_text_or_raise(status, "status")
        limit = int_or_raise(limit, "limit")
        offset = int_or_raise(offset, "offset")
        agents = list(self._agents.values())
        verdict = self._judge("list", {
            "has_role_filter": bool(role),
            "has_status_filter": bool(status),
            "limit_is_int": isinstance(limit, int),
            "offset_is_int": isinstance(offset, int),
            "limit": int(limit) if isinstance(limit, int) else 0,
            "offset": int(offset) if isinstance(offset, int) else 0,
            "entries": [
                {
                    "role_eq": bool(role and a.role == role),
                    "status_eq": bool(
                        status and a.status.value == status),
                }
                for a in agents
            ],
        })
        if verdict.get("action") == "raise_slice":
            raise TypeError(
                "slice indices must be integers or None or "
                "have an __index__ method")
        return {
            "total": verdict["total"],
            "limit": limit,
            "offset": offset,
            "items": [
                {
                    "id": agents[index].agent_id,
                    "name": agents[index].name,
                    "role": agents[index].role,
                    "status": agents[index].status.value,
                    "description": agents[index].description,
                    "created_at": agents[index].created_at,
                    "last_run": agents[index].last_run,
                    "total_tasks": agents[index].total_tasks,
                }
                for index in verdict["order"]
            ],
        }

    def create_agent(
        self,
        name: str,
        role: str,
        description: str = "",
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Create a new agent."""
        name = text_or_raise(name, "name")
        role = text_or_raise(role, "role")
        description = text_or_raise(description, "description", allow_empty=True)
        if config is not None:
            config = dict(dict_or_raise(config, "config"))
        verdict = self._judge(
            "create", {"config_truthy": bool(config)})
        agent_id = str(uuid.uuid4())
        agent = AgentRecord(
            agent_id=agent_id,
            name=name,
            role=role,
            status=CliAgentStatus(verdict["status"]),
            description=description,
            config=config if verdict.get("use_config") else {},
        )
        self._agents[agent_id] = agent
        return {
            "id": agent.agent_id,
            "name": agent.name,
            "role": agent.role,
            "status": agent.status.value,
            "description": agent.description,
            "created_at": agent.created_at,
            "config": agent.config,
        }

    def _existing(self, agent_id: str) -> AgentRecord:
        agent_id = text_or_raise(agent_id, "agent_id")
        agent = self._agents.get(agent_id)
        verdict = self._judge(
            "exists", {"exists": agent is not None})
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        return agent  # type: ignore[return-value]

    def get_agent(self, agent_id: str) -> Dict[str, Any]:
        """Get details for a specific agent."""
        agent = self._existing(agent_id)
        return {
            "id": agent.agent_id,
            "name": agent.name,
            "role": agent.role,
            "status": agent.status.value,
            "description": agent.description,
            "created_at": agent.created_at,
            "last_run": agent.last_run,
            "total_tasks": agent.total_tasks,
            "config": agent.config,
        }

    def delete_agent(self, agent_id: str) -> Dict[str, Any]:
        """Delete an agent."""
        agent_id = text_or_raise(agent_id, "agent_id")
        verdict = self._judge(
            "exists", {"exists": agent_id in self._agents})
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        del self._agents[agent_id]
        return {"status": "deleted", "agent_id": agent_id}

    def run_agent(self, agent_id: str, task: str = "") -> Dict[str, Any]:
        """Start / run an agent with an optional task."""
        agent_id = text_or_raise(agent_id, "agent_id")
        task = text_or_raise(task, "task", allow_empty=True)
        agent = self._agents.get(agent_id)
        verdict = self._judge("transition", {
            "exists": agent is not None,
            "kind": 0,
            "total_tasks": int(agent.total_tasks) if agent else 0,
        })
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        agent.status = CliAgentStatus(verdict["status"])
        agent.last_run = datetime.utcnow().isoformat()
        agent.total_tasks = verdict["total_tasks"]
        return {
            "agent_id": agent_id,
            "status": agent.status.value,
            "task": task,
            "started_at": agent.last_run,
        }

    def agent_status(self, agent_id: str) -> Dict[str, Any]:
        """Get runtime status of an agent."""
        agent = self._existing(agent_id)
        return {
            "agent_id": agent_id,
            "status": agent.status.value,
            "total_tasks": agent.total_tasks,
            "last_run": agent.last_run,
        }

    def stop_agent(self, agent_id: str) -> Dict[str, Any]:
        """Stop a running agent."""
        agent_id = text_or_raise(agent_id, "agent_id")
        agent = self._agents.get(agent_id)
        verdict = self._judge("transition", {
            "exists": agent is not None,
            "kind": 1,
            "total_tasks": int(agent.total_tasks) if agent else 0,
        })
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        agent.status = CliAgentStatus(verdict["status"])
        agent.total_tasks = verdict["total_tasks"]
        return {
            "agent_id": agent_id,
            "status": agent.status.value,
            "stopped_at": datetime.utcnow().isoformat(),
        }

    def agent_metrics(self, agent_id: str) -> Dict[str, Any]:
        """Get performance metrics for an agent.

        No per-agent metrics store exists: this CLI registry only
        tracks ``total_tasks`` / ``status`` in memory, and
        ``src.ai.usage_meter`` only aggregates provider-reported token
        usage inside one live meter scope (no per-agent history, no
        response-time or success-rate recording). The measured fields
        are therefore returned as null with ``metrics_unavailable``
        instead of fabricated numbers. ``total_tasks`` and ``status``
        are real values from this registry.
        """
        agent_id = text_or_raise(agent_id, "agent_id")
        agent = self._agents.get(agent_id)
        verdict = self._judge(
            "metrics", {"exists": agent is not None})
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        return {
            "agent_id": agent_id,
            "total_tasks": agent.total_tasks,
            "status": agent.status.value,
            "avg_response_time_ms": None,
            "success_rate": None,
            "tokens_used": None,
            "metrics_unavailable": verdict["unavailable"],
            "detail": (
                "No per-agent metrics are collected: response time, "
                "success rate, and token usage are not recorded for "
                "agents in this registry."
            ),
        }

    def agent_logs(
        self, agent_id: str, limit: int = 50, level: str = "info"
    ) -> Dict[str, Any]:
        """Get logs for an agent.

        No log store is wired to this registry, so there are no real
        log entries to return. Returns an empty list explicitly marked
        ``logs_unavailable`` instead of a synthesized log line.
        """
        agent_id = text_or_raise(agent_id, "agent_id")
        limit = int_or_raise(limit, "limit")
        level = text_or_raise(level, "level")
        verdict = self._judge(
            "logs", {"exists": agent_id in self._agents})
        if not verdict.get("found"):
            raise ValueError(f"Agent not found: {agent_id}")
        return {
            "agent_id": agent_id,
            "level": level,
            "limit": limit,
            "entries": [],
            "logs_unavailable": verdict["unavailable"],
            "detail": (
                "No agent log store is wired to this registry; "
                "no log entries are available."
            ),
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_agent_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register agent subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_agent = subparsers.add_parser("agent", help="AI agent management")
    agent_sub = p_agent.add_subparsers(dest="agent_command", required=True)

    # agent list
    p_list = agent_sub.add_parser("list", help="List all agents")
    p_list.add_argument("--role", help="Filter by agent role")
    p_list.add_argument("--status", help="Filter by agent status")
    p_list.add_argument("--limit", type=int, default=20, help="Result limit")
    p_list.add_argument("--offset", type=int, default=0, help="Pagination offset")

    # agent create
    p_create = agent_sub.add_parser("create", help="Create a new agent")
    p_create.add_argument("--name", required=True, help="Agent display name")
    p_create.add_argument(
        "--role",
        required=True,
        choices=["manager", "researcher", "analyst", "critic", "creator", "executor", "qa", "planner", "general"],
        help="Agent role",
    )
    p_create.add_argument("--description", default="", help="Agent description")
    p_create.add_argument("--config", help="JSON string with agent config")

    # agent get
    p_get = agent_sub.add_parser("get", help="Get agent details")
    p_get.add_argument("agent_id", help="Agent identifier")

    # agent delete
    p_delete = agent_sub.add_parser("delete", help="Delete an agent")
    p_delete.add_argument("agent_id", help="Agent identifier")
    p_delete.add_argument("--force", action="store_true", help="Force delete")

    # agent run
    p_run = agent_sub.add_parser("run", help="Run / start an agent")
    p_run.add_argument("agent_id", help="Agent identifier")
    p_run.add_argument("--task", default="", help="Task description")

    # agent status
    p_status = agent_sub.add_parser("status", help="Get agent runtime status")
    p_status.add_argument("agent_id", help="Agent identifier")

    # agent stop
    p_stop = agent_sub.add_parser("stop", help="Stop a running agent")
    p_stop.add_argument("agent_id", help="Agent identifier")

    # agent metrics
    p_metrics = agent_sub.add_parser("metrics", help="Get agent performance metrics")
    p_metrics.add_argument("agent_id", help="Agent identifier")

    # agent logs
    p_logs = agent_sub.add_parser("logs", help="Get agent logs")
    p_logs.add_argument("agent_id", help="Agent identifier")
    p_logs.add_argument("--limit", type=int, default=50, help="Max log entries")
    p_logs.add_argument(
        "--level",
        default="info",
        choices=["debug", "info", "warning", "error"],
        help="Minimum log level",
    )


# =====================================================================
# Command Handler
# =====================================================================


def handle_agent_command(args: argparse.Namespace, manager: AgentManager) -> int:
    """Dispatch an agent CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: AgentManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        if args.agent_command == "list":
            result = manager.list_agents(
                role=args.role,
                status=args.status,
                limit=args.limit,
                offset=args.offset,
            )
        elif args.agent_command == "create":
            config = json.loads(args.config) if args.config else None
            result = manager.create_agent(
                name=args.name,
                role=args.role,
                description=args.description,
                config=config,
            )
        elif args.agent_command == "get":
            result = manager.get_agent(args.agent_id)
        elif args.agent_command == "delete":
            result = manager.delete_agent(args.agent_id)
        elif args.agent_command == "run":
            result = manager.run_agent(args.agent_id, task=args.task)
        elif args.agent_command == "status":
            result = manager.agent_status(args.agent_id)
        elif args.agent_command == "stop":
            result = manager.stop_agent(args.agent_id)
        elif args.agent_command == "metrics":
            result = manager.agent_metrics(args.agent_id)
        elif args.agent_command == "logs":
            result = manager.agent_logs(
                args.agent_id, limit=args.limit, level=args.level
            )
        else:
            print(f"Unknown agent command: {args.agent_command}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
