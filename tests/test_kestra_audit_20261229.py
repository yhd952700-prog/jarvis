"""Kestra audit guard: draft/published flow revision verdict.

Triggers must only ever run the last published revision;
a draft being edited must never be what a schedule or
event fires, and a disabled flow never runs.
"""
from src.common.workflow_value import (
    flow_trigger_may_run,
    judged_flow_revision,
)


def test_published_revision_runs_draft_never_does():
    # published 3, newer draft 4 being edited: trigger runs 3
    assert judged_flow_revision(3, 4, False, 3) == "run_published"
    assert flow_trigger_may_run(3, 4, False, 3) is True
    # asking the trigger to run the draft revision refuses
    assert judged_flow_revision(3, 4, False, 4) == "refuse_draft"
    assert flow_trigger_may_run(3, 4, False, 4) is False
    # no draft: published is latest
    assert judged_flow_revision(3, None, False, 3) == "run_published"
    # draft equal to published is not a draft ahead
    assert judged_flow_revision(3, 3, False, 3) == "run_published"


def test_unpublished_and_disabled_never_run():
    # nothing published yet, only a draft exists
    assert judged_flow_revision(None, 1, False, 1) == "refuse_draft"
    assert judged_flow_revision(None, None, False, 1) == "refuse_unpublished"
    assert flow_trigger_may_run(None, 1, False, 1) is False
    # disabled flag stops even the published revision
    assert judged_flow_revision(3, 4, True, 3) == "refuse_disabled"
    assert flow_trigger_may_run(3, 4, True, 3) is False


def test_stale_or_unknown_revision_refuses():
    # trigger pinned to an old revision no longer published
    assert judged_flow_revision(5, None, False, 3) == "refuse_stale"
    # revision beyond anything that exists
    assert judged_flow_revision(5, 6, False, 9) == "refuse_stale"
    assert flow_trigger_may_run(5, None, False, 3) is False


def test_garbage_refuses_never_runs():
    for args in [
        ("3", 4, False, 3),
        (3, "4", False, 3),
        (3, 4, "false", 3),
        (3, 4, False, "3"),
        (True, 4, False, 3),
        (3, 4, False, True),
        (0, None, False, 0),
        (-1, None, False, -1),
        (3, 2, False, 3),
        (3, 4, False, 0),
        (3.0, 4, False, 3),
        (10 ** 9, None, False, 10 ** 9),
    ]:
        assert judged_flow_revision(*args) is None
        assert flow_trigger_may_run(*args) is False
