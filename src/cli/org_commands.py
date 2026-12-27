"""Organization CLI commands for Jarvis AI OS.

Provides command-line interface for organization management:
- org tree, org teams, org members
- org add-member, org remove-member
- org roles, org capacity
- org performance
"""

from __future__ import annotations

import argparse
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from src.common.env_parse import demo_seed_enabled as _demo_seed_enabled
from src.common.org_value import org_capacity, org_cli_flag, org_id
from src.common.cli_value import (
    bool_or_raise,
    command_label,
    enum_or_raise,
    namespace_or_raise,
    optional_text_or_raise,
    text_list_or_raise,
    text_or_raise,
)


class OrgRole(str, Enum):
    """Organizational role levels."""
    INDIVIDUAL_CONTRIBUTOR = "individual_contributor"
    LEAD = "lead"
    MANAGER = "manager"
    DIRECTOR = "director"
    VP = "vp"
    CTO = "cto"


@dataclass
class Team:
    """A team within the organization."""
    team_id: str
    name: str
    parent_id: Optional[str] = None
    description: str = ""
    manager_id: Optional[str] = None
    member_ids: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        text_or_raise(self.team_id, "team_id")
        text_or_raise(self.name, "name")
        optional_text_or_raise(self.parent_id, "parent_id")
        text_or_raise(self.description, "description", allow_empty=True)
        optional_text_or_raise(self.manager_id, "manager_id")
        text_list_or_raise(self.member_ids, "member_ids")


@dataclass
class Member:
    """An organization member (human or agent)."""
    member_id: str
    name: str
    role: OrgRole
    email: str = ""
    team_id: Optional[str] = None
    is_agent: bool = False
    capacity_pct: float = 100.0
    joined_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self) -> None:
        text_or_raise(self.member_id, "member_id")
        text_or_raise(self.name, "name")
        enum_or_raise(self.role, "role", OrgRole)
        text_or_raise(self.email, "email", allow_empty=True)
        optional_text_or_raise(self.team_id, "team_id")
        bool_or_raise(self.is_agent, "is_agent")
        self.capacity_pct = org_capacity(self.capacity_pct)
        text_or_raise(self.joined_at, "joined_at")


# Dual-engine 152A: OrgManager judgement sole authority
# is the TS core sidecar/src/org-cli-judgement.ts (IPC
# org.cli, global_legacy envelope); this module only
# extracts typed facts (id equality codes, name
# lexicographic ranks, role equality probes,
# truthiness/lookup/length probe outcomes, capacity
# numeric facts) and refills team/member names, emails
# and descriptions locally -- original text never
# crosses IPC. Argparse registration/dispatch, demo
# seed data, Team/Member dataclasses and in-memory
# storage stay Python data plane; core unavailable
# fails closed, no org verdict is fabricated.
_ERROR_TYPES = {
    "TypeError": TypeError,
    "ValueError": ValueError,
    "KeyError": KeyError,
    "AttributeError": AttributeError,
    "OverflowError": OverflowError,
    "ZeroDivisionError": ZeroDivisionError,
    "RecursionError": RecursionError,
}


def _judge(method: str, params: dict[str, Any],
           gate_errors: dict[str, Exception] | None = None,
           ) -> dict[str, Any]:
    from src.dual_engine import org_cli as contract

    verdict = contract.judge(method, contract.GLOBAL_SPACE, params)
    error = verdict.get("error")
    if error:
        if gate_errors and error in gate_errors:
            raise gate_errors[error]
        raise _ERROR_TYPES.get(error, ValueError)(
            f"org cli judgement: {error} in org data")
    return verdict


def _amount_fact(value: Any) -> dict[str, Any]:
    """Numeric fact extraction (not judgement): kind + decimal string."""
    if isinstance(value, bool):
        return {"kind": "bool", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"kind": "int", "value": str(value)}
    if isinstance(value, float):
        return {"kind": "float", "value": repr(value)}
    return {"kind": "bad", "value": ""}


def _decode_num(fact: dict[str, Any]) -> Any:
    if fact.get("kind") == "int":
        return int(fact["value"])
    return float(fact["value"])


def _codes(values: list) -> Any:
    """Equality codes: equal values share a code; text stays local."""
    reps: list = []
    codes: list = []
    for value in values:
        for index, rep in enumerate(reps):
            if rep == value:
                codes.append(index)
                break
        else:
            reps.append(value)
            codes.append(len(reps) - 1)
    return codes, reps


def _truthy(value: Any) -> Any:
    try:
        return bool(value), None
    except Exception as exc:
        return False, type(exc).__name__


def _length(value: Any) -> Any:
    try:
        return len(value), None
    except Exception as exc:
        return 0, type(exc).__name__


def _eq(left: Any, right: Any) -> bool:
    try:
        return bool(left == right)
    except Exception:
        return False


def _identity_index(items: list, target: Any) -> int:
    for index, item in enumerate(items):
        if item is target:
            return index
    return -1


def _name_facts(names: list) -> list:
    """Name ordering facts: str rank, numeric value, or other kind."""
    str_names = sorted({name for name in names if isinstance(name, str)})
    ranks = {name: index for index, name in enumerate(str_names)}
    facts = []
    for name in names:
        if isinstance(name, str):
            facts.append({"name_kind": "str", "name_rank": ranks[name],
                          "name_num": None})
        elif isinstance(name, (bool, int, float)):
            facts.append({"name_kind": "num", "name_rank": 0,
                          "name_num": _amount_fact(name)})
        elif name is None:
            facts.append({"name_kind": "none", "name_rank": 0,
                          "name_num": None})
        else:
            facts.append({"name_kind": "other", "name_rank": 0,
                          "name_num": None})
    return facts


class OrgManager:
    """In-memory organization manager for CLI operations.

    Provides organizational hierarchy, team management, member management,
    capacity tracking, and performance metrics.
    """

    def __init__(self) -> None:
        self._teams: Dict[str, Team] = {}
        self._members: Dict[str, Member] = {}
        if _demo_seed_enabled():
            self._seed_sample_data()

    def _seed_sample_data(self) -> None:
        """Seed with sample organization data (demo mode only).

        Only called when JARVIS_DEMO_SEED=1. Sample members are
        fictional demo data, never production state.
        """
        # Teams
        teams_data = [
            ("team-exec", "Executive Team", None, "Top-level leadership"),
            ("team-eng", "Engineering", "team-exec", "Engineering department"),
            ("team-research", "Research", "team-eng", "AI research team"),
            ("team-platform", "Platform", "team-eng", "Platform engineering"),
            ("team-product", "Product", "team-exec", "Product department"),
        ]
        for tid, name, parent, desc in teams_data:
            self._teams[tid] = Team(
                team_id=tid, name=name, parent_id=parent, description=desc
            )

        # Members
        members_data = [
            ("m-001", "Alice Chen", OrgRole.CTO, "team-exec", "alice@example.com", False),
            ("m-002", "Bob Wang", OrgRole.DIRECTOR, "team-eng", "bob@example.com", False),
            ("m-003", "Charlie Li", OrgRole.MANAGER, "team-research", "charlie@example.com", False),
            ("m-004", "Diana Zhang", OrgRole.LEAD, "team-research", "diana@example.com", False),
            ("m-005", "Eve Liu", OrgRole.INDIVIDUAL_CONTRIBUTOR, "team-research", "eve@example.com", False),
            ("m-006", "agent-research-1", OrgRole.INDIVIDUAL_CONTRIBUTOR, "team-research", "", True),
            ("m-007", "agent-research-2", OrgRole.INDIVIDUAL_CONTRIBUTOR, "team-research", "", True),
            ("m-008", "Frank Wu", OrgRole.MANAGER, "team-platform", "frank@example.com", False),
            ("m-009", "Grace Sun", OrgRole.LEAD, "team-platform", "grace@example.com", False),
            ("m-010", "Henry Lin", OrgRole.DIRECTOR, "team-product", "henry@example.com", False),
        ]
        for mid, name, role, team_id, email, is_agent in members_data:
            # Deterministic capacity: derived from the member id's
            # numeric suffix, NOT hash() (hash() is salted per process).
            suffix = "".join(ch for ch in mid if ch.isdigit())
            member = Member(
                member_id=mid,
                name=name,
                role=role,
                email=email,
                team_id=team_id,
                is_agent=is_agent,
                capacity_pct=80.0 + (int(suffix) % 20 if suffix else 0),
            )
            self._members[mid] = member
            if team_id:
                self._teams[team_id].member_ids.append(mid)

        # Set managers
        self._teams["team-exec"].manager_id = "m-001"
        self._teams["team-eng"].manager_id = "m-002"
        self._teams["team-research"].manager_id = "m-003"
        self._teams["team-platform"].manager_id = "m-008"
        self._teams["team-product"].manager_id = "m-010"

    def get_org_tree(self, root: str | None = None) -> dict[str, Any]:
        """Get the organizational tree structure (TS judgement)."""
        teams = list(self._teams.values())
        members = list(self._members.values())
        codes, _ = _codes(
            [root] + [t.team_id for t in teams]
            + [t.parent_id for t in teams])
        root_code = codes[0]
        team_codes = codes[1:1 + len(teams)]
        parent_codes = codes[1 + len(teams):]
        root_truthy, root_error = _truthy(root)
        facts = []
        for index, team in enumerate(teams):
            try:
                looked = self._teams[team.team_id]
                lookup_index = _identity_index(teams, looked)
                lookup_error = None
            except Exception as exc:  # probe outcome; core judges order
                lookup_index, lookup_error = -1, type(exc).__name__
            manager_truthy, manager_truthy_error = _truthy(team.manager_id)
            manager_index, manager_error = -1, None
            manager_role_error = None
            if manager_truthy:
                try:
                    manager = self._members.get(team.manager_id)
                    manager_index = _identity_index(members, manager)
                    if manager is not None:
                        try:
                            _ = manager.role.value
                        except Exception as exc:
                            manager_role_error = type(exc).__name__
                except Exception as exc:
                    manager_error = type(exc).__name__
            count, count_error = _length(team.member_ids)
            facts.append({
                "team_code": team_codes[index],
                "parent_code": parent_codes[index],
                "lookup_index": lookup_index,
                "lookup_error": lookup_error,
                "manager_truthy": manager_truthy,
                "manager_truthy_error": manager_truthy_error,
                "manager_index": manager_index,
                "manager_error": manager_error,
                "manager_role_error": manager_role_error,
                "member_count": count,
                "member_count_error": count_error,
            })
        verdict = _judge("tree", {
            "root_code": root_code,
            "root_truthy": root_truthy,
            "root_truthy_error": root_error,
            "teams": facts,
            "total_members": len(members),
        })

        def refill(node: dict[str, Any]) -> dict[str, Any]:
            team = teams[node["index"]]
            manager = (
                members[node["manager_index"]]
                if node["manager_index"] >= 0 else None)
            return {
                "team_id": team.team_id,
                "name": team.name,
                "description": team.description,
                "manager": {
                    "id": manager.member_id,
                    "name": manager.name,
                    "role": manager.role.value,
                } if manager else None,
                "member_count": node["member_count"],
                "children": [refill(child) for child in node["children"]],
            }

        return {
            "root": "top" if verdict["root_is_top"] else root,
            "teams": [refill(node) for node in verdict["roots"]],
            "total_teams": verdict["total_teams"],
            "total_members": verdict["total_members"],
        }

    def list_teams(self) -> dict[str, Any]:
        """List all teams (TS ordering judgement)."""
        teams = list(self._teams.values())
        name_facts = _name_facts([t.name for t in teams])
        facts = []
        for index, team in enumerate(teams):
            count, count_error = _length(team.member_ids)
            facts.append({**name_facts[index],
                          "member_count": count,
                          "member_count_error": count_error})
        verdict = _judge("teams", {"teams": facts})
        return {
            "teams": [
                {
                    "team_id": teams[i].team_id,
                    "name": teams[i].name,
                    "parent_id": teams[i].parent_id,
                    "description": teams[i].description,
                    "manager_id": teams[i].manager_id,
                    "member_count": count,
                }
                for i, count in zip(
                    verdict["indices"], verdict["member_counts"], strict=True)
            ],
            "total": verdict["total"],
        }

    def list_members(
        self,
        team_id: str | None = None,
        role: str | None = None,
        is_agent: bool | None = None,
    ) -> dict[str, Any]:
        """List organization members (TS filter/sort judgement)."""
        members = list(self._members.values())
        team_truthy, team_error = _truthy(team_id)
        role_truthy, role_truthy_error = _truthy(role)
        name_facts = _name_facts([m.name for m in members])
        facts = []
        for index, member in enumerate(members):
            try:
                role_eq = bool(member.role.value == role)
                role_error = None
            except Exception as exc:
                role_eq, role_error = False, type(exc).__name__
            facts.append({
                **name_facts[index],
                "team_eq": _eq(member.team_id, team_id),
                "role_eq": role_eq,
                "role_error": role_error,
                "is_agent_eq": _eq(member.is_agent, is_agent),
            })
        verdict = _judge("members", {
            "team_truthy": team_truthy,
            "team_truthy_error": team_error,
            "role_truthy": role_truthy,
            "role_truthy_error": role_truthy_error,
            "is_agent_present": is_agent is not None,
            "members": facts,
        })
        return {
            "members": [
                {
                    "member_id": members[i].member_id,
                    "name": members[i].name,
                    "role": members[i].role.value,
                    "email": members[i].email,
                    "team_id": members[i].team_id,
                    "is_agent": members[i].is_agent,
                    "capacity_pct": members[i].capacity_pct,
                }
                for i in verdict["indices"]
            ],
            "total": verdict["total"],
        }

    def add_member(
        self,
        name: str,
        role: str,
        team_id: str | None = None,
        email: str = "",
        is_agent: bool = False,
    ) -> dict[str, Any]:
        """Add a member (TS gate judgement; storage stays local)."""
        team_truthy, team_truthy_error = _truthy(team_id)
        try:
            team_present = team_id in self._teams
            team_error = None
        except Exception as exc:
            team_present, team_error = False, type(exc).__name__
        try:
            role_value: str | None = OrgRole(role).value
            role_error = None
        except Exception as exc:
            role_value, role_error = None, type(exc).__name__
        verdict = _judge("add_gate", {
            "team_truthy": team_truthy,
            "team_truthy_error": team_truthy_error,
            "team_present": team_present,
            "team_error": team_error,
            "role_error": role_error,
            "role_value": role_value,
        }, gate_errors={
            "team_not_found": ValueError(f"Team not found: {org_id(team_id)}"),
            "ValueError": ValueError(f"{org_id(role)} is not a valid OrgRole"),
        })
        member_id = f"m-{uuid.uuid4().hex[:6]}"
        member = Member(
            member_id=member_id,
            name=name,
            role=OrgRole(verdict["role_value"]),
            email=email,
            team_id=team_id,
            is_agent=is_agent,
        )
        self._members[member_id] = member
        if team_id:
            self._teams[team_id].member_ids.append(member_id)
        return {
            "member_id": member.member_id,
            "name": member.name,
            "role": member.role.value,
            "email": member.email,
            "team_id": member.team_id,
            "is_agent": member.is_agent,
            "joined_at": member.joined_at,
        }

    def remove_member(self, member_id: str) -> dict[str, Any]:
        """Remove a member (TS gate judgement; storage stays local)."""
        if not org_id(member_id):
            raise ValueError("Member not found: ")
        try:
            member = self._members.get(member_id)
            member_error = None
        except Exception as exc:
            member, member_error = None, type(exc).__name__
        member_truthy, member_truthy_error = _truthy(member)
        team_truthy, team_truthy_error = _truthy(
            member.team_id if member is not None else None)
        team = None
        team_lookup_error = None
        contains, contains_error = False, None
        if member is not None and team_truthy:
            try:
                team = self._teams[member.team_id]
            except Exception as exc:
                team_lookup_error = type(exc).__name__
            if team is not None:
                try:
                    contains = member_id in team.member_ids
                except Exception as exc:
                    contains_error = type(exc).__name__
        verdict = _judge("remove_gate", {
            "member_error": member_error,
            "member_present": member is not None,
            "member_truthy": member_truthy,
            "member_truthy_error": member_truthy_error,
            "team_truthy": team_truthy,
            "team_truthy_error": team_truthy_error,
            "team_lookup_error": team_lookup_error,
            "contains": contains,
            "contains_error": contains_error,
        }, gate_errors={
            "member_not_found": ValueError(
                f"Member not found: {org_id(member_id)}"),
        })
        if verdict["remove_from_team"] and team is not None:
            team.member_ids.remove(member_id)
        del self._members[member_id]
        return {"status": "removed", "member_id": member_id}

    def list_roles(self) -> dict[str, Any]:
        """List all organizational roles (TS counting judgement)."""
        members = list(self._members.values())
        verdict = _judge("roles", {
            "members": [
                {"role_eq": [_eq(member.role, role) for role in OrgRole]}
                for member in members
            ],
        })
        role_values = [role.value for role in OrgRole]
        return {
            "roles": [
                {
                    "name": role_values[row["level"]],
                    "level": row["level"],
                    "member_count": row["count"],
                }
                for row in verdict["roles"]
            ],
        }

    def get_capacity(self, team_id: str | None = None) -> dict[str, Any]:
        """Get team/member capacity information (TS aggregation)."""
        members = list(self._members.values())
        team_items = list(self._teams.items())
        team_truthy, team_error = _truthy(team_id)
        member_facts = []
        for member in members:
            agent_truthy, agent_error = _truthy(member.is_agent)
            member_facts.append({
                "team_eq": _eq(member.team_id, team_id),
                "is_agent_truthy": agent_truthy,
                "is_agent_truthy_error": agent_error,
                "capacity": _amount_fact(member.capacity_pct),
            })
        team_facts = []
        for tid, team in team_items:
            count, count_error = _length(team.member_ids)
            ids_truthy, ids_error = _truthy(team.member_ids)
            try:
                member_ids = list(team.member_ids)
                capacities_error = None
            except Exception as exc:
                member_ids, capacities_error = [], type(exc).__name__
            slots = []
            for mid in member_ids:
                try:
                    slot_member = self._members[mid]
                    slots.append({
                        "present": True, "error": None,
                        "capacity": _amount_fact(slot_member.capacity_pct),
                    })
                except Exception as exc:
                    slots.append({
                        "present": False, "error": type(exc).__name__,
                        "capacity": _amount_fact(0),
                    })
            team_facts.append({
                "team_eq": _eq(tid, team_id),
                "member_count": count,
                "member_count_error": count_error,
                "member_ids_truthy": ids_truthy,
                "member_ids_truthy_error": ids_error,
                "capacities": slots,
                "capacities_error": capacities_error,
            })
        verdict = _judge("capacity", {
            "team_truthy": team_truthy,
            "team_truthy_error": team_error,
            "members": member_facts,
            "teams": team_facts,
        })
        return {
            "scope": "organization" if verdict["scope_is_org"] else team_id,
            "total_members": verdict["total_members"],
            "total_capacity_pct": _decode_num(
                verdict["total_capacity_pct"]),
            "avg_capacity_pct": _decode_num(verdict["avg_capacity_pct"]),
            "agent_count": verdict["agent_count"],
            "human_count": verdict["human_count"],
            "by_team": {
                team_items[row["team_index"]][0]: {
                    "members": row["members"],
                    "avg_capacity": _decode_num(row["avg_capacity"]),
                }
                for row in verdict["by_team"]
            },
        }

    def get_performance(self, team_id: str | None = None) -> dict[str, Any]:
        """Get performance metrics (nulls; TS scope judgement).

        NOT AVAILABLE: OrgManager tracks teams, members and capacity
        only, so these metrics are null (with a note) instead of
        fabricated constants, and no members are ranked.
        """
        team_truthy, team_error = _truthy(team_id)
        verdict = _judge("performance", {
            "team_truthy": team_truthy,
            "team_truthy_error": team_error,
        })
        return {
            "scope": "organization" if verdict["scope_is_org"] else team_id,
            "period": "last_30_days",
            "tasks_completed": None,
            "avg_turnaround_hours": None,
            "quality_score": None,
            "collaboration_index": None,
            "top_performers": [],
            "note": (
                "Performance metrics are not available: OrgManager records "
                "teams, members and capacity only; no task completions, "
                "turnaround times, quality ratings or collaboration signals "
                "are tracked, so no values are reported and no members are "
                "ranked as top performers."
            ),
        }


# =====================================================================
# CLI Parser
# =====================================================================


def register_org_commands(
    subparsers: argparse._SubParsersAction,
) -> None:
    """Register org subcommands under the given argparse subparser.

    Args:
        subparsers: The parent subparsers action to attach to.
    """
    p_org = subparsers.add_parser("org", help="Organization management")
    org_sub = p_org.add_subparsers(dest="org_command", required=True)

    # org tree
    p_tree = org_sub.add_parser("tree", help="Show organization tree")
    p_tree.add_argument("--root", help="Root team ID (default: top level)")

    # org teams
    org_sub.add_parser("teams", help="List all teams")

    # org members
    p_members = org_sub.add_parser("members", help="List organization members")
    p_members.add_argument("--team", help="Filter by team ID")
    p_members.add_argument("--role", help="Filter by role")
    p_members.add_argument("--agent", action="store_true", help="Show only agents")
    p_members.add_argument("--human", action="store_true", help="Show only humans")

    # org add-member
    p_add = org_sub.add_parser("add-member", help="Add a member")
    p_add.add_argument("--name", required=True, help="Member name")
    p_add.add_argument(
        "--role",
        required=True,
        choices=[r.value for r in OrgRole],
        help="Member role",
    )
    p_add.add_argument("--team", help="Team ID")
    p_add.add_argument("--email", default="", help="Email address")
    p_add.add_argument("--agent", action="store_true", help="This is an AI agent")

    # org remove-member
    p_remove = org_sub.add_parser("remove-member", help="Remove a member")
    p_remove.add_argument("member_id", help="Member identifier")
    p_remove.add_argument("--force", action="store_true", help="Force removal")

    # org roles
    org_sub.add_parser("roles", help="List organizational roles")

    # org capacity
    p_capacity = org_sub.add_parser("capacity", help="Show capacity information")
    p_capacity.add_argument("--team", help="Filter by team ID")

    # org performance
    p_perf = org_sub.add_parser("performance", help="Show performance metrics")
    p_perf.add_argument("--team", help="Filter by team ID")


# =====================================================================
# Command Handler
# =====================================================================


def handle_org_command(
    args: argparse.Namespace, manager: OrgManager
) -> int:
    """Dispatch an org CLI command to the appropriate handler.

    Args:
        args: Parsed argparse namespace.
        manager: OrgManager instance.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    try:
        namespace_or_raise(args)
        if not isinstance(manager, OrgManager):
            raise ValueError("org manager unavailable")
        command = getattr(args, "org_command", None)
        if command == "tree":
            result = manager.get_org_tree(root=getattr(args, "root", None))
        elif command == "teams":
            result = manager.list_teams()
        elif command == "members":
            is_agent = None
            if org_cli_flag(getattr(args, "agent", False)):
                is_agent = True
            elif org_cli_flag(getattr(args, "human", False)):
                is_agent = False
            result = manager.list_members(
                team_id=getattr(args, "team", None),
                role=getattr(args, "role", None), is_agent=is_agent
            )
        elif command == "add-member":
            result = manager.add_member(
                name=getattr(args, "name", None),
                role=getattr(args, "role", None),
                team_id=getattr(args, "team", None),
                email=getattr(args, "email", ""),
                is_agent=org_cli_flag(getattr(args, "agent", False)),
            )
        elif command == "remove-member":
            result = manager.remove_member(getattr(args, "member_id", None))
        elif command == "roles":
            result = manager.list_roles()
        elif command == "capacity":
            result = manager.get_capacity(team_id=getattr(args, "team", None))
        elif command == "performance":
            result = manager.get_performance(team_id=getattr(args, "team", None))
        else:
            print(f"Unknown org command: {command_label(command)}")
            return 1

        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
    except (AttributeError, TypeError, KeyError):
        print(json.dumps({"error": "invalid org command input"},
                         indent=2, ensure_ascii=False))
        return 1
