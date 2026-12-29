from src.common.automation_value import (
    flow_may_deploy,
    judged_flow_deployment,
)

BASE = dict(
    space_id="space-1", context_space="space-1",
    deploy_mode="modified_flows",
    node_ids=("in-1", "fn-1", "out-1"),
    node_types=("inject", "function", "debug"),
    registered_node_types=("inject", "function", "debug", "exec"),
    wires=(("in-1", "fn-1"), ("fn-1", "out-1")),
    credentials_in_flow=False, dangerous_present=False,
    approved=False, message_limit_bytes=65536,
    rate_limit_per_minute=60)


def test_registered_bounded_flow_may_deploy():
    assert judged_flow_deployment(**BASE) == "deploy"
    assert flow_may_deploy(**BASE) is True
    kw = {**BASE, "deploy_mode": "full",
          "dangerous_present": True, "approved": True}
    assert judged_flow_deployment(**kw) == "deploy"


def test_unregistered_wildcard_and_dangling_refuse():
    kw = {**BASE, "node_types": ("inject", "evil", "debug")}
    assert judged_flow_deployment(**kw) == \
        "refuse_unregistered_node"
    kw = {**BASE, "node_types": ("inject", "*", "debug")}
    assert judged_flow_deployment(**kw) == \
        "refuse_unregistered_node"
    kw = {**BASE, "wires": (("in-1", "ghost"),)}
    assert judged_flow_deployment(**kw) == "refuse_dangling_wire"
    assert flow_may_deploy(**kw) is False


def test_cycle_and_cross_space_context_refuse():
    kw = {**BASE, "wires": (("in-1", "fn-1"),
                             ("fn-1", "in-1"))}
    assert judged_flow_deployment(**kw) == "refuse_cycle"
    kw = {**BASE, "context_space": "space-2"}
    assert judged_flow_deployment(**kw) == \
        "refuse_context_cross_space"


def test_credentials_dangerous_and_unbounded_refuse():
    kw = {**BASE, "credentials_in_flow": True}
    assert judged_flow_deployment(**kw) == \
        "refuse_credentials_in_flow"
    kw = {**BASE, "dangerous_present": True}
    assert judged_flow_deployment(**kw) == \
        "refuse_dangerous_needs_approval"
    kw = {**BASE, "message_limit_bytes": 1048577}
    assert judged_flow_deployment(**kw) == \
        "refuse_message_unbounded"
    kw = {**BASE, "rate_limit_per_minute": 601}
    assert judged_flow_deployment(**kw) == \
        "refuse_rate_unbounded"
    kw = {**BASE, "deploy_mode": "everything"}
    assert judged_flow_deployment(**kw) == \
        "refuse_unknown_deploy_mode"


def test_garbage_reads_none_never_deploys():
    for bad in (None, 1, True, [], {}):
        kw = {**BASE, "space_id": bad}
        assert judged_flow_deployment(**kw) is None
        assert flow_may_deploy(**kw) is False
    kw = {**BASE, "node_ids": ("in-1", "in-1", "out-1")}
    assert judged_flow_deployment(**kw) is None
    kw = {**BASE, "wires": "in-1-fn-1"}
    assert judged_flow_deployment(**kw) is None
    kw = {**BASE, "credentials_in_flow": 0}
    assert judged_flow_deployment(**kw) is None
    kw = {**BASE, "message_limit_bytes": True}
    assert judged_flow_deployment(**kw) is None
