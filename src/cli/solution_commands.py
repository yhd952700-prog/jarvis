"""Solution template CLI commands for Jarvis AI OS.

Provides command-line interface for solution template management:
- solution list, solution info, solution deploy
- solution status, solution configure
- solution metrics
"""

from __future__ import annotations

import argparse
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.cli_value import (
    command_label,
    dict_or_raise,
    enum_or_raise,
    namespace_or_raise,
    optional_text_or_raise,
    text_list_or_raise,
    text_or_raise,
)

from src.common.env_parse import demo_seed_enabled as _demo_seed_enabled


# Dual-engine 153A: SolutionManager judgement sole
# authority is the TS core
# sidecar/src/solution-cli-judgement.ts (IPC
# solution.cli, global_legacy envelope); this module
# only extracts typed facts (truthiness/equality/
# containment/lookup probe outcomes, lowered-name
# lexicographic ranks, slice index probes, uptime
# numeric facts) and refills template names,
# descriptions, tags, config and metrics values
# locally -- original text and config never cross
# IPC. Argparse registration/dispatch, demo seed
# data, SolutionTemplate/SolutionDeployment
# dataclasses and in-memory storage, uuid/timestamp
# generation and the config.update data-plane
# mutation stay Python data plane; core unavailable
# fails closed, no solution verdict is fabricated.

_ERROR_TYPES = {
    "TypeError": TypeError,
    "ValueError": ValueError,
    "KeyError": KeyError,
    "AttributeError": AttributeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
    "RecursionError": RecursionError,
    "RuntimeError": RuntimeError,
    "IndexError": IndexError,
    "LookupError": LookupError,
    "ArithmeticError": ArithmeticError,
}


def _judge(method: str, params: dict[str, Any],
           gate_errors: dict[str, Exception] | None = None,
           ) -> dict[str, Any]:
    from src.dual_engine import solution_cli as contract

    verdict = contract.judge(method, contract.GLOBAL_SPACE, params)
    error = verdict.get("error")
    if error:
        if gate_errors and error in gate_errors:
            raise gate_errors[error]
        raise _ERROR_TYPES.get(error, ValueError)(
            f"solution cli judgement: {error} in solution data")
    return verdict


def _truthy(value: Any) -> Any:
    try:
        return bool(value), None
    except Exception as exc:
        return False, type(exc).__name__


def _probe(fn: Any) -> Any:
    """Run one typed-fact probe; capture outcome, never judge."""
    try:
        return fn(), None
    except Exception as exc:
        return None, type(exc).__name__


def _amount_fact(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"kind": "bool", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "value": repr(value)}
    return {"kind": "bad", "value": ""}


def _name_fact(lowered: Any, ranks: dict) -> dict[str, Any]:
    if isinstance(lowered, str):
        return {"name_kind": "str", "name_rank": ranks[lowered],
                "name_num": None}
    if isinstance(lowered, (bool, int, float)):
        return {"name_kind": "num", "name_rank": 0,
                "name_num": _amount_fact(lowered)}
    if lowered is None:
        return {"name_kind": "none", "name_rank": 0, "name_num": None}
    return {"name_kind": "other", "name_rank": 0, "name_num": None}


def _uptime_probe(deployed_at: Any) -> dict[str, Any]:
    """Typed uptime facts: none / error kind / delta seconds.

    The max(0.0, round(x, 2)) judgement is the TS
    core's; parsing and the clock read stay local.
    """
    truthy, error = _truthy(deployed_at)
    if error:
        return {"uptime_kind": "error", "uptime_delta": None,
                "uptime_error": error}
    if not truthy:
        return {"uptime_kind": "none", "uptime_delta": None,
                "uptime_error": None}
    try:
        deployed = datetime.fromisoformat(deployed_at)
    except ValueError:
        return {"uptime_kind": "none", "uptime_delta": None,
                "uptime_error": None}
    except Exception as exc:
        return {"uptime_kind": "error", "uptime_delta": None,
                "uptime_error": type(exc).__name__}
    delta, error = _probe(
        lambda: (datetime.utcnow() - deployed).total_seconds())
    if error:
        return {"uptime_kind": "error", "uptime_delta": None,
                "uptime_error": error}
    return {"uptime_kind": "delta",
            "uptime_delta": _amount_fact(delta),
            "uptime_error": None}


def _lookup_probe(store: Any, key: Any) -> Any:
    """Dict .get probe: (value, present, truthy, error, truthy_error)."""
    value, error = _probe(lambda: store.get(key))
    if error:
        return None, False, False, error, None
    truthy, truthy_error = _truthy(value)
    return value, value is not None, truthy, None, truthy_error


class SolutionStatus(str, Enum):
    """Solution deployment status."""
    AVAILABLE = "available"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    FAILED = "failed"
    STOPPED = "stopped"
    UPDATING = "updating"


@dataclass
class SolutionTemplate:
    """A solution template definition."""
    solution_id: str
    name: str
    description: str
    category: str
    version: str
    author: str = ""
    tags: List[str] = field(default_factory=list)
    required_agents: List[str] = field(default_factory=list)
    required_plugins: List[str] = field(default_factory=list)
    config_schema: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self) -> None:
        text_or_raise(self.solution_id, "solution_id")
        text_or_raise(self.name, "name")
        text_or_raise(self.description, "description", allow_empty=True)
        text_or_raise(self.category, "category", allow_empty=True)
        text_or_raise(self.version, "version", allow_empty=True)
        text_or_raise(self.author, "author", allow_empty=True)
        text_list_or_raise(self.tags, "tags")
        text_list_or_raise(self.required_agents, "required_agents")
        text_list_or_raise(self.required_plugins, "required_plugins")
        dict_or_raise(self.config_schema, "config_schema")
        text_or_raise(self.created_at, "created_at")


@dataclass
class SolutionDeployment:
    """A deployed solution instance."""
    deployment_id: str
    solution_id: str
    name: str
    status: SolutionStatus = SolutionStatus.DEPLOYED
    config: Dict[str, Any] = field(default_factory=dict)
    deployed_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_updated: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        text_or_raise(self.deployment_id, "deployment_id")
        text_or_raise(self.solution_id, "solution_id")
        text_or_raise(self.name, "name")
        enum_or_raise(self.status, "status", SolutionStatus)
        dict_or_raise(self.config, "config")
        text_or_raise(self.deployed_at, "deployed_at")
        optional_text_or_raise(self.last_updated, "last_updated")
        dict_or_raise(self.metrics, "metrics")


class SolutionManager:
    """In-memory solution manager for CLI operations.

    Provides solution template listing, deployment, and management.
    """

    def __init__(self) -> None:
        self._templates: Dict[str, SolutionTemplate] = {}
        self._deployments: Dict[str, SolutionDeployment] = {}
        if _demo_seed_enabled():
            self._seed_sample_data()

    def _seed_sample_data(self) -> None:
        """Seed with sample solution data (demo mode only).

        Only runs when JARVIS_DEMO_SEED=1. The templates/deployment
        below are fictional demo data, never production state.
        """
        templates = [
            (
                "sol-customer-support",
                "Customer Support Agent",
                "Automated customer support with AI agents",
                "customer_service",
                "1.2.0",
                "jarvis",
                ["support", "customer", "chat"],
                ["executor", "analyst"],
                ["plugin-slack"],
            ),
            (
                "sol-code-review",
                "Code Review Assistant",
                "Automated code review and quality analysis",
                "development",
                "2.0.0",
                "jarvis",
                ["code-review", "devops", "quality"],
                ["critic", "analyst"],
                ["plugin-github"],
            ),
            (
                "sol-research-assistant",
                "Research Assistant",
                "AI-powered research and literature review",
                "research",
                "1.0.0",
                "jarvis",
                ["research", "analysis", "writing"],
                ["researcher", "analyst", "writer"],
                [],
            ),
            (
                "sol-data-pipeline",
                "Data Pipeline Manager",
                "Automated ETL and data processing pipelines",
                "data",
                "0.9.0",
                "community",
                ["data", "etl", "pipeline"],
                ["executor", "analyst"],
                [],
            ),
        ]
        for sid, name, desc, cat, ver, author, tags, agents, plugins in templates:
            self._templates[sid] = SolutionTemplate(
                solution_id=sid,
                name=name,
                description=desc,
                category=cat,
                version=ver,
                author=author,
                tags=tags,
                required_agents=agents,
                required_plugins=plugins,
                config_schema={"api_key": {"type": "string", "required": True}},
            )

        # One deployed solution
        self._deployments["dep-001"] = SolutionDeployment(
            deployment_id="dep-001",
            solution_id="sol-customer-support",
            name="Customer Support Production",
            status=SolutionStatus.DEPLOYED,
            config={"api_key": "********", "tier": "enterprise"},
            metrics={"tickets_handled": 1250, "satisfaction_score": 0.88},
        )

    def list_solutions(
        self,
        category: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List available solution templates (TS judgement)."""
        solutions = list(self._templates.values())
        category_truthy, category_error = _truthy(category)
        search_truthy, search_error = _truthy(search)
        search_lower = None
        search_lower_error = None
        if search_truthy and not search_error:
            search_lower, search_lower_error = _probe(
                lambda: search.lower())
        lowered_names = []
        sort_errors = []
        for solution in solutions:
            lowered, error = _probe(lambda s=solution: s.name.lower())
            lowered_names.append(lowered)
            sort_errors.append(error)
        str_names = sorted({
            name for name in lowered_names if isinstance(name, str)})
        ranks = {name: index for index, name in enumerate(str_names)}
        facts = []
        for index, solution in enumerate(solutions):
            category_eq, category_eq_error = (None, None)
            if category_truthy and not category_error:
                category_eq, category_eq_error = _probe(
                    lambda s=solution: bool(s.category == category))
            contains = {}
            if search_truthy and not search_error \
                    and not search_lower_error:
                name_hit, name_hit_error = _probe(
                    lambda s=solution: bool(
                        search_lower in s.name.lower()))
                desc_hit, desc_hit_error = _probe(
                    lambda s=solution: bool(
                        search_lower in s.description.lower()))
                tags_hit, tags_hit_error = _probe(
                    lambda s=solution: bool(any(
                        search_lower in t.lower() for t in s.tags)))
                contains = {
                    "name_contains": bool(name_hit),
                    "name_contains_error": name_hit_error,
                    "desc_contains": bool(desc_hit),
                    "desc_contains_error": desc_hit_error,
                    "tags_contains": bool(tags_hit),
                    "tags_contains_error": tags_hit_error,
                }
            else:
                contains = {
                    "name_contains": False,
                    "name_contains_error": None,
                    "desc_contains": False,
                    "desc_contains_error": None,
                    "tags_contains": False,
                    "tags_contains_error": None,
                }
            facts.append({
                "category_eq": bool(category_eq),
                "category_error": category_eq_error,
                **contains,
                "sort_error": sort_errors[index],
                **_name_fact(lowered_names[index], ranks),
            })
        import operator

        offset_index, offset_index_error = _probe(
            lambda: operator.index(offset))
        total_index, add_error = _probe(lambda: offset + limit)
        sum_index, sum_index_error = (None, None)
        if not add_error:
            sum_index, sum_index_error = _probe(
                lambda: operator.index(total_index))
        verdict = _judge("list", {
            "category_truthy": category_truthy,
            "category_truthy_error": category_error,
            "search_truthy": search_truthy,
            "search_truthy_error": search_error,
            "search_lower_error": search_lower_error,
            "items": facts,
            "offset_index": (str(offset_index)
                             if offset_index is not None else None),
            "offset_index_error": offset_index_error,
            "sum_index": (str(sum_index)
                          if sum_index is not None else None),
            "sum_index_error": sum_index_error,
            "add_error": add_error,
        })
        return {
            "total": verdict["total"],
            "limit": limit,
            "offset": offset,
            "items": [
                {
                    "id": solutions[i].solution_id,
                    "name": solutions[i].name,
                    "description": solutions[i].description,
                    "category": solutions[i].category,
                    "version": solutions[i].version,
                    "author": solutions[i].author,
                    "tags": solutions[i].tags,
                }
                for i in verdict["indices"]
            ],
        }

    def get_solution_info(self, solution_id: str) -> Dict[str, Any]:
        """Get detailed info about a solution template (TS gate)."""
        solution, present, truthy, error, truthy_error = \
            _lookup_probe(self._templates, solution_id)
        _judge("info", {
            "lookup_error": error, "present": present,
            "truthy": truthy, "truthy_error": truthy_error,
        }, gate_errors={
            "solution_not_found": ValueError(
                f"Solution not found: {solution_id}"),
        })
        return {
            "id": solution.solution_id,
            "name": solution.name,
            "description": solution.description,
            "category": solution.category,
            "version": solution.version,
            "author": solution.author,
            "tags": solution.tags,
            "required_agents": solution.required_agents,
            "required_plugins": solution.required_plugins,
            "config_schema": solution.config_schema,
            "created_at": solution.created_at,
        }

    def deploy_solution(
        self,
        solution_id: str,
        name: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Deploy a solution template (TS gate)."""
        contains, contains_error = _probe(
            lambda: bool(solution_id in self._templates))
        config_truthy, config_error = _truthy(config)
        verdict = _judge("deploy", {
            "contains_error": contains_error,
            "contains": bool(contains),
            "config_truthy": config_truthy,
            "config_truthy_error": config_error,
        }, gate_errors={
            "solution_not_found": ValueError(
                f"Solution not found: {solution_id}"),
        })
        deployment_id = f"dep-{uuid.uuid4().hex[:8]}"
        deployment = SolutionDeployment(
            deployment_id=deployment_id,
            solution_id=solution_id,
            name=name,
            status=SolutionStatus.DEPLOYING,
            config=config if verdict["use_config"] else {},
        )
        self._deployments[deployment_id] = deployment
        deployment.status = SolutionStatus(verdict["status"])
        return {
            "deployment_id": deployment.deployment_id,
            "solution_id": deployment.solution_id,
            "name": deployment.name,
            "status": deployment.status.value,
            "config": deployment.config,
            "deployed_at": deployment.deployed_at,
        }

    def get_deployment_status(self, deployment_id: str) -> Dict[str, Any]:
        """Get the status of a deployed solution (TS gate)."""
        deployment, present, truthy, error, truthy_error = \
            _lookup_probe(self._deployments, deployment_id)
        uptime = {"uptime_kind": "none", "uptime_delta": None,
                  "uptime_error": None}
        field_errors = []
        if present and truthy and not error and not truthy_error:
            for access in (
                    lambda: deployment.deployment_id,
                    lambda: deployment.solution_id,
                    lambda: deployment.name,
                    lambda: deployment.status.value,
                    lambda: deployment.deployed_at,
                    lambda: deployment.last_updated):
                _, field_error = _probe(access)
                field_errors.append({"error": field_error})
            deployed_at, deployed_error = _probe(
                lambda: deployment.deployed_at)
            if deployed_error:
                uptime = {"uptime_kind": "error",
                          "uptime_delta": None,
                          "uptime_error": deployed_error}
            else:
                uptime = _uptime_probe(deployed_at)
        verdict = _judge("status", {
            "lookup_error": error, "present": present,
            "truthy": truthy, "truthy_error": truthy_error,
            "field_errors": field_errors,
            **uptime,
        }, gate_errors={
            "deployment_not_found": ValueError(
                f"Deployment not found: {deployment_id}"),
        })
        encoded = verdict["uptime_seconds"]
        return {
            "deployment_id": deployment.deployment_id,
            "solution_id": deployment.solution_id,
            "name": deployment.name,
            "status": deployment.status.value,
            "deployed_at": deployment.deployed_at,
            "last_updated": deployment.last_updated,
            "uptime_seconds": (
                None if encoded is None
                else float(encoded["value"])),
        }

    def configure_solution(
        self,
        deployment_id: str,
        config: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Update configuration of a deployed solution (TS gate)."""
        deployment, present, truthy, error, truthy_error = \
            _lookup_probe(self._deployments, deployment_id)
        verdict = _judge("configure", {
            "lookup_error": error, "present": present,
            "truthy": truthy, "truthy_error": truthy_error,
        }, gate_errors={
            "deployment_not_found": ValueError(
                f"Deployment not found: {deployment_id}"),
        })
        deployment.config.update(config)
        deployment.last_updated = datetime.utcnow().isoformat()
        deployment.status = SolutionStatus(verdict["status"])
        return {
            "deployment_id": deployment_id,
            "status": verdict["status"],
            "config": deployment.config,
            "updated_at": deployment.last_updated,
        }

    def get_solution_metrics(self, deployment_id: str) -> Dict[str, Any]:
        """Get metrics for a deployed solution (TS gate).

        success_rate, avg_response_time_ms and cost_estimate are null
        (with a note): the deployment records no success/failure
        counts, latency observations or cost data, so no real values
        can be computed for them.
        """
        deployment, present, truthy, error, truthy_error = \
            _lookup_probe(self._deployments, deployment_id)
        tasks = satisfaction = None
        tasks_error = satisfaction_error = None
        solution_id_error = None
        if present and truthy and not error and not truthy_error:
            _, solution_id_error = _probe(
                lambda: deployment.solution_id)
            tasks, tasks_error = _probe(
                lambda: deployment.metrics.get("tickets_handled"))
            satisfaction, satisfaction_error = _probe(
                lambda: deployment.metrics.get("satisfaction_score"))
        _judge("metrics", {
            "lookup_error": error, "present": present,
            "truthy": truthy, "truthy_error": truthy_error,
            "solution_id_error": solution_id_error,
            "tasks_error": tasks_error,
            "satisfaction_error": satisfaction_error,
        }, gate_errors={
            "deployment_not_found": ValueError(
                f"Deployment not found: {deployment_id}"),
        })
        return {
            "deployment_id": deployment_id,
            "solution_id": deployment.solution_id,
            "period": "last_30_days",
            "metrics": {
                "tasks_completed": tasks,
                "success_rate": None,
                "avg_response_time_ms": None,
                "user_satisfaction": satisfaction,
                "cost_estimate": None,
            },
            "note": (
                "success_rate, avg_response_time_ms and cost_estimate are "
                "not available: the deployment records no success/failure "
                "counts, latency observations or cost data. tasks_completed "
                "and user_satisfaction are null when the deployment records "
                "no such value."
            ),
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_solution_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register solution subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_sol = subparsers.add_parser("solution", help="Solution template management")
    sol_sub = p_sol.add_subparsers(dest="solution_command", required=True)

    # solution list
    p_list = sol_sub.add_parser("list", help="List available solutions")
    p_list.add_argument("--category", help="Filter by category")
    p_list.add_argument("--search", help="Search keyword")
    p_list.add_argument("--limit", type=int, default=20, help="Result limit")
    p_list.add_argument("--offset", type=int, default=0, help="Pagination offset")

    # solution info
    p_info = sol_sub.add_parser("info", help="Get solution details")
    p_info.add_argument("solution_id", help="Solution identifier")

    # solution deploy
    p_deploy = sol_sub.add_parser("deploy", help="Deploy a solution")
    p_deploy.add_argument("solution_id", help="Solution template ID")
    p_deploy.add_argument("--name", required=True, help="Deployment name")
    p_deploy.add_argument("--config", help="JSON string with configuration")

    # solution status
    p_status = sol_sub.add_parser("status", help="Get deployment status")
    p_status.add_argument("deployment_id", help="Deployment identifier")

    # solution configure
    p_config = sol_sub.add_parser("configure", help="Configure a deployed solution")
    p_config.add_argument("deployment_id", help="Deployment identifier")
    p_config.add_argument("--config", required=True, help="JSON string with config updates")

    # solution metrics
    p_metrics = sol_sub.add_parser("metrics", help="Get solution metrics")
    p_metrics.add_argument("deployment_id", help="Deployment identifier")


# =====================================================================
# Command Handler
# =====================================================================


def handle_solution_command(
    args: argparse.Namespace, manager: SolutionManager
) -> int:
    """Dispatch a solution CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: SolutionManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        namespace_or_raise(args)
        if args.solution_command == "list":
            result = manager.list_solutions(
                category=args.category,
                search=args.search,
                limit=args.limit,
                offset=args.offset,
            )
        elif args.solution_command == "info":
            result = manager.get_solution_info(args.solution_id)
        elif args.solution_command == "deploy":
            config = (json.loads(text_or_raise(args.config, "config"))
                      if args.config else None)
            result = manager.deploy_solution(
                args.solution_id, name=args.name, config=config
            )
        elif args.solution_command == "status":
            result = manager.get_deployment_status(args.deployment_id)
        elif args.solution_command == "configure":
            config = json.loads(text_or_raise(args.config, "config"))
            result = manager.configure_solution(args.deployment_id, config)
        elif args.solution_command == "metrics":
            result = manager.get_solution_metrics(args.deployment_id)
        else:
            print(f"Unknown solution command: {command_label(args.solution_command)}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
