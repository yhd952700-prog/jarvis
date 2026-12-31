import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ai.tools.acp_driver import (  # noqa: E402
    DriverDescriptor, acp_enabled, builtin_registry, decode_frame,
    encode_frame)

ON = {"JARVIS_ACP_ENABLED": "1"}


def test_switch_off_fail_closed():
    r = builtin_registry()
    assert not acp_enabled({})
    assert r.open_session("jcode", "s1", "sp1", env={}) is None


def test_unknown_driver_unavailable():
    r = builtin_registry()
    assert r.driver_status("nope") == "unavailable"
    assert r.open_session("nope", "s1", "sp1", env=ON) is None
    assert r.effective_capabilities("nope", {"prompt"}) == frozenset()


def test_capability_self_report_truncated():
    r = builtin_registry()
    eff = r.effective_capabilities(
        "jcode", {"prompt", "terminal", "bogus"})
    assert eff == frozenset({"prompt"})


def test_approval_mapping_fail_closed():
    r = builtin_registry()
    assert r.approval_category("jcode", "terminal") == "command"
    assert r.approval_category("jcode", "network") is None
    assert r.approval_category("nope", "terminal") is None


def test_cross_space_session_denied_and_budget_stop():
    r = builtin_registry()
    s = r.open_session("jcode", "s1", "sp1", env=ON)
    assert s is not None
    assert r.get_session("s1", "sp2") is None
    assert r.charge("s1", "sp1", 0.6, cap_usd=1.0)
    assert not r.charge("s1", "sp1", 0.6, cap_usd=1.0)
    assert s.state == "closed"


def test_idle_reap_spares_running():
    r = builtin_registry()
    a = r.open_session("jcode", "a", "sp1", env=ON)
    b = r.open_session("jcode", "b", "sp1", env=ON)
    b.state = "running"
    a.last_activity = b.last_activity = 0.0
    assert r.reap_idle(10, now=100.0) == ["a"]
    assert r.get_session("b", "sp1") is b


def test_frame_codec_rejects_garbage():
    f = encode_frame({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert decode_frame(f)["method"] == "initialize"
    assert decode_frame(b"not json") is None
    assert decode_frame(b'{"jsonrpc":"1.0"}') is None


def test_duplicate_and_unknown_capability_rejected():
    r = builtin_registry()
    try:
        r.register(DriverDescriptor("jcode", ("x",), frozenset()))
        raise AssertionError("should reject")
    except ValueError:
        pass
    # Unknown capability is judged at construction (session-check-b续).
    try:
        DriverDescriptor("ok", ("x",), frozenset({"bogus"}))
        raise AssertionError("should reject")
    except ValueError:
        pass
