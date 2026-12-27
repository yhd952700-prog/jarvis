"""retry-check-c 20261227: retry scope / pinned snapshot / attempts rows.

Residual after retry-check (Task counts) and retry-check-b
(retryable/retry-after/delay/notice): gateway single-task retry
scope crashed on container dependency / non-dict stock rows and
rode container name repr (secret) to the frontend; bare-string
dependencies were split per character; pinned snapshot rode
container capability_id/max_retries into the rebuild; orchestration
substitute-retry crashed on garbage stock ``attempts`` metadata.
"""
SECRET = {"api_key": "SECRET"}


def test_retry_scope_garbage_rows_fail_closed():
    from src.gateway.ai_management import AIStateManager as G
    tasks = [
        {"id": "a", "name": "A", "status": "failed"},
        {"id": "b", "name": "B", "status": "pending",
         "dependencies": [SECRET]},
        "junk",
        {"id": "c", "name": SECRET, "status": "pending",
         "dependencies": ["a"]},
        {"id": "d", "name": "D", "status": "pending",
         "dependencies": "a"},
    ]
    names = G._retry_scope_names(tasks, "a")
    assert "SECRET" not in repr(names)
    assert "A" in names and "B" not in names
    # bare-string dependency is one id ("a"), so D is in scope
    assert "D" in names


def test_retry_scope_bare_string_not_split():
    from src.gateway.ai_management import AIStateManager as G
    tasks = [
        {"id": "ab", "name": "AB", "status": "failed"},
        {"id": "x", "name": "X", "status": "pending",
         "dependencies": "ab"},
        {"id": "y", "name": "Y", "status": "pending",
         "dependencies": "a"},
    ]
    names = G._retry_scope_names(tasks, "ab")
    assert "X" in names and "Y" not in names


def test_pinned_snapshot_judged():
    from src.gateway.ai_management import AIStateManager as G
    snap = G._pinned_tasks_snapshot([
        {"id": "a", "name": "A", "capability_id": "cap",
         "dependencies": "xy", "max_retries": SECRET,
         "timeout_seconds": SECRET},
    ])
    assert snap is not None
    assert snap[0]["dependencies"] == ["xy"]
    assert "SECRET" not in repr(snap)
    assert isinstance(snap[0]["max_retries"], int)
    # container capability is not a capability: legacy fallback
    assert G._pinned_tasks_snapshot([
        {"id": "a", "capability_id": SECRET}]) is None


def test_orchestration_attempts_garbage_no_crash():
    from src.ai.goal_task_graph import TaskNode
    from src.ai.orchestration import TeamOrchestrator

    class Graph:
        goal = None

    orch = TeamOrchestrator.__new__(TeamOrchestrator)
    orch.members = [{"id": "bot1", "name": "Bot One"}]
    orch.allow_substitute = False
    orch.lead_id = "lead"
    orch._cancelled = __import__("threading").Event()
    orch._member_brief_for = lambda task, handover=None: "brief"
    orch._run_one = lambda task, cur, brief, no: "done"
    for garbage in ("junk", {"x": 1}, [SECRET, "junk", 42], None):
        task = TaskNode(id="t1", description="d",
                        metadata={"bot_id": "bot1",
                                  "attempts": garbage})
        assert orch._executor("bot1", "d", task) == "done"
        assert isinstance(task.metadata["attempts"], list)
        assert "SECRET" not in repr(task.metadata["attempts"])


def test_retry_value_id_list_and_attempt_rows():
    from src.common.retry_value import attempt_rows_clean, id_list_clean
    assert id_list_clean("ab") == ["ab"]
    assert id_list_clean(["a", SECRET, "a", "", 3]) == ["a"]
    assert id_list_clean(SECRET) == []
    rows = attempt_rows_clean([{"bot_id": "b", "error": SECRET},
                               "junk", {"bot_name": "N"}])
    assert "SECRET" not in repr(rows)
    assert rows[0]["bot_id"] == "b" and rows[-1]["bot_name"] == "N"
    assert attempt_rows_clean("junk") == []
