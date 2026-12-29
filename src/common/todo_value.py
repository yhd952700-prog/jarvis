"""Todo list judgement sole authority.

Design learned from langchain-ai/deepagents (MIT License, Copyright (c)
LangChain, Inc.): a write_todos planning list with
pending/in_progress/completed statuses injected into every model call.
Jarvis hardens what that harness leaves to the prompt: exact statuses
only (garbage never defaults), at most one in_progress at a time,
bounded list, no duplicate or empty entries, no extra keys.
"""
from typing import Any, Dict, List, Optional

_STATUSES = ("pending", "in_progress", "completed")
_MAX_TODOS = 100
_MAX_CONTENT = 500


def judged_todos(value: Any) -> Optional[List[Dict[str, str]]]:
    """Return the exact todo list, or None if any entry is not exact."""
    if type(value) is not list or not value or len(value) > _MAX_TODOS:
        return None
    seen = set()
    in_progress = 0
    out: List[Dict[str, str]] = []
    for item in value:
        if type(item) is not dict or set(item) != {"content", "status"}:
            return None
        content, status = item["content"], item["status"]
        if type(content) is not str or not content.strip():
            return None
        if len(content) > _MAX_CONTENT or content != content.strip():
            return None
        if status not in _STATUSES:
            return None
        if content in seen:
            return None
        seen.add(content)
        if status == "in_progress":
            in_progress += 1
            if in_progress > 1:
                return None
        out.append({"content": content, "status": status})
    return out


def todo_may_start(value: Any) -> bool:
    """True only for an exact list with nothing already in progress."""
    todos = judged_todos(value)
    if todos is None:
        return False
    return all(t["status"] != "in_progress" for t in todos)
