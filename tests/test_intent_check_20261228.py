"""Intent-check guards (2026-12-28).

Registration: docs/INTENT-CHECK-20261228.md
Scope: intent residual shapes -- decomposer negated
compute/code directive, negation spent on its own
clause, hyphen-compound absence, intent_gate
whole-word/shadow/negation judgement in the TS core.
Execution first batch/b/c, executor a-f, verifier
a-c, planner/plan not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_intent_check_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH",
                      os.path.join(_TMP, "audit.db"))

import pytest  # noqa: E402

import src.kernels.execution as E  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_event_bus(monkeypatch):
    # Per-test isolation only: a module-level assignment poisons
    # the whole shard process at collection time (CI 53176648993:
    # goals trace stayed empty because execution lifecycle events
    # were swallowed shard-wide).
    monkeypatch.setattr(E, "publish_event", lambda **kw: None)


def _names(text):
    d = E.GoalDecomposer.__new__(E.GoalDecomposer)
    d.agent_ids = None
    d.capability_registry = None
    tasks = d.decompose(E.Goal(id="g1", natural_language=text))
    return [t.name for t in tasks]


def test_negated_compute_and_code_conjure_nothing():
    for text in ("do not calculate 2+3", "never calculate 2+3",
                 "不要计算 2+3", "do not run python: print(1)",
                 "never run code: print(1)", "do not sum 2 and 3",
                 "never sum 2 and 3", "不要计算2+3"):
        assert _names(text) == ["Execute"], text
    # Positive forms and a positive second clause keep working.
    assert _names("calculate 2+3") == ["Compute"]
    assert _names("python: print(1)") == ["Compute"]
    assert _names("sum 2 and 3") == ["Compute"]
    assert _names("do not calculate 2+3, search cats") == ["Search"]
    assert _names("calculate 2+3, do not search") == ["Compute"]


def test_negation_spent_on_its_own_clause():
    assert _names("do not search, plan it") == ["Plan"]
    assert _names("never search, but plan") == ["Plan"]
    assert _names("no plan, just search") == ["Search"]
    assert _names("without a plan, search") == ["Search"]
    assert _names("don't search for cats, plan instead") == ["Plan"]
    # Parenthetical negation still negates its keyword.
    assert _names("do not, under any circumstances, search") == [
        "Execute"]
    assert _names("do not forget to search for cats") == ["Search"]


def test_hyphen_compound_names_absence():
    assert _names("plan-less search") == ["Search"]
    assert _names("search-free plan") == ["Plan"]
    assert _names("no-search plan") == ["Plan"]
    assert _names("search for cats and plan it") == ["Search", "Plan"]
