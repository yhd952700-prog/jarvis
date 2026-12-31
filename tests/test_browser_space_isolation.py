from src.ai.tools.browser_tools import (bot_session_state, browser_evidence,
    close_all_bot_sessions, close_bot_session, get_bot_session)

def teardown_function():
    close_all_bot_sessions()

def test_same_bot_different_space_isolated():
    a=get_bot_session("bot-x",space_id="space-a")
    b=get_bot_session("bot-x",space_id="space-b")
    assert a is not b
    assert a._session._space_id=="space-a" and b._session._space_id=="space-b"
    from pathlib import Path
    from src.gateway.be_suggest_c import browser_profile_dirs
    da=browser_profile_dirs(Path("/tmp"),space_id="space-a",agent_id="bot-x")
    db=browser_profile_dirs(Path("/tmp"),space_id="space-b",agent_id="bot-x")
    assert da["storage_state"]!=db["storage_state"]
    assert da["downloads"]!=db["downloads"]
    assert get_bot_session("bot-x",space_id="space-a") is a

def test_state_close_space_symmetry():
    get_bot_session("bot-y",space_id="space-a")
    assert bot_session_state("bot-y",space_id="space-b")["started"] is False
    assert close_bot_session("bot-y",space_id="space-b") is False
    assert close_bot_session("bot-y",space_id="space-a") is True

def test_tool_dispatch_isolated_evidence():
    r1=browser_evidence(space_id="space-a",agent_id="bot-z")
    r2=browser_evidence(space_id="space-b",agent_id="bot-z")
    assert r1["success"] and r2["success"]
    a=get_bot_session("bot-z",space_id="space-a")
    a._session._record("navigate",True,{"url":"https://example.com"})
    assert browser_evidence(space_id="space-a",agent_id="bot-z")["action_count"]==1
    assert browser_evidence(space_id="space-b",agent_id="bot-z")["action_count"]==0
