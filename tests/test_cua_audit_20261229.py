from src.common.sandbox_value import judged_sandbox_readiness

def test_ready_runtime_no_probes():
    assert judged_sandbox_readiness("running", None) == "ready"
    assert judged_sandbox_readiness("running", []) == "ready"
    assert judged_sandbox_readiness("running", [True, True]) == "ready"

def test_probe_false_not_ready():
    assert judged_sandbox_readiness("running", [True, False]) == "not_ready"
    assert judged_sandbox_readiness("stopped", [True]) == "not_ready"

def test_garbage_inconclusive_never_ready():
    for rt in ("Running", " running", "ready", "", None, 1, True):
        assert judged_sandbox_readiness(rt, [True]) == "inconclusive"
    for probes in ("true", [1], ["true"], [None], {True: 1}):
        assert judged_sandbox_readiness("running", probes) == "inconclusive"

def test_no_agent_inside_needed():
    # Cua lesson: readiness from runtime + optional port probes only;
    # an absent in-sandbox agent is not a readiness input.
    assert judged_sandbox_readiness("running", [True]) == "ready"
