"""Vercel AI SDK audit guard: multi-step stop-condition judgement."""
from src.common.stream_value import (
    judged_multistep_continue,
    multistep_may_continue,
)


def _judge(**over):
    kw = dict(steps_done=1, max_steps=5, pending_tool_calls=1,
              stop_tool_hit=False)
    kw.update(over)
    return judged_multistep_continue(**kw)


def test_continues_within_bounded_steps():
    assert _judge() == "continue"
    assert multistep_may_continue(
        steps_done=1, max_steps=5, pending_tool_calls=1,
        stop_tool_hit=False) is True


def test_no_stop_condition_refused_not_defaulted():
    # AI SDK trap: no stopWhen stops after the tool step, empty answer.
    assert _judge(max_steps=None) == "refuse_no_stop_condition"
    assert _judge(max_steps=0) is None
    assert _judge(max_steps=21) is None
    assert _judge(max_steps=True) is None


def test_stop_reasons_are_named():
    assert _judge(pending_tool_calls=0) == "stop_natural"
    assert _judge(steps_done=5) == "stop_step_limit"
    assert _judge(stop_tool_hit=True) == "stop_named_tool"


def test_garbage_reads_none_never_continues():
    assert _judge(steps_done=-1) is None
    assert _judge(steps_done="1") is None
    assert _judge(pending_tool_calls=-1) is None
    assert _judge(stop_tool_hit="yes") is None
    assert multistep_may_continue(
        steps_done=5, max_steps=5, pending_tool_calls=1,
        stop_tool_hit=False) is False
