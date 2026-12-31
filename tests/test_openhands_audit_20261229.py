from src.common.sandbox_value import judged_agent_backend, agent_may_run

def test_sandboxed_backends_run():
    for mode in ("docker", "vm", "cloud"):
        assert judged_agent_backend(mode, True) == "run_sandboxed"
        assert agent_may_run(mode, True) is True
    assert judged_agent_backend("local", True) == "run_sandboxed"

def test_unsandboxed_local_refused_without_ack():
    # OpenHands warns: without a sandbox the agent has full
    # filesystem access. No explicit owner ack, no run.
    assert judged_agent_backend("local", False) == "refuse_unsandboxed_local"
    assert agent_may_run("local", False) is False
    assert judged_agent_backend("local", False, owner_ack=True) == "run_full_access_acknowledged"
    assert agent_may_run("local", False, owner_ack=True) is True

def test_remote_unsandboxed_refused():
    for mode in ("docker", "vm", "cloud"):
        assert judged_agent_backend(mode, False) == "refuse_unsandboxed_remote"
        assert judged_agent_backend(mode, False, owner_ack=True) == "refuse_unsandboxed_remote"

def test_garbage_never_runs():
    for mode in ("Local", " local", "host", "", None, 1, True):
        assert judged_agent_backend(mode, True) is None
        assert agent_may_run(mode, True) is False
    for sandboxed in ("true", 1, None, "yes"):
        assert judged_agent_backend("docker", sandboxed) is None
    assert judged_agent_backend("local", False, owner_ack="yes") == "refuse_unsandboxed_local"
    assert judged_agent_backend("local", False, owner_ack=1) == "refuse_unsandboxed_local"
