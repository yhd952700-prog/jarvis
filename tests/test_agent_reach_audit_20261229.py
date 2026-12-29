"""Agent-Reach audit guard: reach channel read-only judgement.

Design learned from Agent-Reach (MIT, Copyright (c) 2025 Agent Eyes;
audit 2026-12-29): one read/search entry across many platforms.
Jarvis had no authority judging that a reach request stays read-only
and that login-walled channels need the owner's own consent.
"""
from src.common.reach_value import judged_reach_request, reach_may_read


def test_public_read_search_allowed():
    assert judged_reach_request("github", "search", False, False) == (
        "github", "search")
    assert reach_may_read("web", "read", False, False) is True
    assert reach_may_read("youtube", "read", False, False) is True


def test_write_actions_always_refused():
    for action in ("post", "like", "follow", "dm", "comment", "delete"):
        assert judged_reach_request("x", action, False, True) is None
        assert reach_may_read("reddit", action, True, True) is False


def test_login_wall_needs_owner_consent_exact():
    assert judged_reach_request("xiaohongshu", "read", True, False) is None
    assert judged_reach_request("xiaohongshu", "read", True, "yes") is None
    assert judged_reach_request("xiaohongshu", "read", True, 1) is None
    assert judged_reach_request("xiaohongshu", "read", True, True) == (
        "xiaohongshu", "read")


def test_garbage_channel_action_flags_refused():
    assert judged_reach_request("GitHub", "read", False, False) is None
    assert judged_reach_request("github ", "read", False, False) is None
    assert judged_reach_request("unknown", "read", False, False) is None
    assert judged_reach_request("github", "READ", False, False) is None
    assert judged_reach_request("github", "read", "no", False) is None
    assert judged_reach_request(None, "read", False, False) is None
    assert judged_reach_request("github", None, False, False) is None
