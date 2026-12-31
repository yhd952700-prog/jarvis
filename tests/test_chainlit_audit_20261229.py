from src.common.step_value import (
    judged_step_visibility,
    step_may_show,
)

BASE = dict(step_kind="tool", cot_mode="tool_only",
            io_redacted=True, recorded=True)


def test_tool_step_shows_named_when_redacted_and_recorded():
    assert judged_step_visibility(**BASE) == "show_named_step"
    assert step_may_show(**BASE) is True
    kw = {**BASE, "cot_mode": "hidden"}
    assert judged_step_visibility(**kw) == "show_named_step"


def test_chain_of_thought_never_shows_raw():
    kw = {**BASE, "step_kind": "chain_of_thought"}
    assert judged_step_visibility(**kw) == "hide_cot_recorded"
    assert step_may_show(**kw) is False
    # Chainlit-style cot=full is refused: raw CoT never displays.
    kw = {**kw, "cot_mode": "full"}
    assert judged_step_visibility(**kw) == "refuse_cot_full"
    assert step_may_show(**kw) is False


def test_unredacted_or_unrecorded_step_refuses():
    kw = {**BASE, "io_redacted": False}
    assert judged_step_visibility(**kw) == "refuse_unredacted_io"
    assert step_may_show(**kw) is False
    # Hidden never means not recorded: audit keeps every step.
    kw = {**BASE, "recorded": False}
    assert judged_step_visibility(**kw) == "refuse_unrecorded"
    kw = {**BASE, "step_kind": "chain_of_thought",
          "recorded": False}
    assert judged_step_visibility(**kw) == "refuse_unrecorded"


def test_garbage_never_shows():
    for bad in ("TOOL", "thinking", "", None, 1, True):
        assert judged_step_visibility(
            **{**BASE, "step_kind": bad}) is None
        assert step_may_show(**{**BASE, "step_kind": bad}) is False
    for bad in ("FULL", "all", "", None, 0):
        assert judged_step_visibility(
            **{**BASE, "cot_mode": bad}) is None
    for field in ("io_redacted", "recorded"):
        for bad in ("true", 1, None):
            assert judged_step_visibility(
                **{**BASE, field: bad}) is None
