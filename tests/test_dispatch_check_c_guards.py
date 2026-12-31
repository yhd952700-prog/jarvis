"""dispatch-check-c guards: orchestration pool/register/preassigned,
governance classify verdict, AutoGen/AG2 dispatch faces."""
import pytest


def _orch(members, space=""):
    from src.ai.orchestration import TeamOrchestrator, build_preassigned_graph
    graph = build_preassigned_graph(
        "g", "goal", [{"id": "t1", "description": "d", "bot_id": "b1"}])
    return TeamOrchestrator(
        graph, members, lambda *a, **k: "ok", space_id=space), graph


def test_pool_hidden_false_string_does_not_bypass_cross_space():
    orch, _ = _orch([{"id": "b1", "space_id": "s1"},
                     {"id": "b2", "space_id": "s2", "hidden": "false"}])
    assert orch._pool_space_error() is not None
    orch2, _ = _orch([{"id": "b1", "space_id": "s1"},
                      {"id": "b2", "space_id": "s2", "hidden": True}])
    assert orch2._pool_space_error() is None


def test_pool_container_space_no_repr_and_nondict_member_no_crash():
    orch, _ = _orch([{"id": "b1", "space_id": {"api_key": "SECRET"}},
                     {"id": "b2", "space_id": "s2"}, "junk", 42])
    err = orch._pool_space_error()
    assert err is None or "SECRET" not in err
    orch2, _ = _orch([{"id": "b1", "space_id": "s1"},
                      {"id": "b2", "space_id": "s2"}],
                     space={"api_key": "SECRET"})
    err2 = orch2._pool_space_error()
    assert err2 is not None and "SECRET" not in err2


def test_preassigned_spec_shapes_judged():
    from src.ai.orchestration import build_preassigned_graph
    graph = build_preassigned_graph("g", "goal", [
        {"id": {"x": "SECRET"}, "description": {"api_key": "SECRET"},
         "bot_id": {"api_key": "SECRET"}, "depends_on": "abc",
         "metadata": "junk"},
        "junk",
        {"id": "t2", "description": "real", "bot_id": "b1",
         "depends_on": ["t1", {"api_key": "SECRET"}, "t1"]},
    ])
    tasks = graph.get_tasks_for_goal("g")
    assert tasks, "valid spec must survive"
    for task in tasks:
        assert "SECRET" not in repr(task.id)
        assert "SECRET" not in repr(task.description)
        assert "SECRET" not in repr(task.metadata)
        assert task.depends_on != ["a", "b", "c"]
    assert any(t.id == "t2" and t.depends_on == ["t1"] for t in tasks)


def test_register_dispatch_junk_metadata_no_crash():
    orch, graph = _orch([{"id": "b1", "space_id": "s1"}])
    task = graph.get_tasks_for_goal("g")[0]
    task.metadata = "junk"
    record = orch.register_dispatch(task, "b1")
    assert record.delegation_id
    assert isinstance(task.metadata, dict)


def test_classify_dispatch_level_bounded_and_verdict_cleaned(monkeypatch):
    from src.ai import governance_control as gc
    seen = {}

    def fake(method, params):
        seen.update(params)
        return {"level": "public", "channel": "any",
                "model_policy": "any_routed_model", "cloud_fallback": True,
                "credentials_in_context": False, "api_key": "SECRET"}
    monkeypatch.setattr(gc, "_governance_core_call", fake)
    verdict = gc.classify_dispatch("x" * 100000 + "\nSECRET")
    assert len(str(seen.get("level") or "")) <= 64
    assert "SECRET" not in repr(verdict)
    assert verdict["level"] == "public"
    assert gc.classify_dispatch("  SENSITIVE ")["level"] == "public"
    assert seen["level"] == "sensitive"


def test_classify_dispatch_garbage_verdict_flags_fail_closed(monkeypatch):
    from src.ai import governance_control as gc
    monkeypatch.setattr(
        gc, "_governance_core_call",
        lambda m, p: {"level": "sensitive", "channel": {"api_key": "S"},
                      "model_policy": "local_ollama_only",
                      "cloud_fallback": "false",
                      "credentials_in_context": False})
    with pytest.raises(gc.GovernanceError):
        gc.classify_dispatch("sensitive")


def test_autogen_ag2_dispatch_faces_judged():
    from src.ai.providers import AG2Integrator, AutoGenIntegrator, BaseProvider

    class Provider(BaseProvider):
        def __init__(self):
            super().__init__("p", "m")
        api_key = "SECRETKEY"

        def generate(self, prompt, **kwargs):
            return repr(prompt) + "|" + repr(kwargs)

        def get_capabilities(self):
            return {"api_key": "SECRET", "streaming": True}

    auto = AutoGenIntegrator(Provider())
    agent = auto.create_agent({"api_key": "SECRET"}, "sys")
    assert "SECRET" not in repr(agent)
    assert "api_key" not in agent
    for messages in ("junk", [{"content": {"api_key": "SECRET"}}],
                     [42], [{"nope": 1}], None):
        out = auto.generate_response(messages, api_key="SECRET")
        assert "SECRET" not in out
    assert "hello" in auto.generate_response([{"content": "hello"}])

    ag2 = AG2Integrator(Provider())
    out = ag2.dispatch_task({"api_key": "SECRET"}, "do it",
                            api_key="SECRET")
    assert "SECRET" not in out and "do it" in out
    profile = ag2.create_agent_profile({"api_key": "SECRET"}, "inst")
    assert "SECRET" not in repr(profile)
