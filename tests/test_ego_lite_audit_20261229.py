"""Ego Lite audit guard (CitroLabs/ego-lite, MIT).

Learned design: each agent works in its own isolated browser Space
while the human keeps browsing in theirs; the human can take over or
stop an agent Space at any time. Jarvis had no browser-space
ownership judgement authority. An agent may act only in its own
assigned agent Space, never in the human foreground Space, and
never while taken over, stopped, or on garbage state.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.browser_value import agent_space_may_act, judged_agent_space


def test_own_running_agent_space_acts():
    assert judged_agent_space("bot-1", "bot-1", "agent", "running", False) == "bot-1"
    assert agent_space_may_act("bot-1", "bot-1", "agent", "running", False) is True


def test_human_foreground_space_refused():
    assert judged_agent_space("bot-1", "bot-1", "human", "running", False) is None
    assert judged_agent_space("bot-1", "bot-1", "foreground", "running", False) is None


def test_other_agents_space_refused():
    assert judged_agent_space("bot-1", "bot-2", "agent", "running", False) is None
    assert judged_agent_space("Bot-1", "bot-1", "agent", "running", False) is None


def test_takeover_stop_and_garbage_refused():
    for state in ("takeover", "stopped", "paused", "Running", "", None, True, 1):
        assert judged_agent_space("bot-1", "bot-1", "agent", state, False) is None, state
    for hold in (True, "false", 0, None):
        assert judged_agent_space("bot-1", "bot-1", "agent", "running", hold) is None, hold
    for bad in ("", " bot-1", "bot-1 ", "bot 1", "human:bot-1", None, 1, True, "x" * 129):
        assert judged_agent_space(bad, bad, "agent", "running", False) is None, bad
