"""shard19 regression: budget-store scans must not re-judge every row.

CI run 53218272052 shard 19: the 20-concurrent x 10-round
employee closure test timed out at 300s. At the timeout only
3 requests were still in flight, all inside assign ->
record_goal_usage -> _Store._find_key, which re-ran the full
shadow-field + id judgement for every stored employee row on
every lookup, serialised behind the process write lock:
O(rounds x employees x fields) pure judgement calls.

The fix memoises pure judgement functions (shadow_word,
_shadow_fields fold tables, task/agent id judgement) for
plain tokens only. These tests pin both halves: semantics
(shadow spellings, ambiguity, refused ids) are unchanged,
and repeated plain-token judgement is served from cache
instead of re-running the judgement ring.
"""
from __future__ import annotations

import pytest

from src.ai import budget
from src.common import budget_value, retention_value
from src.common.audit_value import _shadow_fields


def test_plain_id_judgement_memoised(monkeypatch):
    budget_value._TASK_ID_CACHE.pop("shard19-agent-1", None)
    calls = []
    real = budget_value._task_id_or_none_uncached

    def counting(value):
        calls.append(value)
        return real(value)

    monkeypatch.setattr(
        budget_value, "_task_id_or_none_uncached", counting)
    for _ in range(50):
        assert budget_value.id_or_none("shard19-agent-1") \
            == "shard19-agent-1"
    assert calls == ["shard19-agent-1"]


def test_refused_id_not_cached_and_still_refused():
    # Reserved/secret-shaped ids keep refusing and are never
    # retained in the plain-token cache.
    for _ in range(3):
        assert budget_value.id_or_none("unassigned") is None
    assert "unassigned" not in budget_value._TASK_ID_CACHE


def test_shadow_word_plain_token_memoised():
    retention_value._SHADOW_WORD_CACHE.pop("agent_id", None)
    assert retention_value.shadow_word("agent_id") == "agentid"
    assert retention_value._SHADOW_WORD_CACHE["agent_id"] \
        == "agentid"
    # Encoded spelling still decodes to the same word and is
    # not retained.
    assert retention_value.shadow_word("agent=5fid") == "agentid"
    assert "agent=5fid" not in retention_value._SHADOW_WORD_CACHE


def test_shadow_fields_semantics_unchanged():
    known = ("policy", "agent_id", "employee_name")
    # Exact fields keep; unknown keys drop.
    assert _shadow_fields(
        {"agent_id": "a1", "nope": 1}, known) == {"agent_id": "a1"}
    # Fullwidth shadow spelling is the same field.
    assert _shadow_fields(
        {"ａｇｅｎｔ＿ｉｄ": "a1"}, known) == {"agent_id": "a1"}
    # Exact + shadow together is a conflict, never a second row.
    assert _shadow_fields(
        {"agent_id": "a1", "ａｇｅｎｔ＿ｉｄ": "a2"}, known) is None


def _employees(count=200):
    return {
        f"emp-id-{i}": {
            "policy": {}, "window": "2027-01-02",
            "usage": {"calls": 1}, "releases": [],
            "space_id": "", "updated_at": "x",
            "agent_id": f"emp-id-{i}",
            "employee_name": f"r0-emp{i}",
        }
        for i in range(count)
    }


def test_find_key_over_many_rows_correct_and_ambiguous():
    employees = _employees()
    assert budget._Store._find_key(
        employees, "r0-emp199", "emp-id-199") == "emp-id-199"
    assert budget._Store._find_key(
        employees, "r0-emp7", "") == "emp-id-7"
    assert budget._Store._find_key(
        employees, "nobody", "emp-id-999") is None
    # A second row carrying the same agent_id is ambiguity:
    # fail closed, never pick one (cache must not hide it).
    employees["other-key"] = dict(
        employees["emp-id-3"], employee_name="someone-else")
    with pytest.raises(budget.BudgetStoreError):
        budget._Store._find_key(employees, "r0-emp3", "emp-id-3")
