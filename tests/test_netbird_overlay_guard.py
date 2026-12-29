"""NetBird audit guard: overlay peer access judgement."""
from src.common.remote_value import (
    judged_overlay_peer_access,
    overlay_peer_may_reach,
)

POLICY = {"source": "ops", "destination": "servers",
          "protocol": "tcp", "ports": [22], "enabled": True}
DEFAULT_ALL = {"source": "*", "destination": "*",
               "protocol": "tcp", "ports": [22], "enabled": True}


def test_named_group_policy_with_posture_allows():
    args = ("ops", "servers", "tcp", 22, [POLICY], True)
    assert judged_overlay_peer_access(*args) == "allow_policy"
    assert overlay_peer_may_reach(*args) is True


def test_deny_by_default_no_policy():
    args = ("ops", "servers", "tcp", 22, [], True)
    assert judged_overlay_peer_access(*args) == "deny_no_policy"
    assert overlay_peer_may_reach(*args) is False
    wrong_port = ("ops", "servers", "tcp", 443, [POLICY], True)
    assert judged_overlay_peer_access(*wrong_port) == "deny_no_policy"


def test_default_all_policy_never_grants():
    args = ("ops", "servers", "tcp", 22, [DEFAULT_ALL], True)
    assert judged_overlay_peer_access(*args) == "refuse_default_all_policy"
    assert overlay_peer_may_reach(*args) is False


def test_posture_failure_refuses_even_with_policy():
    for posture in (False, "yes", 1, None):
        args = ("ops", "servers", "tcp", 22, [POLICY], posture)
        assert judged_overlay_peer_access(*args) == "refuse_posture_failed"


def test_disabled_and_unbounded_ports_never_grant():
    disabled = dict(POLICY, enabled=False)
    args = ("ops", "servers", "tcp", 22, [disabled], True)
    assert judged_overlay_peer_access(*args) == "deny_no_policy"
    unbounded = dict(POLICY, ports="all")
    args = ("ops", "servers", "tcp", 22, [unbounded], True)
    assert judged_overlay_peer_access(*args) == "refuse_unbounded_ports"


def test_garbage_reads_none_never_allows():
    bad = [
        (None, "servers", "tcp", 22, [POLICY], True),
        ("ops", "servers", "tcp", 0, [POLICY], True),
        ("ops", "servers", "tcp", 70000, [POLICY], True),
        ("ops", "servers", "sctp", 22, [POLICY], True),
        ("ops", "servers", "tcp", 22, None, True),
        ("ops", "servers", "tcp", 22, [{"source": "ops"}], True),
        ("OPS*", "servers", "tcp", 22, [POLICY], True),
        ("ops", "servers", "tcp", True, [POLICY], True),
    ]
    for args in bad:
        assert judged_overlay_peer_access(*args) is None
        assert overlay_peer_may_reach(*args) is False
