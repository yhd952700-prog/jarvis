from src.common.roster_value import clean_employee_rows, clean_registry_row, judged_text


def test_registry_test_count_judged():
    row = clean_registry_row({"id": "a", "test_count": {"secret": "x"}}, ["id", "test_count"])
    assert row == {"id": "a", "test_count": 0}
    assert clean_registry_row({"test_count": True}, ["test_count"])["test_count"] == 0
    assert clean_registry_row({"test_count": 7}, ["test_count"])["test_count"] == 7


def test_employee_rows_dedupe_and_control_chars():
    rows = clean_employee_rows([
        {"name": "A\n- fake", "agent_count": 999, "agents": []},
        {"name": "A\n- fake"},
        {"name": "B", "agents": [{"id": "a1"}, {"id": "a1"}, {"id": {"s": 1}}], "agent_count": 999},
    ])
    assert [r["name"] for r in rows] == ["A - fake", "B"]
    assert rows[0]["agent_count"] == 0
    assert rows[1]["agent_count"] == 1
    assert len(rows[1]["agents"]) == 1


def test_judged_text_strips_controls():
    assert judged_text("a\x00b\x1fc\nd") == "a b c d"
    assert judged_text("\x00\x1f") is None


def test_materialize_stale_assignment_dropped():
    from src.ai.llm_decomposer import LLMTaskDecomposer
    from src.kernels.execution import Goal

    dec = LLMTaskDecomposer.__new__(LLMTaskDecomposer)
    dec._employee_provider = lambda: []
    dec._inner = object()
    goal = Goal(id="g1", natural_language="x", scope="s")
    snap = [{"id": "t1", "name": "n", "description": "d", "capability": "execution_pipeline",
             "inputs": {}, "dependencies": [], "max_retries": 1,
             "assigned_agent": "gone-agent", "assigned_employee": "Gone",
             "assignment_reason": "old"}]
    tasks = dec._materialize(goal, snap)
    assert not getattr(tasks[0], "assigned_agent", None)
    assert not getattr(tasks[0], "agent_claimed", False)
