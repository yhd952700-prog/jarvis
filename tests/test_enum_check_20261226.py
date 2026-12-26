"""enum-check: remaining enum surfaces must not silently downgrade.

filter-check-b covered the status/kind/category filter endpoints.
The remaining enum judgement surfaces still read unknown values
as a silent empty list / silent default / fail-open:

* task ledger ``assignee_type`` filter (unknown -> empty list,
  ``"Employee"`` -> empty list),
* skill library ``source_tier`` filter (unknown -> empty list),
* long-term memory ``scope=" "`` (whitespace -> personal filter
  instead of no filter),
* ops ledger export ``format=xml`` (silently JSON),
* team member task ``role``/``status`` filters (empty role ->
  400, unknown status -> empty list),
* group guard message ``kind`` (typo of a blocked kind, e.g.
  ``"secrets"``, fail-open allowed into the group).
"""
import pytest


def test_ledger_assignee_type_unknown_raises_not_empty(tmp_path):
    from src.gateway.task_ledger import LedgerError, TaskLedger

    ledger = TaskLedger(str(tmp_path / "t.db"))
    with pytest.raises(LedgerError):
        ledger.list_tasks(assignee_type="bogus")
    with pytest.raises(LedgerError):
        ledger.list_tasks(assignee_type="x" * 2000)
    # canonical spelling, case/whitespace-insensitive; empty = no filter
    for value in ("employee", " Employee ", "agent", "bot",
                  "human", "none", "", None):
        assert ledger.list_tasks(assignee_type=value)["total"] == 0


def test_skill_source_tier_unknown_raises_not_empty():
    from src.gateway.skill_library import filter_records

    records = [{"name": "A", "source_tier": "own", "source": "user"},
               {"name": "B", "source_tier": "", "source": "imported"}]
    with pytest.raises(ValueError):
        filter_records(records, source_tier="bogus")
    with pytest.raises(ValueError):
        filter_records(records, source_tier="x" * 2000)
    assert [r["name"] for r in filter_records(
        records, source_tier=" OWN ")] == ["A"]
    assert [r["name"] for r in filter_records(
        records, source_tier="third_party")] == ["B"]
    assert len(filter_records(records, source_tier="")) == 2
    assert len(filter_records(records, source_tier="  ")) == 2


def test_group_guard_unknown_kind_fail_closed():
    from src.gateway.a3s import check_group_message, classify_group_message

    # typo of a blocked kind must not fail open into the group
    for kind in ("secrets", "approva", "bogus", "x" * 200):
        allowed, _reason = classify_group_message(kind, "hello")
        assert allowed is False, kind
        result = check_group_message("group", kind, "hello")
        assert result["allowed"] is False, kind
    # known kinds keep their judgement
    assert classify_group_message("text", "hello")[0] is True
    assert classify_group_message("", "hello")[0] is True
    assert classify_group_message("secret", "hello")[0] is False
    assert classify_group_message(" Secret ", "hello")[0] is False
    # body scan still applies to plain text
    assert classify_group_message("text", "api_key: abc12345")[0] is False


def test_memory_scope_whitespace_is_no_filter(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "lt.sqlite3"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    from src.ai.knowledge import memory as lt
    from src.ai.knowledge.service import Viewer

    boss = Viewer(principal="boss", subtree=("boss",), is_root=True)
    lt.create_memory(boss, content="个人记忆", scope="personal")
    lt.create_memory(boss, content="企业记忆", scope="enterprise")
    assert lt.list_memories(boss)["total"] == 2
    assert lt.list_memories(boss, scope="")["total"] == 2
    # whitespace used to silently become the personal filter
    assert lt.list_memories(boss, scope="  ")["total"] == 2
    assert lt.list_memories(boss, scope=" Personal ")["total"] == 1
    with pytest.raises(Exception):
        lt.list_memories(boss, scope="bogus")


def test_enum_surfaces_wired_to_authority():
    """Handlers that need auth fixtures still route through
    enum_filter (source guard, same style as filter-check-b)."""
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    expectations = {
        "src/gateway/ops_console.py": ["enum_filter(format"],
        "src/gateway/ai_management.py": ["enum_filter(role",
                                         "enum_filter(status"],
        "src/gateway/skills.py": ["invalid_source_tier"],
    }
    for rel, needles in expectations.items():
        text = (root / rel).read_text(encoding="utf-8")
        for needle in needles:
            assert needle in text, (rel, needle)
