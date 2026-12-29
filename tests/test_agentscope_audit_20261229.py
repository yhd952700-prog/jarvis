"""AgentScope audit guard: batched tool acting judgement.

Design learned from agentscope-ai/agentscope (Apache-2.0, Copyright
2024 Alibaba): ReAct loop with batched sequential/concurrent tool
acting.  Jarvis had no batch-mode authority: nothing judged when a
batch of tool calls may run concurrently versus must stay sequential.
"""
from src.common.tool_value import judged_tool_batch_mode


def _call(name, effect, depends_on=None):
    return {"name": name, "effect": effect,
            "depends_on": depends_on or []}


def test_all_read_independent_batch_may_run_concurrent():
    assert judged_tool_batch_mode(
        [_call("grep", "read"), _call("read_file", "read")],
    ) == "concurrent"
    assert judged_tool_batch_mode([_call("grep", "read")]) == "concurrent"


def test_any_write_or_external_forces_sequential():
    assert judged_tool_batch_mode(
        [_call("grep", "read"), _call("edit", "write")],
    ) == "sequential"
    assert judged_tool_batch_mode(
        [_call("send", "external"), _call("grep", "read")],
    ) == "sequential"


def test_dependency_forces_sequential_unknown_refused():
    assert judged_tool_batch_mode(
        [_call("grep", "read"),
         _call("summarise", "read", ["grep"])],
    ) == "sequential"
    # dependency on a call not in the batch / on itself: refuse, never guess
    assert judged_tool_batch_mode(
        [_call("summarise", "read", ["missing"])]) is None
    assert judged_tool_batch_mode(
        [_call("grep", "read", ["grep"])]) is None


def test_garbage_batch_refused():
    for bad in (None, "grep", [], 1, True,
                [_call("grep", "Read")],
                [_call("grep", "readonly")],
                [_call("", "read")],
                [_call("grep", "read"), _call("grep", "read")],
                [{"name": "grep", "effect": "read"}],
                [_call("grep", "read", "grep")],
                [_call("grep", "read")] * 17):
        assert judged_tool_batch_mode(bad) is None
