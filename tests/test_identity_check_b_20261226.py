"""Identity residual check (identity-check-b 2026-12-26).

Prior identity-check covered the identity body fields. This
batch covers the resolution/mapping faces: container/bool/int
refs and record fields must never str()-ify into an identity,
empty names never match, duplicate canonical ids are conflicts,
and principals never character-split.
"""
from __future__ import annotations

from src.workbench.agent_identity import (
    normalize_name,
    prune_backfill_backups,
    resolve_agent_ref,
    resolve_employee_ref,
)
from src.workbench.identity_mapping import (
    build_identity_mapping,
    collect_identity_mapping,
)

BOTS = [
    {"id": 123, "name": "Alice"},
    {"id": True, "name": "Bob"},
    {"id": ["x"], "name": "Carol"},
    {"id": "bot-1", "name": 123},
    {"id": "bot-2", "name": "123"},
    {"id": "bot-3", "name": "Dup"},
    {"id": "bot-3", "name": "Dup"},
]


def test_resolution_never_str_ifies_garbage_into_identity():
    for ref in (123, True, ["x"], {"id": "bot-1"}):
        result = resolve_agent_ref(ref, BOTS)
        assert result.agent_id is None and not result.ambiguous
    # Garbage-id rows are invisible; the real "123"-named bot wins.
    assert resolve_agent_ref("123", BOTS).agent_id == "bot-2"
    assert resolve_agent_ref("Alice", BOTS).agent_id is None
    assert normalize_name(["贾维斯"]) == ""
    assert normalize_name(True) == ""
    # Bare string / dict collections never iterate into rows.
    assert resolve_agent_ref("bot-1", "bot-1").agent_id is None
    assert resolve_agent_ref("bot-1", {"bot-1": 1}).agent_id is None
    emp = resolve_employee_ref(123, [{"name": "123", "employee_id": 456}])
    assert emp.agent_id is None


def test_duplicate_same_id_rows_are_one_candidate():
    result = resolve_agent_ref("Dup", BOTS)
    assert result.agent_id == "bot-3"
    assert result.matched_by == "unique_name"


def test_mapping_garbage_empty_name_and_duplicate_id():
    mapping = build_identity_mapping(
        bots=[
            {"id": 123, "name": "Alice", "owner": ["o"]},
            {"id": "bot-1", "name": "", "owner": "o1"},
            {"id": "bot-1", "name": "DupId", "owner": "o1"},
        ],
        employees=[
            {"name": "Alice", "employee_id": "123"},
            {"name": "", "employee_id": "emp-1"},
        ],
        team_members=[
            {"member_id": True, "name": "Bob", "active": "false",
             "owner": "o1"},
        ],
    )
    entries = mapping["entries"]
    # Garbage bot id row dropped, duplicate canonical id conflict.
    assert mapping["summary"]["workbench_bots"] == 2
    dup = [e for e in entries if e["canonical_id"] == "bot-1"]
    assert len(dup) == 2
    assert all("duplicate_workbench_id" in e["conflicts"] for e in dup)
    # Empty-name legacy never matches the empty-name bot.
    assert all(e["match_status"] != "matched" for e in entries)
    # Garbage team id/active never ride out as "True"/"false".
    bob = [e for e in entries if e["display_name"] == "Bob"][0]
    assert bob["legacy_ids"]["team_members"] == [""]
    assert bob["sources"]["team_members"][0]["active"] is None


def test_collect_principals_never_character_split():
    seen = {}

    class WB:
        def list_bots(self, principals):
            seen["principals"] = principals
            return []

    class Emp:
        def list_employees(self):
            return []

    class Team:
        def list_members(self, principal):
            return []

    collect_identity_mapping(
        "alice", workbench_store=WB(), employee_store=Emp(),
        team_store=Team())
    assert seen["principals"] == []
    collect_identity_mapping(
        ["alice", 123, True, " alice ", "bob"],
        workbench_store=WB(), employee_store=Emp(), team_store=Team())
    assert seen["principals"] == ["alice", "bob"]


def test_prune_params_judged_no_crash_no_fake_dry_run():
    result = prune_backfill_backups(
        "abc", retention_days="x", max_count="x",
        now=float("nan"), dry_run="false")
    assert result["scanned"] == 0
    assert result["dry_run"] is False
    assert result["retention_days"] == 90.0
    assert result["max_count"] == 5
