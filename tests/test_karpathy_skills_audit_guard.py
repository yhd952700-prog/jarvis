"""Karpathy-skills audit guard (queue 136, design learned).

multica-ai/andrej-karpathy-skills: one short CLAUDE.md of four
coding-agent behaviour rules (think before coding, simplicity
first, surgical changes, goal-driven execution), same text as a
skill and a Cursor rule. Not Karpathy's own repo. Jarvis stricter:
assumptions stated, ambiguity asked, no unrequested features or
speculative abstraction, surgical scope, verifiable success
criteria plus verification plan, garbage None never starts.
"""
from src.common.agent_value import (
    coding_task_may_start,
    judged_coding_discipline,
)

GOOD = dict(
    space_id="space-1",
    assumptions_stated=True,
    ambiguity="none",
    owner_asked_when_unclear=False,
    scope_files=3,
    unrequested_features=False,
    new_abstractions=0,
    surgical=True,
    success_criteria="guard test green",
    verification_planned=True,
    trivial=False,
)


def test_disciplined_task_starts():
    assert judged_coding_discipline(**GOOD) == "start"
    assert coding_task_may_start(**GOOD) is True
    assert judged_coding_discipline(
        **{**GOOD, "ambiguity": "major",
           "owner_asked_when_unclear": True}) == "start"


def test_silent_assumptions_and_unclear_refused():
    assert judged_coding_discipline(
        **{**GOOD, "assumptions_stated": False}
    ) == "refuse_assumptions_silent"
    assert judged_coding_discipline(
        **{**GOOD, "ambiguity": "major"}
    ) == "refuse_unclear_not_asked"
    assert judged_coding_discipline(
        **{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"


def test_simplicity_and_surgical_refused():
    assert judged_coding_discipline(
        **{**GOOD, "unrequested_features": True}
    ) == "refuse_unrequested_features"
    assert judged_coding_discipline(
        **{**GOOD, "new_abstractions": 5}
    ) == "refuse_speculative_abstraction"
    assert judged_coding_discipline(
        **{**GOOD, "surgical": False}) == "refuse_collateral_edits"
    assert judged_coding_discipline(
        **{**GOOD, "scope_files": 0}) == "refuse_scope_unbounded"
    assert judged_coding_discipline(
        **{**GOOD, "scope_files": 500}) == "refuse_scope_unbounded"


def test_goal_and_verification_required():
    assert judged_coding_discipline(
        **{**GOOD, "success_criteria": ""}
    ) == "refuse_no_verifiable_goal"
    assert judged_coding_discipline(
        **{**GOOD, "verification_planned": False}
    ) == "refuse_no_verification_plan"


def test_garbage_none_never_starts():
    for bad in (None, True, 5, [], {}):
        assert judged_coding_discipline(
            **{**GOOD, "ambiguity": bad}) is None
    for bad in (None, True, "3", [], {}):
        assert coding_task_may_start(
            **{**GOOD, "scope_files": bad}) is False
    assert judged_coding_discipline(
        **{**GOOD, "surgical": 1}) is None
