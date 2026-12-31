"""ci38-chat (CI 52370185218): dotted registry ids must register.

Grant/label checks judged dotted separator spellings
(``agent.alice``) reserved principal identities, and the tool
face reused that principal judgement, so every built-in tool
(``jarvis.memory.search``) and capability (``system.status``,
``team.delegate``) raised ``ValueError: tool_id shape invalid``
-- chat, quota, usage, stream and assistant construction all
failed downstream (127 of 226 reds).  Registry faces now share
the one registry judgement in ``catalog_value``; principal
faces still refuse dotted namespace identities.
"""
from src.ai.tool_registry import Tool, ToolRegistry
from src.common.catalog_value import (
    capabilities_or_none, label_or_none, registry_label_or_none)
from src.common.executor_value import capability_label_or_none
from src.common.tool_value import tool_label_or_none


def test_dotted_registry_ids_keep():
    for good in ("jarvis.memory.search", "system.status",
                 "team.delegate", "admin.full", "memory.search",
                 "search_memory", "1.0.0", "llama3:8b",
                 "read:docs", "agent@alice.example"):
        assert registry_label_or_none(good) == good, good
        assert tool_label_or_none(good) == good, good
        assert capability_label_or_none(good) == good, good
    assert capabilities_or_none(
        ["system.status", "jarvis.file.read"]) == [
        "system.status", "jarvis.file.read"]


def test_registry_garbage_still_refused():
    for bad in ("agent:alice", "human/alice", "bot;alice",
                "owner@alice", "null", "none", "CON", "con.txt",
                "alice:ads", "alice::$DATA", "alice%3aads",
                "alice.", "../alice", ["x"], None, ""):
        assert registry_label_or_none(bad) is None, bad
        assert tool_label_or_none(bad) is None, bad


def test_principal_face_still_refuses_dotted_namespace():
    for bad in ("agent.alice", "human.alice", "jarvis.alice",
                "agent:alice", "system:alice"):
        assert label_or_none(bad) is None, bad


def test_builtin_shaped_tool_registers_and_executes():
    reg = ToolRegistry()
    tool = Tool(
        tool_id="jarvis.memory.search", name="search_memory",
        version="1.0.0", description="search memory",
        capability="system.status", schema={},
        fn=lambda **kw: {"ok": 1}, permission="workspace.read")
    reg.register(tool)
    assert reg.validate("jarvis.memory.search")
    assert reg.approve("jarvis.memory.search")
    assert reg.activate("jarvis.memory.search")
    assert reg.get("jarvis.memory.search").tool_id == \
        "jarvis.memory.search"
    assert reg.list_active_by_capability("system.status")
    result = reg.execute(
        "jarvis.memory.search", {}, principal_id="alice")
    assert result.success is True
    # Identity attribution keeps principal judgement: a dotted
    # namespace principal reads unknown, never a second identity.
    result = reg.execute(
        "jarvis.memory.search", {}, principal_id="agent.alice")
    assert result.success is True


def test_namespace_tags_keep():
    from src.common.tag_value import tag_or_none, tags_or_empty

    assert tag_or_none("bot:evil") == "bot:evil"
    assert tags_or_empty("bot:evil", bare_string=True) == ["bot:evil"]
    for bad in ("null", "CON", "alice%3aads", "!!!"):
        assert tag_or_none(bad) is None, bad


def test_task_dimensions_success_verdict_decodes():
    # TS success verdict is {"error": null, ...}; judging the
    # cleaned mapping raised on every success (usage metrics).
    import pytest

    from src.dual_engine.task_dimensions import _raise_verdict_error

    _raise_verdict_error({"error": None, "total": 1})
    _raise_verdict_error({"total": 1})
    with pytest.raises(ValueError, match="boom"):
        _raise_verdict_error(
            {"error": "ValueError", "message": "boom"})
    with pytest.raises(ValueError, match="task dimensions"):
        _raise_verdict_error({"error": 123})
    with pytest.raises(ValueError, match="task dimensions"):
        _raise_verdict_error({"error": ["x"]})
