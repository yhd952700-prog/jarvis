import math
import sys
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ai.tools.acp_driver import (  # noqa: E402
    AcpSession, DriverDescriptor, acp_enabled, builtin_registry)

ON = {"JARVIS_ACP_ENABLED": "1"}


class EvilStr(str):
    def __hash__(self):
        raise RuntimeError("hash hook")

    def __eq__(self, other):
        raise RuntimeError("eq hook")


class EvilMap(Mapping):
    def __getitem__(self, key):
        raise RuntimeError("get hook")

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0


def test_enabled_evil_and_shadow():
    assert acp_enabled(EvilMap()) is False
    assert acp_enabled({"JARVIS_ACP_ENABLED": EvilStr("1")}) is False
    assert acp_enabled({"JARVIS_ACP_ENABLED": "１"}) is True
    assert acp_enabled({"JARVIS_ACP_ENABLED": " 1 "}) is True
    assert acp_enabled({"JARVIS_ACP_ENABLED": "yes"}) is False


def test_driver_shadow_identity_one():
    r = builtin_registry()
    assert r.driver_status("ｊcode") == "registered"
    assert r.driver_status("JCODE") == "registered"
    assert r.driver_status(EvilStr("jcode")) == "unavailable"
    s = r.open_session("ｊcode", "s1", "sp1", env=ON)
    assert s is not None and s.driver == "jcode"
    d = DriverDescriptor("ｏk-driver", ("x",), frozenset())
    assert d.name == "ok-driver" and type(d.name) is str
    try:
        DriverDescriptor(EvilStr("ok"), ("x",), frozenset())
        raise AssertionError("evil name accepted")
    except ValueError:
        pass
    try:
        r.register(DriverDescriptor("ｊcode", ("x",), frozenset()))
        raise AssertionError("shadow duplicate accepted")
    except ValueError:
        pass


def test_session_state_evil_shadow_and_negative_zero():
    try:
        AcpSession("s", "jcode", "sp", state=EvilStr("idle"))
        raise AssertionError("evil state accepted")
    except ValueError:
        pass
    s = AcpSession("s", "jcode", "sp", state="ｉdle", spent_usd=-0.0)
    assert s.state == "idle"
    assert math.copysign(1.0, s.spent_usd) == 1.0


def test_charge_refuses_closed_error_garbage():
    r = builtin_registry()
    s = r.open_session("jcode", "s1", "sp1", env=ON)
    for state in ("closed", "error", "garbage"):
        s.state = state
        assert r.charge("s1", "sp1", 0.1, cap_usd=1.0) is False
        assert s.spent_usd == 0.0
    s.state = EvilStr("idle")
    assert r.charge("s1", "sp1", 0.1, cap_usd=1.0) is False
    assert r.reap_idle(10, now=100.0) == []
    s.state = "running"
    assert r.charge("s1", "sp1", 0.1, cap_usd=1.0) is True
