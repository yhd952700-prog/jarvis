"""deepagents audit guard: todo list judgement sole authority.

Design learned from langchain-ai/deepagents (MIT, Copyright (c) LangChain,
Inc.): write_todos planning with pending/in_progress/completed. Jarvis
adds the hard invariant the harness leaves to the prompt: at most one
in_progress, garbage never defaults to a status.
"""
from src.common.todo_value import judged_todos, todo_may_start


def test_exact_todos_pass():
    todos = [
        {"content": "audit", "status": "completed"},
        {"content": "land", "status": "in_progress"},
        {"content": "report", "status": "pending"},
    ]
    assert judged_todos(todos) == todos


def test_two_in_progress_refused():
    todos = [
        {"content": "a", "status": "in_progress"},
        {"content": "b", "status": "in_progress"},
    ]
    assert judged_todos(todos) is None


def test_garbage_status_never_defaults():
    for bad in ("doing", "IN_PROGRESS", "in-progress", "", None, True, 1):
        assert judged_todos([{"content": "a", "status": bad}]) is None


def test_garbage_shape_refused_and_start_gate():
    assert judged_todos("audit") is None
    assert judged_todos([{"content": "", "status": "pending"}]) is None
    assert judged_todos([{"content": "a", "status": "pending", "x": 1}]) is None
    assert judged_todos([{"content": "a", "status": "pending"},
                         {"content": "a", "status": "pending"}]) is None
    assert todo_may_start([{"content": "a", "status": "pending"}]) is True
    assert todo_may_start([{"content": "a", "status": "in_progress"}]) is False
    assert todo_may_start("garbage") is False
